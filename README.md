# needle. v0.5.1 — Audiofilia / fotografias

Atualização incremental para a v0.5.0. Copiar o conteúdo do ZIP para a raiz do repositório, mantendo os restantes ficheiros. Executar o workflow habitual de atualização e publicação. Não executar a revisão do catálogo.

- 12 fotografias WebP fornecidas pelo utilizador, copiadas sem alteração nem recompressão, uma por modelo, em `site/audio-gear/`.
- Fotografias nos cartões de recomendações, no catálogo de Audiofilia e nas fichas individuais. Enquadramento integral sem recorte (`object-fit: contain`).
- «Como ouvir este disco»: ícone de headphones em vez da seta, texto de 14 px (antes 12 px), mesma posição abaixo de Partilhar.
- Removida a frase «Curvas ilustrativas, relativas a uma referência neutra. Não são medições dos equipamentos.»; as curvas continuam a ser genéricas, não medições.
- Cache PWA versionada: imagens locais incluídas no precache, sem alterar a cache das capas dos discos.
- Sem alterações ao motor de recomendações, dados pessoais, sincronização, APIs, catálogo, workflows ou links nativos.

## Correspondência das imagens

| Modelo | Ficheiro |
|---|---|
| Truthear HEXA | hexa.webp |
| LETSHUOER D02 | d02.webp |
| SIMGOT EW300 | ew300.webp |
| Truthear ZERO: RED | zero-red.webp |
| SIMGOT EA500 LM | ea500lm.webp |
| Kefine Delci | delci.webp |
| Philips SHP9500 | shp9500.webp |
| Audio-Technica ATH-R30x | r30x.webp |
| AKG K361 | k361.webp |
| FiiO JT1 | jt1.webp |
| Audio-Technica ATH-M40x | m40x.webp |
| Samson SR850 | sr850.webp |

## Validação

Testes em cópia local reconstruída dos pacotes anteriores, com catálogo simulado e imagens reais do pacote: 11 testes Node e quatro dimensões Chromium (1920×1080, 1366×768, 390×844, 320×640). O site publicado não foi alterado. O precache depende da instalação bem-sucedida do service worker após publicação.
