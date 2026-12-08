# needle. v0.3.1 — Discovery Reliability

Atualização incremental para a v0.3.0. Substituir os ficheiros do ZIP nas mesmas pastas do repositório, incluindo `.github/workflows/needle.yml`. Não substituir nem remover `site/data/catalog.json`, `site/data/agenda.json`, `site/data/classic-index.json` ou outros dados gerados. O pacote não contém esses ficheiros. A aparência da interface não foi modificada; apenas o número da versão e a chave da cache da PWA mudaram. Mantém o calendário Europe/Lisbon, o sorteio original 70/30 quando existem candidatos, as escolhas passadas, os favoritos e os restantes recursos.

## Recolha

- Pitchfork Best New Albums: aceita entradas RSS com título sem artista. A correspondência exige o título exato normalizado e o artista+título no slug da ligação; um título igual de outro artista não basta. Stereogum Album of the Week: interpreta títulos com e sem separador; utiliza a pesquisa MusicBrainz e aceita apenas correspondências únicas de artista+título. RSS e Atom, com namespaces, são suportados. A data editorial não é usada como data de lançamento.
- Bandcamp Daily: feed público `https://daily.bandcamp.com/feed`; apenas entradas Album of the Day. All About Jazz: `https://www.allaboutjazz.com/rss_reviews.xml`; apenas críticas com classificação explícita de pelo menos 4,5 em 5. Se o feed não fornecer a classificação, não há importação desse candidato. Os feeds só fornecem referências e identidade do candidato; não se republicam os textos da crítica.
- Quatro seleções históricas adicionais indexadas no MusicBrainz: Bandcamp Essential Releases 2025, Pitchfork Best IDM Albums, Resident Advisor Best Electronic Records 2000–25, Qobuz Top 100 Albums of 2024. Não são coleções de lançamentos dos últimos seis meses. A reserva local contém um novo lançamento editorial confirmado (pode já estar no catálogo); cinco referências editoriais recentes entram na fila quando ainda não conhecidas. A importação da fila requer confirmação do tipo e data original no MusicBrainz. Nomeações a prémios, por si sós, não são novas fontes de crítica. NPR é utilizado nesta reserva manual, não como feed automático. The Guardian e outros sites com acesso automatizado não autorizado ou sem feed adequado não são recolhidos diretamente.
- O catálogo permanece dependente do MusicBrainz para confirmar identidades, datas e tipo dos candidatos das fontes editoriais, embora a recolha dos feeds e o Wikidata sejam independentes. Não há chaves de API ou serviços pagos. Os resultados ambíguos ficam pendentes. Não há promessa de atingir os alvos de 500/3000 numa única execução.

## Limites por execução

| Fase | Pedidos MusicBrainz máximos (incluindo tentativas) |
|---|---:|
| recent_feeds | 16 |
| recent_index | 8 |
| genre_vocabulary | 2 |
| recent_albums | 12 |
| genre_repair | 10 |
| classic_index | 12 |
| classic_albums | 14 |
| enrichment (fase separada) | 24 |

O orçamento de 350 candidatos indexados é dividido em 140 para as listas prioritárias de recentes e 210 para as históricas; cada lista também pode conter discos de outras datas, pelo que a data original determina a classificação final. Os pedidos de confirmação de feeds são independentes desse limite. Os orçamentos são tetos, não quantidades garantidas. A fase de recentes corre primeiro. A importação em lotes até 25 álbuns evita exigir um pedido individual apenas por falta de género. Máximo de três consultas individuais adicionais por fila para respostas incompletas. As fontes históricas são renovadas em rotação. Os candidatos não verificados são preservados para tentativas futuras.

Intervalo mínimo 2,2 s entre pedidos MusicBrainz, backoff 8/16 s, respeito por Retry-After (se superior a 60 s suspende a fonte nesta execução), suspensão perante três falhas numa tentativa ou cinco falhas acumuladas no host. Não se muda de domínio para contornar os limites. Se a recolha abrir o circuito do MusicBrainz, a etapa de enriquecimento é adiada, evitando uma segunda avalanche de pedidos. O fluxo agendado continua com as duas execuções habituais, sem necessidade de disparos manuais repetidos.

Géneros: recupera separadamente as tags do álbum, ou em alternativa os géneros do artista explicitamente identificados como aproximação. Wikidata P436 (identificador do release group) + P136 (género), consulta em lote para até 24 álbuns sem género, sem modificar classificações existentes. Não inventa géneros se as fontes não responderem. Enriquecimento rico prioritário para a agenda próxima e lançamentos recentes, com no máximo 10 candidatos e 24 pedidos MusicBrainz por execução; preserva preenchimentos parciais e tenta completar depois.

## Diagnóstico

Aceder a Actions → needle — atualizar e publicar → Atualizar catálogo e agenda. Procurar `Discovery health:` e enviar o JSON completo, mais `Enrichment health:` da etapa seguinte (ou a mensagem de adiamento). São acrescentados: `added_online_by_kind`, `genres_repaired`, `requests_by_stage`, `request_budgets`, `http_failures`, `blocked_hosts`, `pending_feed`. O resumo de cada feed distingue entradas, candidatos e exclusões por classificação. O ficheiro `site/data/discovery-health.json` mantém o relatório completo; `enrichment-health.json` regista a segunda fase. Aviso quando os recentes disponíveis forem inferiores a 42 ou quando não entrarem novos recentes.

## Instalação e teste

1. Extrair o ZIP, substituir os ficheiros correspondentes no repositório existente (incluindo a pasta oculta `.github`). Não apagar pastas ou ficheiros não incluídos.
2. O push à main inicia a atualização habitual. Alternativamente, se ainda não estiver a executar, usar Run workflow uma única vez. Não iniciar várias execuções enquanto a API estiver sobrecarregada.
3. Verificar os relatórios das duas fases e confirmar a versão 0.3.1 no rodapé.

Validação local: 20 testes Python (`cd scripts && python -m unittest test_discovery test_reliability -q`), sintaxe Python/JS e YAML. Simulação offline com os ficheiros anteriormente enviados: 14→35 álbuns, 11 entradas da agenda preservadas, índice histórico intacto. Não é uma simulação com a versão publicada de 435 álbuns nem garante crescimento adicional sobre esse catálogo. O novo disco pode já existir. Os testes dos feeds, das APIs e do circuito usam respostas simuladas inspiradas nos formatos publicados. O ambiente local não consegue resolver DNS para os feeds; a recolha real permanece por confirmar no GitHub. All About Jazz pode não incluir ratings no RSS real, caso em que não serão importados candidatos dessa fonte.

## Referências

- https://pitchfork.com/info/rss/
- https://stereogum.com/category/reviews/album-of-the-week
- https://daily.bandcamp.com/
- https://www.allaboutjazz.com/php/live/rss.php
- https://musicbrainz.org/doc/MusicBrainz_API/Rate_Limiting
- https://musicbrainz.org/doc/MusicBrainz_API
- https://www.wikidata.org/wiki/Property:P436
- https://www.wikidata.org/wiki/Property:P136
- https://www.theguardian.com/help/terms-of-service
