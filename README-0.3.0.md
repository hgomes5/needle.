# needle. v0.3.0 — Discovery Engine

Atualização incremental sobre v0.2.13. Não substitui os ficheiros reais de `site/data` nem o histórico do utilizador. Não requer chaves de API, serviços pagos ou alterações à configuração do Pages.

## Instalação

1. Extrair o ZIP para a raiz do repositório, mantendo os caminhos (incluindo `.github/workflows/needle.yml`). Substituir os ficheiros existentes e acrescentar os novos.
2. Fazer commit na branch `main` e executar uma nova execução do workflow **needle — atualizar e publicar** (Actions → Run workflow). Não usar Re-run de uma execução antiga, que pode usar a versão anterior do workflow.
3. Verificar a etapa **Atualizar catálogo e agenda**, o Summary da execução e o ficheiro `site/data/discovery-health.json`, que será criado automaticamente.
4. Confirmar que o catálogo contém pelo menos 34 entradas, se ainda contém os mesmos 14 discos de 8/12/2026 e a execução ocorrer nessa data. O número efetivo depende do catálogo existente, da data e da disponibilidade das fontes.

## Ficheiros

- `scripts/discovery.py`: importação de candidatos, índice persistente, classificação inicial e novas tentativas com limitação de pedidos.
- `scripts/discovery_seed.json`: reserva editorial de 20 álbuns adicionais, 12 históricos e 8 recentes à data de 8/12/2026; incorporada de forma idempotente.
- `scripts/update.py`: recolha, agenda append-only, transição de recentes para históricos e enriquecimento prioritário independente.
- `scripts/test_discovery.py`: testes do novo motor.
- `.github/workflows/needle.yml`: recolha antes do enriquecimento; mantém o hotfix da publicação.
- `site/wrapped-share.js`: seleção por género e cálculo de datas coerente com o motor.
- `site/index.html`, `site/sw.js`: versão, informação e cache PWA.

## Fontes e limitações

A reserva é baseada em seleções editoriais Rolling Stone, NPR Music, The Guardian e Pitchfork. O importador tenta dois feeds (Pitchfork e Stereogum) e 26 séries editoriais indexadas no MusicBrainz. As séries são obtidas por JSON, com alternativas XML e tabela HTML apenas quando uma resposta bem-sucedida não contém candidatos interpretáveis. O sistema não tenta contornar respostas de limitação de pedidos; espera, tenta novamente e interrompe o acesso ao servidor em caso de falhas persistentes. As listas já indexadas ficam guardadas. Não são feitas recolhas automáticas diretas das listas do Guardian ou NPR nesta versão.

O orçamento de importação por execução é um limite, não uma quantidade garantida: até 350 candidatos das séries, além da fila de feeds, sujeitos ao tempo, ao estado das fontes e à validação de tipo, data e identidade. O objetivo de 3.000 históricos e 500 recentes não foi atingido; o catálogo inicial é uma reserva de segurança. A informação técnica pode estar incompleta enquanto decorre o enriquecimento. Sem uma classificação confirmada, um álbum não aparece no filtro por género; géneros do artista são assinalados como aproximação. Não são inventados créditos ou resoluções de áudio.

A agenda mantém os IDs e datas já publicados. O motor procura 7 recentes e 3 históricos por cada bloco de dez dias (a contar de 30/11/2026), mas utiliza o outro grupo quando não existem candidatos; regista `requested_kind` e um aviso. Se ambos esgotarem, regista dias em falta. A regra de não repetição é garantida na agenda pública, mas não entre escolhas privadas de dispositivos diferentes. Álbuns com mais de seis meses podem entrar no conjunto histórico sem reescrever a agenda. Os dados pessoais continuam no navegador.

## Diagnóstico

O resumo inclui contagens do catálogo, reserva, classificação de géneros, candidatos indexados, fontes com erros, falhas de interpretação, avisos de reserva inferior a 14 e datas sem álbum. `classic-index.json` deixa de ser apenas uma lista vazia: contém filas de candidatos, caches e estados de processamento quando a recolha funciona. Um erro de acesso à rede não apaga dados nem é tratado como um sucesso da fonte.

## Validação local

31 testes Python e 30 testes JavaScript passaram no ambiente de desenvolvimento, incluindo testes simulados de fontes, erros HTTP, datas, duplicados, tipos de álbum e regressões das funcionalidades existentes. Com os três JSON reais do utilizador, a reserva aumenta o total de 14 para 34, todos classificados, sem alterar as 11 entradas existentes; simulação do bloco 10–19 dezembro com 7 recentes e 3 históricos. O seletor devolveu 24 candidatos distintos em 8/12/2026 sem histórico privado adicional. A rede externa não esteve disponível para testar a recolha real nesta execução. A publicação, os pedidos reais e o crescimento em massa precisam de validação no GitHub.
