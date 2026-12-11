# needle. v0.3.9 — Reveal Stability

Atualização incremental sobre a v0.3.8. Copiar os ficheiros para os mesmos caminhos no repositório, incluindo `.github/workflows/needle.yml`. Não substituir catálogo, agenda, índices ou dados pessoais.

## Workflow
O trigger `push` foi retirado. Mantêm-se `workflow_dispatch` e o calendário de 03:17 e 15:17, hora de Lisboa. A publicação continua a guardar os dados gerados no repositório através do commit/push interno do workflow. Depois de carregar todos os ficheiros, iniciar uma nova execução manual em Actions, no branch main. Não usar Re-run de um commit anterior.

## iTunes
Mantém-se o iTunes em primeiro lugar, seguido de fontes autorizadas. O identificador oficial Apple de Pugnello (6778540217) passa a ser consultado diretamente; só é aceite a primeira faixa, correspondente ao álbum e metadados. O navegador também pode pesquisar álbuns e consultar o ID encontrado, em vez de depender só de pesquisa de faixas. Resultados negativos para os álbuns prioritários não impedem nova tentativa. O índice do navegador é atualizado periodicamente e há diagnóstico `Preview album:` e mensagens de erro de reprodução na consola. Não há ficheiros de áudio no pacote. Mantêm-se o limite de 30 s, fades e atribuição iTunes. A existência da página Apple Music não garante um previewUrl no catálogo PT, e o browser pode bloquear play() após pesquisa assíncrona; o botão de reprodução continua disponível nesse caso.

## Vinil
As fotografias opacas já não são aceites apenas por parecerem centradas: têm de passar na deteção do contorno, com recorte circular refinado e ligeira margem interior. A configuração de cache muda para recalcular os candidatos. No navegador verifica-se a proporção do recorte. A fotografia real só é usada se estiver carregada no início da revelação, evitando trocas a meio da rotação; caso contrário usa-se a recriação. A legenda tem espaço reservado, removendo alterações de layout durante a rotação. A deslocação deixa de reiniciar por eventos de resize sem alteração geométrica; elimina-se o overshoot, e o filtro de sombra pesado do disco real em rotação. Sem alterações aos direitos/permissões, sem armazenamento de fotos modificadas.

## Testes
44 testes Python e 10 JavaScript com dados simulados; cinco cenários Chromium (desktop/mobile, PNG real simulado, fallback, fotografia recortada). A imagem específica usada para Pugnello e o índice iTunes publicado não estavam disponíveis; a foto anexada mostra a capa quadrada. A disponibilidade real de áudio e a precisão do recorte dessa edição requerem confirmação após publicação. Não apagar os dados pessoais para testar.

Enviar `Preview album:` de Pugnello, `Preview index:`, `Vinyl art selected:` e `Vinyl art health:` após nova execução. Se o álbum já foi revelado, atualizar não reabre a revelação automaticamente.
