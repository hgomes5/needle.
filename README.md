# needle. v0.3.11 — Share Redesign & Vinyl Recall

Atualização incremental sobre a v0.3.10. Extrair na raiz do repositório, substituindo apenas os cinco ficheiros de `site/`. Não contém catálogo, agenda, dados pessoais, índices, nem `needle.yml`.

## Partilha
- PNG de 1080 × 1920, com proporções do mockup fornecido: logótipo branco em cápsula preta, padrão diagonal da marca com desaparecimento progressivo, capa quadrada arredondada, título, artista, ano e géneros centrados, rodapé “álbum do dia”.
- Fundo e padrão adaptam-se à paleta da capa, com fallback para a cor do catálogo. A capa não recebe filtros nem alterações cromáticas. Cada bloco de texto usa preto ou branco segundo o contraste do fundo composto. Textos longos ajustam o tamanho e podem ocupar duas linhas; valores extremos podem ser truncados com reticências.
- Mantém o sistema anterior de obtenção da capa, download PNG e partilha nativa quando disponível. Se não for possível incorporar a capa, mantém a ilustração de fallback.

## Vinyl Recall
- Clica na capa de um álbum revelado ou de uma ficha do Histórico/Favoritos. A capa transforma-se num vinil centrado, sem título nem artista. Usa o índice de imagens reais existente quando a imagem está válida e pronta (espera limitada a 500 ms), ou a recriação existente. Mantém o crédito da fonte da imagem real, quando necessário.
- Clica no disco ou fora para regressar à ficha com animação inversa. Enter/Espaço na capa e Escape também funcionam. Respeita a preferência de movimento reduzido.
- A transição não faz novo sorteio, não altera dados pessoais e não inicia pré-escuta. Escolhe a imagem antes do movimento para evitar substituições durante a animação. O disco fica estático no centro por opção de estabilidade.

## Validação local
- Sintaxe JavaScript verificada com Node.js.
- Testes isolados em Chromium: exportação PNG nas dimensões corretas, fundos claro/escuro, texto longo e capa sintética com transporte simulado; abertura/fecho em 1440 × 900 e 390 × 844, teclado, fallback e movimento reduzido. O teste de transição utilizou uma interface mínima e um fornecedor de vinil simulado.
- A abertura do servidor de testes local foi bloqueada pelo ambiente do Chromium. A aplicação completa, as imagens reais online, a atualização efetiva da PWA e a fluidez no dispositivo do utilizador continuam por validar.

## Publicação
O service worker e as referências dos recursos foram atualizados para 0.3.11. Publicar pelo mecanismo habitual do repositório; se o deploy depende do workflow, executá-lo manualmente depois de substituir os ficheiros. Nenhuma alteração ao workflow ou aos seus triggers. Se a PWA ainda mostrar a versão anterior, fechar e reabrir ou atualizar a página.

teste clouflare
