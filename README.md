# needle. v0.5.2 — Ajustes visuais

Atualização incremental sobre a v0.5.1. Extrair na raiz do repositório, mantendo os outros ficheiros (incluindo os 12 WebP em `site/audio-gear/`). Executar o workflow habitual de atualização e publicação.

- Audiofilia: os contentores das fotografias mantêm proporção 1:1 e as imagens preenchem todo o interior (`object-fit: cover`), sem deformar. As fotografias originais não são modificadas; as extremidades podem ser recortadas na apresentação. Enquadramento vertical afinado para ATH-R30x e SHP9500.
- Ficha do álbum: título a utilizar a largura disponível de `.hero-info`, com limite tipográfico superior e nova medição após a escala desktop. A assinatura do artista mantém a fonte e o estilo, com tamanho até 80% do título efetivamente apresentado. O título continua numa linha; títulos muito longos em ecrãs estreitos reduzem o tamanho para caber.
- Metadata: conteúdo, estilos, cores e tamanho original mantidos. Nenhuma alteração ao motor de recomendações, recolha, catálogo, sincronização ou links nativos. Cache da PWA versionada para 0.5.2. Não é necessário alterar workflows ou secrets.

## Validação local

Cinco testes Node do motor de recomendações passaram. O teste de navegador Chromium passou com dois cenários (Lex Walton e Public Enemy), em quatro resoluções (1920×1080, 1366×768, 390×844, 320×640), incluindo 12 fotografias, fichas, recomendações, título numa linha, hierarquia tipográfica e metadata a 14px. Usou-se uma cópia reconstruída dos pacotes anteriores, dados simulados e fontes locais do sistema (sem carregamento das fontes externas). A publicação e o funcionamento da cache no site real não foram testados.
