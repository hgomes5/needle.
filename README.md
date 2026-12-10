# needle. v0.3.5 — History, Modal Motion & Vinyl Editions

Atualização incremental da v0.3.4. Extrair o ZIP e substituir os ficheiros homónimos, incluindo `.github/workflows/needle.yml`. Não substituir nem apagar `site/data` ou outros ficheiros existentes. Não há chaves novas. A publicação normal atualizará a PWA.

## Alterações

- Histórico e Favoritos: seletor de lista/grelha; escolha independente guardada em `needle.view.history` e `needle.view.favorites`. Duas colunas em mobile, quantidade variável em desktop. Mantém ordenação cronológica, estados pessoais e abertura da ficha.
- Capas: miniaturas WebP com máximo de 400 × 400 px para até 365 álbuns da agenda atual/passada, processadas até 24 por execução. O GitHub Actions reutiliza o diretório `site/collection-art` por cache; não o inclui no commit. `collection-art/index.json` associa o ID à miniatura e à URL original. O navegador prepara até 12 capas de coleção em segundo plano quando não está em modo de poupança de dados, dá prioridade às primeiras visíveis e usa lazy loading nas restantes. A cache PWA preserva até 180 imagens. Sem miniatura ou se ela falhar, tenta a capa original e alternativa; sorteios personalizados fora da agenda pública usam esta via. O carregamento da capa grande e a sua animação não passam a usar miniaturas.
- Modais: abertura de 240 ms, fecho de 180 ms, fade e ligeira escala/deslocação, com animação do backdrop. O diálogo continua aberto e o scroll da página continua bloqueado durante a saída. Escape, botão e clique exterior nos diálogos que já o suportavam mantêm o comportamento. Respeita a preferência de movimento reduzido.
- Vinis: `scripts/vinyl_index.py` consulta até 6 álbuns por execução, primeiro as próximas edições públicas, depois os restantes candidatos. Usa a API do MusicBrainz, apenas edições oficiais com formato vinil e descrição suficientemente explícita. Evita interpretar cor de embalagem/etiqueta como cor do disco. Se o motor de descoberta tiver suspendido pedidos ao MusicBrainz nesse dia, adia a consulta. O índice `site/data/vinyl-index.json` é criado e atualizado pelo workflow (não incluído no ZIP); as variantes confirmadas são preservadas, pesquisas sem variante são repetidas após 45 dias. O `vinyl_seed.json` contém cinco referências documentadas de partida (Bandcamp dos artistas, Rhino, Newbury Comics, loja John Coltrane). A correspondência usa o MBID do grupo de lançamento, depois o ID interno do catálogo. As variantes suportadas são cor sólida, translúcida, marmoreada e splatter quando a cor base e a secundária estão explicitamente identificadas. São recriações CSS aproximadas, não fotografias, não o disco original garantido. A etiqueta continua a mostrar o fragmento da capa; a animação do encaixe, temporização e áudio são mantidos. A edição identificada aparece na revelação e a ligação da fonte é incluída em “Por trás do disco”. Se não houver variante válida, permanece o vinil preto genérico. Não tenta adivinhar imagens de picture discs ou copiar fotos do Discogs sem licença.

## Verificação

- 22 testes Python (`test_collection_vinyl`, `test_share_art`, `test_itunes_index`) e 26 JavaScript (`test_reveal_preview`, `test_source_links`, `test_native_links`) passaram. A implementação `reveal-preview.js` permanece byte a byte igual à da v0.3.4.
- Teste Chromium com assets reais injetados e respostas simuladas (navegação bloqueada neste ambiente): alternância lista/grelha, preferências separadas, fecho animado com lock, vinil laranja translúcido e encaixe; grelha mobile com duas colunas. Sem erros JavaScript durante este teste.
- A transferência real das miniaturas, a cache entre execuções, a consulta online de variantes e a reprodução da pré-escuta na PWA publicada ainda precisam de validação. O catálogo atual do GitHub não está no ambiente, pelo que o teste usou os ficheiros enviados antes e não os substitui.

## Logs a consultar após publicação

- `Identificar variantes documentadas de vinil`: `Vinyl editions: N documented; M albums attempted.`
- `Preparar miniaturas do Histórico e Favoritos`: `Collection thumbnails: N/M available; X attempted.`

Se ambas as etapas falharem, o catálogo continua a funcionar com as capas remotas e o vinil preto.
