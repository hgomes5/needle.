# needle. v0.4.6 — Direct Metadata Recovery

Atualização incremental sobre a v0.4.5 Metadata Coverage. Copiar os ficheiros da pasta scripts para o repositório, mantendo os restantes ficheiros. Não substituir nem apagar o catálogo, a agenda, as caches, a configuração Cloudflare ou os dados pessoais. Os workflows existentes continuam a executar o pipeline comum, sem trigger push.

## Alterações
- Operações MusicBrainz separadas: pesquisa textual, consulta direta por MBID, consulta de entidades relacionadas (browse). Um HTTP 503 sem Retry-After na pesquisa ou browse suspende apenas essa operação; um HTTP 503 no lookup, HTTP 401/403/429 ou uma resposta 503 com Retry-After suspende o host. Intervalo partilhado de 2,2 s entre pedidos MusicBrainz.
- Reutilização do grupo de edição já conhecido no catálogo, no índice core e nas referências MusicBrainz. Se browse não estiver disponível, utilizar IDs de edições devolvidos pelo grupo, cache e, se necessário, o identificador de edição do ListenBrainz, validando a resposta da edição (título, artista, grupo e ID).
- Se não existir MBID de grupo, a recuperação pelo endpoint de mapeamento do ListenBrainz só é tentada se existir uma faixa conhecida e LISTENBRAINZ_TOKEN já configurado. A correspondência é validada pelo artista, faixa, álbum, grupo e ano. Sem esses dados, não adivinhar IDs; tentar a pesquisa quando estiver operacional.
- O enriquecimento original usa o mesmo cliente MusicBrainz do core, com memoização e limites partilhados de frequência, mantendo orçamento próprio. A recolha diária regista a operação que falhou para o pipeline comum poder respeitar a suspensão adequada.
- A revisão preserva metadata-review.json (versão e chaves existentes). As fichas incompletas já tentadas, com grupo conhecido, podem ser selecionadas para uma nova tentativa imediata uma vez; parte da capacidade de cada lote é reservada para continuar a primeira passagem. As tentativas seguintes respeitam o intervalo existente.
- Fontes complementares e restrições de autorização/persistência mantidas. Não altera a interface, links nativos, sorteio, sincronização ou PWA.

## Executar
1. Substituir os quatro ficheiros de produção e adicionar o teste incluído.
2. Executar `needle — revisão do catálogo` com `batches=4` e `restart_refresh=false`.
3. Verificar no resumo `MusicBrainz — pedidos por operação`, `MusicBrainz — respostas bem-sucedidas por operação`, `MusicBrainz — falhas por operação` e `Cobertura por campo (dados guardados)`.
4. Quando a cobertura estiver confirmada, executar o workflow habitual de publicação. Não ativar `refresh_catalog` nem reiniciar as caches.

## Validação
48 testes Python passaram localmente, incluindo os nove novos testes de recuperação direta. Testes com respostas HTTP simuladas; não foram efetuadas chamadas reais às APIs nem uma execução no repositório remoto. Os testes usam os módulos recuperados dos pacotes incrementais anteriores, não uma cópia integral do repositório publicado. A resposta HTTP 200 observada no computador do utilizador não garante disponibilidade do endpoint no GitHub Actions. Sem MBID ou faixa conhecida/token, o mapeamento ListenBrainz não resolve automaticamente todos os álbuns.
