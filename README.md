# needle. — v0.4.5 / Unified Metadata Pipeline

O hotfix anterior corrigia a paragem por fonte complementar mas a revisão executava apenas `core_metadata.py`. Esta atualização substitui esse percurso por `scripts/metadata_pipeline.py`, invocado por ambos os workflows.

## Instalação

Substituir os ficheiros do ZIP nas mesmas pastas. Não apagar `site/data/catalog.json`, `site/data/agenda.json` ou caches. Não alterar secrets, variáveis ou Cloudflare. Executar primeiro **needle — revisão do catálogo** com `batches=4` e `restart_refresh=false`. O novo contador de passagem pelo pipeline é separado do contador core antigo, pelo que começa do zero sem eliminar factos previamente confirmados. Os workflows mantêm a execução manual/agendada (sem trigger `push`).

## O que é comum aos dois workflows

1. `update.enrich_queue` — o enriquecimento original, incluindo relações, créditos e perfis.
2. `core_metadata.build` — MusicBrainz, Wikipédia, Wikidata, ListenBrainz e Qobuz autorizado.
3. `extra_enrichment.build` — Discogs, TheAudioDB, Fanart.tv e Last.fm (apenas se habilitados e com chaves).

A revisão fornece a mesma lista de IDs existentes às três etapas, sem importar novos álbuns nem mudar a agenda. Os limites de rede podem adiar tentativas de algumas etapas; estes casos ficam identificados para nova passagem. A publicação normal mantém as prioridades e orçamentos habituais de cada etapa. A revisão não executa pré-escutas, imagens de vinil nem deploy (processos diferentes da recolha de metadados).

O circuito do MusicBrainz é partilhado entre o enriquecimento original e core dentro da execução. Um HTTP 503 não impede pedidos independentes. ListenBrainz e Wikimedia podem utilizar os IDs previamente associados; Fanart.tv e TheAudioDB usam IDs de artista confirmados. Sem ID de artista, não adivinhamos a identidade. Discogs pesquisa por título, artista e ano, independentemente do MusicBrainz. Qobuz continua a exigir autorização, chave e correspondência de edição. As credenciais nunca são escritas nos resultados.

As caches existentes mantêm os mesmos caminhos e prefixos. O novo progresso usa a cache `needle-review-v1-`. A revisão guarda apenas `site/data/catalog.json` no repositório, para que os créditos do enriquecimento original sobrevivam; preserva os IDs, agenda, favoritos e avaliações. Os índices core e complementares são reconstruídos das caches no workflow de publicação. Os dados Discogs continuam sujeitos à regra anterior: não persistir os créditos na cache; são recolhidos novamente na publicação conforme as permissões e validade. Last.fm não é obrigatório.

## Diagnóstico

`Metadata pipeline batch:` por lote e `Metadata review health:` no final. O resumo distingue passagem pelas etapas (não equivale a sucesso), primeira passagem pendente, tentativas por fornecedor, falhas, fornecedores suspensos e fichas essenciais completas. Os registos com falhas ou incompletos voltam a ser elegíveis após 12 horas; não reiniciar a revisão repetidamente. Se não houver pedidos úteis, o workflow termina. Até 24 álbuns são selecionados por lote, não é uma garantia de 24 enriquecimentos completos. Depois da revisão, executar **needle — atualizar e publicar** para publicar as informações aproveitáveis.

Testes: `python -m unittest test_core_metadata test_extra_enrichment test_catalog_refresh test_review_batches test_metadata_pipeline` a partir de `scripts/`. Respostas simuladas, incluindo MusicBrainz suspenso/503, execução das fontes independentes, recuperação de cache e igualdade das configurações dos dois workflows. Não foram executadas chamadas reais com as credenciais do utilizador, nem um deploy do repositório completo.
