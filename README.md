# needle. v0.3.4 — iTunes Preview Priority

Atualização incremental sobre a v0.3.3. Extrair na raiz do repositório, incluindo `.github/workflows/needle.yml`. Não apagar os ficheiros restantes. Não inclui catálogo, agenda, índices ou dados pessoais. O README v0.3.3 descreve a versão anterior: o índice iTunes volta a ser consultado nesta versão.

## Prioridade

1. `site/data/preview-index.json`: ligações iTunes já verificadas, válidas por até oito dias. O novo `scripts/itunes_index.py` prepara estas referências, começando pelos próximos álbuns da agenda. Recupera o mecanismo de retry do Preview Hotfix (até três tentativas por pedido, backoff, Retry-After, pausa após duas falhas consecutivas, limites de tempo e pedidos). Uma falha não elimina ligações existentes.
2. Se não existir referência válida, pesquisa pública iTunes Search API no navegador, limitada e espaçada, validando artista, álbum, disco 1, faixa 1, nome da faixa se conhecido, e domínios HTTPS da Apple. Uma verificação negativa recente é respeitada para evitar pedidos repetidos.
3. Se a Apple não devolver resultado válido, ou o áudio falhar antes de iniciar, tenta os excertos autorizados do índice da v0.3.3 (editoras/Jamendo, este último continua opcional). Não usa outra faixa como substituto.
4. Sem resultado, a revelação funciona em silêncio. Se o browser bloquear o autoplay, o painel de pré-escuta permite iniciar por toque.

## Reprodução

Pré-escuta promocional independente, em streaming, na interface de descoberta do próprio álbum; inclui a atribuição `provided courtesy of iTunes` e a ligação à loja com o badge oficial da Apple. Não há download, cache de áudio, vídeo nem sincronização de áudio com vídeo. O áudio usa o seu próprio tempo de reprodução, limitado a 30 segundos, com fade in de 1,1 s e fade out natural de 1,3 s; ao sair da vista de revelação, fade out de 850 ms. Se o utilizador sair antes da resposta da pesquisa, a reprodução não começa. O excerto promocional pode não ser o início literal da gravação.

Condições da API: https://performance-partners.apple.com/search-api . A utilização tem de permanecer promocional, não como banda sonora de vídeo ou entretenimento independente. Não há garantia de disponibilidade para todos os discos, nem de autorização para outros usos audiovisuais. O volume em alguns navegadores móveis pode não ser controlável por JavaScript.

## Instalação e diagnóstico

Substituir os ficheiros do ZIP na raiz. Executar o workflow e consultar `Preparar pré-escutas iTunes da primeira faixa (apenas ligações)`. Procurar a linha `Preview index: ... pré-escutas confirmadas ... links disponíveis.` A etapa autorizada da v0.3.3 continua separada. Após publicação, atualizar a página/PWA e verificar v0.3.4 no rodapé. Testar na próxima revelação diária. Não é necessário configurar API keys para o iTunes.

## Validação

13 testes Python do índice e 9 testes JavaScript (respostas e áudio simulados). Sintaxe JS e YAML verificada. O ambiente não consegue resolver o domínio itunes.apple.com, pelo que a pesquisa real, reprodução real e comportamento do volume em mobile não foram confirmados. O GitHub continua sujeito a falhas de serviço 502 e à disponibilidade do catálogo PT. A alteração não garante a existência de uma pré-escuta para cada disco.
