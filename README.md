# needle. v0.4.7 — Metadata Resilience

Atualização incremental sobre a v0.4.6. Copiar os ficheiros scripts/ para o repositório, mantendo os workflows, secrets, catálogo e caches existentes.

## Comportamento
- MusicBrainz: HTTP 500/502/503/504 sem indicação explícita de limitação permite uma única repetição por pedido após 12 segundos, com máximo de três repetições por operação durante a execução. Respeita a cadência de 2,2 segundos, o prazo e o orçamento de pedidos do cliente.
- Falha persistente suspende a operação afetada (search, lookup ou browse), não os restantes percursos. HTTP 429, 401/403 ou HTTP 503 com Retry-After suspendem o fornecedor durante a execução. As restantes fontes continuam independentes.
- A revisão dá nova prioridade limitada a fichas incompletas com MBID conhecido, sem apagar a contagem anterior. Os álbuns do dia e seguinte mantêm prioridade; dentro da seleção core são favorecidas fichas sem editora, duração ou número de faixas com identificadores disponíveis. A recolha de edição antecede a do artista.
- Novos indicadores: MusicBrainz — novas tentativas e MusicBrainz — recuperações após erro (por operação).

## Executar
1. Substituir os ficheiros incluídos no ZIP.
2. Executar needle — revisão do catálogo com batches=4 e restart_refresh desmarcado.
3. Verificar os novos indicadores, a cobertura guardada e as fontes suspensas. A publicação continua a ser feita pelo workflow habitual.

## Validação
53 testes locais passaram (`cd scripts && python -m unittest discover -p 'test_*.py'`) na árvore reconstruída da v0.4.6, incluindo cinco novos testes com respostas simuladas. Não foram efetuadas chamadas reais às APIs nem testado o catálogo de produção. Nenhuma alteração à interface, à sincronização, aos links nativos ou às permissões das fontes. Esta atualização não garante a disponibilidade do MusicBrainz nem preenche automaticamente a resolução de áudio sem fonte autorizada. Os dados temporários do Discogs mantêm as restrições de persistência anteriores.
