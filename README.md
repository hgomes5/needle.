# needle. — Metadata Coverage (v0.4.5)

Requer a correção Identity Recovery já instalada. Substituir os dois scripts de produção e adicionar o teste. Não substituir workflows, catálogo, agenda, dados pessoais ou ficheiros do site. Os dois workflows continuam a executar metadata_pipeline.py.

## O que muda
- Core (edição, faixa, duração, biografia) passa antes do enriquecimento original, usando o mesmo circuito MusicBrainz e respeitando suspensões. As fontes complementares continuam mesmo se esse fornecedor estiver suspenso.
- Discogs: recolhe número de faixas e duração de uma edição original identificada por artista, título e ano, sem contar cabeçalhos nem calcular duração a partir de uma lista com tempos incompletos. Não mistura contagens/durações incompatíveis com os valores existentes. Dados Discogs permanecem temporários e não passam para o catálogo ou a cache permanente; são consultados de novo na publicação. Hoje e amanhã são prioridades na publicação.
- TheAudioDB: consulta também o álbum quando falta editora, através do release-group MBID. Requer correspondência de ID, artista, título e ano. Continua dependente de autorização e chave válida. Não assume que a fonte tenha todos os álbuns.
- Resumo: mantém o indicador estrito core, acrescenta cobertura por campo, resultados úteis por fornecedor, fichas completas com dados guardados e fichas completas incluindo resultados Discogs temporários. Não confundir as duas últimas métricas. Os resultados Discogs temporários de todos os lotes desta execução são contabilizados em memória, não persistidos.
- Sem alteração aos critérios de seleção, agendamento, cache de progresso ou identificação. O número de passagens a rever continua conservador enquanto existem erros/etapas incompletas.

## Como executar
1. Substituir `scripts/extra_enrichment.py` e `scripts/metadata_pipeline.py`, adicionar `scripts/test_metadata_coverage.py`.
2. Executar `needle — revisão do catálogo` uma vez, batches=4, restart_refresh desmarcado. Confirmar os novos indicadores antes de repetir. Os álbuns já tentados mantêm o intervalo de 12 horas antes de nova tentativa.
3. Executar `needle — atualizar e publicar` para publicar e consultar os dados temporários necessários aos álbuns prioritários. Não apagar catálogo/caches.

## Testes
35 testes locais passaram (respostas simuladas, não chamadas reais). Executar a partir da pasta scripts:
`python -m unittest test_core_metadata test_extra_enrichment test_catalog_refresh test_review_batches test_metadata_pipeline test_identity_recovery test_metadata_coverage`

Não dispomos do catálogo real nem de credenciais em ambiente local. A disponibilidade e cobertura reais dos fornecedores ainda têm de ser validadas. Os 2 completos do relatório anterior referem-se ao core, não à interface. Esta correção não resolve uma indisponibilidade externa do MusicBrainz e não garante 505 fichas completas. A duração/contagem do Discogs continua temporária; não é uma solução de armazenamento permanente para todo o catálogo. Não se inferem bit depth ou sample rate das faixas.
