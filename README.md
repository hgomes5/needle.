# needle. v0.2.5 — Ajuste de layout desktop

Atualização incremental sobre a v0.2.4. Substituir os três ficheiros da pasta `site/` no repositório, mantendo os restantes. Executar o workflow de publicação habitual. O rodapé passa a indicar v0.2.5. As referências de cache da PWA foram atualizadas.

## Alterações
- Restabelece a dimensão da capa, a tipografia e o espaçamento em ecrãs com altura disponível.
- Ajusta progressivamente as margens verticais à altura da janela. A grelha técnica volta a duas colunas em janelas altas e conserva três colunas em alturas mais reduzidas.
- A compactação mais forte é reservada a janelas desktop baixas. Não esconde o overflow para forçar o encaixe: os créditos extensos continuam acessíveis.
- Mantém o layout mobile, as modais, os dados pessoais, a agenda, as funcionalidades de partilha e a recolha de dados da v0.2.4.

## Validação local
Chromium, interface real com catálogo e agenda locais (Akusmi — Terra Incognita), sem pedidos externos, sem service worker ativo: zero píxeis de scroll vertical em 1183×1303, 1200×1350, 1200×1200, 1200×1250, 1920×1080, 1920×920, 1366×768, 1280×800, 1440×1000, 1200×1100 e 1024×768. Em 390×844 mantém o scroll normal. A publicação e o cache da PWA precisam de confirmação no alojamento real. Álbuns com textos muito longos, zoom elevado ou janelas menores podem precisar de scroll.
