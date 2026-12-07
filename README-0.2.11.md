# needle. v0.2.11 — Adaptive Reveal

Atualização incremental sobre a v0.2.10. Substituir os quatro ficheiros da pasta `site` no repositório, mantendo os restantes ficheiros e os dados. Executar o workflow habitual do GitHub Pages. A versão da cache PWA foi incrementada.

- Título do álbum numa linha, com tamanho ajustado ao espaço disponível e recalculado quando a janela ou as fontes mudam.
- Favorito e ouvido passam da capa para a zona de avaliação, mantendo as estrelas e os dados locais.
- O estado de revelação e o contador passam para a mesma frase na barra de data.
- A ficha desktop usa a altura efetiva disponível. Primeiro mantém a escala normal, depois reduz até 75%. Em caso de conteúdo invulgarmente longo, disponibiliza o comentário e/ou os créditos completos em modais. Uma janela extremamente baixa ainda pode exigir scroll interno, nunca ocultação dos dados. Histórico e Wrapped mantêm o scroll necessário.
- Contexto do álbum numa modal independente, sem deslocar a capa. A modal mantém o texto e a fonte.
- Ligações HTTPS oficiais de Spotify e TIDAL, sem aviso de fallback na interface. A abertura na app nativa depende da associação de ligações, das preferências do utilizador e do próprio serviço; uma página GitHub Pages não pode determinar de forma fiável a instalação de apps desktop. O comportamento Android anterior é preservado. O antigo `site/native-links.js` já não é carregado e pode ser eliminado opcionalmente.
- Sequência de revelação de 1,8 s com vinil, capa e tipografia. Executada apenas após a primeira revelação bem-sucedida naquele dia, nunca em recarregamentos ou navegação no histórico. Respeita a preferência por movimento reduzido.

## Validação
`node --check` em app.js e sw.js. Teste isolado em Chromium com HTML/CSS/JS reais, dados e armazenamento simulados (a navegação local foi bloqueada). Dimensões 1920×1080, 1366×768, 1183×1303 e 1024×768: sem scroll do documento nem da ficha nos casos testados, incluindo comentário/créditos extensos. Em 390×844: título numa linha e scroll normal. Confirmados: mesma posição e dimensão da capa ao abrir/fechar contexto, favorito/ouvido/estrelas, ausência de aviso web, overlay de reveal e ausência de repetição ao redesenhar. Não foi possível validar fontes e capas externas, PWA publicada ou abertura nativa no Windows neste ambiente.

Catálogo, agenda, dados pessoais, workflow, fontes manuscritas, motor de animação da capa, Wrapped e funcionalidades existentes não são substituídos.
