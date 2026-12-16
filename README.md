# needle. v0.4.5 — Clean Foundation

Atualização incremental para a v0.4.4, antes da secção Audiófilos (v0.5.0). Extrair o ZIP na raiz do repositório, mantendo os restantes ficheiros. Incluir os ficheiros ocultos de `.github/workflows/`. Não apagar `site/data`, `site/sync-config.js`, a Cloudflare, os secrets ou o catálogo existente. Nenhum dado pessoal é incluído no ZIP.

## Interface

- O botão Instalar é ocultado (não apenas desativado) em modo standalone, quando o navegador emite `appinstalled`, ou quando deteta a PWA instalada por API compatível. A posição é lembrada neste perfil do navegador e recuperada quando surge uma nova possibilidade de instalação. A sincronização ocupa imediatamente o espaço e a navegação desktop permanece centrada.
- O manifesto mantém o ID, scope e start_url originais e referencia a própria PWA para a deteção nos navegadores compatíveis. Não é necessário reinstalar a PWA.
- Limitação da plataforma: não existe uma API universal que detete instalações/desinstalações entre browsers e perfis. Em particular, Safari pode isolar o armazenamento do browser e da PWA; o modo standalone funciona, mas numa aba separada o botão pode aparecer. A deteção de instalações existentes em browsers compatíveis precisa de ser validada no site publicado.
- Modal de sincronização: campos distintos de nome ao criar e ao associar um dispositivo (incluindo código QR); nomes de 1–60 caracteres ou predefinição do dispositivo. O servidor já aceita e devolve o nome, não exige alteração à Cloudflare.
- Navegação de smartphone até 767 px ocupa a largura útil total, com quatro alvos de toque de igual largura e indicador animado preservado.
- TIDAL e Spotify mantêm `native-links.js` inalterado: tentativa de abertura nativa com fallback web. Cache PWA atualizado para v0.4.5.

## Revisão do catálogo

O catálogo universal e os géneros usam o mesmo `site/data/catalog.json`. Apagar este ficheiro/agenda iria fazer desaparecer os álbuns referenciados pelo histórico, pelos favoritos e pelos perfis sincronizados. Em vez disso, inicia-se uma revisão de todos os álbuns existentes com o motor atual. Mantém identificadores, agenda, dados confirmados e cache; novos géneros confirmados pelo MusicBrainz e ListenBrainz são acrescentados ao filtro de géneros, sem perder as classificações anteriores. Não é um reset destrutivo nem uma nova importação de raiz de todos os candidatos das fontes editoriais.

A revisão é automática a partir da primeira execução após a atualização. `refresh_revision=2` marca uma tentativa com o motor atual, independentemente do campo `checked` antigo. Álbum de hoje e amanhã, outros reservados próximos, depois todos os ainda não revistos. A revisão não deixa álbuns antigos sempre a bloquear os restantes. Uma falha da fonte não apaga os dados já verificados e volta à fila de tentativas. O limite de pedidos e o prazo de segurança de cada lote mantêm-se. Há um contador separado de revistos, pendentes, fichas prontas, tentativas com erros e fontes bloqueadas.

Para novas datas da agenda pública e escolhas por género, o sorteio privilegia álbuns com edição identificada, editora, duração, número de faixas e biografia. A regra 70/30, a ausência de repetições universais, as datas já agendadas e as revelações antigas mantêm-se. Se não houver um candidato completo do tipo pretendido, mantém-se o comportamento anterior. Não se inventam metadados, redes sociais nem resolução digital. Resolução hi-res continua dependente de uma fonte verificável/autorizada.

### Instalação e execução

1. Substituir/adicionar os ficheiros do ZIP na raiz do repositório.
2. GitHub → Actions → **needle — atualizar e publicar** → Run workflow. Deixar `refresh_catalog` desmarcado: a nova revisão arranca automaticamente. Marcar apenas se pretender recomeçar uma revisão completa futura; não marcar em cada execução. O workflow mantém os triggers manual e agendado, nunca push.
3. Opcionalmente, **needle — revisão do catálogo** → Run workflow. Usar `batches=4` (1–8) e `restart_refresh=false`. Cada lote tenta até 24 álbuns, dentro dos limites de pedidos. Para se não houver progresso, se terminar a primeira revisão ou se uma fonte for bloqueada. Esta tarefa é manual, não altera a agenda, não acrescenta álbuns e não publica o site. Partilha a cache de metadados essenciais com a tarefa principal. A próxima execução normal publica os resultados.
4. Consultar o log `Catalog refresh health:` ou o resumo de Actions: `total`, `reviewed`, `pending`, `ready`, `attempted_this_run`, `blocked_sources` e `reviewed_with_errors`. A conclusão da primeira revisão não garante que todas as fontes tenham todos os campos.

A cache de Actions pode expirar/ser removida, ou não ser guardada se a execução falhar; nesse caso, a revisão poderá repetir trabalho. O catálogo, a agenda e os dados pessoais continuam intactos. Não é necessário acrescentar novos secrets.

## Validação local

- 18 testes Python (15 existentes de metadados essenciais + 3 de revisão/seleção), 22 testes Node (metadados, links nativos, QR e Worker/SQLite com dois dispositivos; o nome introduzido chega à base de dados). Total: 40 testes automatizados. Os testes de seleção futura executam as funções reais de `update.py`/`discovery.py` isoladamente, sem depender de todos os módulos de recolha.
- Chromium com os scripts e CSS reais, fixtures de catálogo local e eventos de instalação simulados: 320×640, 360×800, 390×844, 430×932, 768×1024, 1440×900. Confirmados a largura útil da navegação em smartphones, ocultação/deslocação dos botões e campo de nome. Modo standalone simulado passou. Não houve instalação PWA real nem comunicação com a Cloudflare publicada nestes testes.
- Sintaxe JS/Python e YAML verificada; os workflows não incluem `push`.
- A base foi recomposta a partir das atualizações disponíveis; `scripts/update.py` parte da última versão desse ficheiro recuperada (v0.3.1). O repositório integral em produção, catálogo real, chamadas externas, cache Actions e instalação nativa nos dispositivos ainda precisam de ser validados no ambiente publicado. Nenhuma operação foi executada no repositório ou dados em produção.
