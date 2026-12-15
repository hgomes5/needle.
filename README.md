# needle. v0.4.4 — Adaptive Layout

Atualização incremental sobre a v0.4.3. Substituir os quatro ficheiros de `site/` no repositório, mantendo os restantes ficheiros. Não substituir nem apagar o catálogo, a configuração de sincronização ou os secrets. Não é necessário alterar a Cloudflare. O workflow needle.yml não foi modificado.

- Área desktop do álbum até 1228 px (antes 1116 px), com espaçamentos, tipografia e controlos ajustados à altura disponível.
- Capa quadrada alinhada com os controlos pessoais; título numa linha.
- Informação técnica sempre disponível: em ecrãs excepcionalmente baixos, permite scroll em vez de esconder a informação.
- Layout móvel preservado; fontes imediatamente acima do footer.
- Cache PWA atualizado para v0.4.4. A lógica de abertura nativa TIDAL/Spotify não foi alterada.

Validação: sintaxe JS e Chromium com uma ficha representativa do álbum de Lex Walton (fixture local, não o site integral), em 1600×1280, 1440×1152, 1920×1080, 1366×768, 1280×720 e 390×844. Sem overflow horizontal, dados técnicos visíveis e alinhamento desktop da capa com os controlos. A publicação e os testes com catálogo real continuam a cargo da validação no GitHub Pages.
