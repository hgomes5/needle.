# needle. v0.5.3 — Miniaturas Audiofilia

Atualização incremental sobre a v0.5.2. Extrair na raiz do repositório, mantendo os restantes ficheiros. Executar o workflow habitual de atualização e publicação.

- 24 miniaturas quadradas (256 e 512 px), obtidas diretamente das 12 fotografias originais através de Lanczos e guardadas em WebP sem perdas. As fotografias originais permanecem intactas no repositório.
- `srcset` e `sizes` permitem ao navegador escolher a resolução adequada à densidade do ecrã, nos cartões, recomendações e modais. `image-rendering: auto` explicita a suavização normal. Mantém-se o recorte da v0.5.2, sem deformação, incluindo o enquadramento vertical a 30% nos ATH-R30x e SHP9500.
- Cache PWA v0.5.3 com as 24 miniaturas. Não alterar workflows, secrets, motor de recomendações, recolha, catálogo ou metadata.

## Validação

Cinco testes Node passaram. Chromium passou em 1920x1080 DPR 1, 1366x768 DPR 1 e 2, 390x844 DPR 2 e 320x640 DPR 3, incluindo cartões, modais, recomendações, navegação e hierarquia tipográfica. As 24 miniaturas foram verificadas píxel a píxel contra a saída Lanczos; as 12 fotografias originais permaneceram idênticas à v0.5.1. As 24 entradas foram verificadas no manifesto de pré-cache. O teste efetivo do service worker num servidor local foi bloqueado pela política de rede do ambiente (ERR_BLOCKED_BY_ADMINISTRATOR); o funcionamento offline e a apresentação no site publicado ainda não foram validados. Os testes de interface usam dados simulados e fontes locais. A causa exata do efeito granulado no dispositivo do utilizador não está confirmada.
