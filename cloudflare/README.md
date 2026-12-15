# needle. — Seamless Sync (v0.4.0)

## Deploy (Cloudflare)

1. Na pasta `cloudflare/`, com Wrangler autenticado, cria a D1:

   ```sh
   npx wrangler d1 create needle-data
   ```

2. Edita `wrangler.toml`: coloca o `database_id` devolvido e `ALLOWED_ORIGIN` igual à origem pública da app (por exemplo `https://UTILIZADOR.github.io`, **sem** `/needle/` nem barra final). Se já usares o namespace de rate limiting `10401`, escolhe outro identificador numérico único na tua conta. A configuração cria o Worker `needle-sync`, binding D1 `DB` e rate limiter `PUBLIC_LIMIT` (limite aproximado por IP para criação/associação, não global).

3. Inicializa e publica:

   ```sh
   npx wrangler d1 execute needle-data --remote --file=schema.sql
   npx wrangler deploy
   ```

4. Abre `https://<worker>.workers.dev/health`. Deverá devolver `{"ok":true,"version":1}` (teste de disponibilidade, não testa a D1).

5. Em `site/sync-config.js`, preenche o URL HTTPS **do Worker**, sem caminho adicional:

   ```js
   window.NEEDLE_SYNC_URL = 'https://needle-sync.<subdominio>.workers.dev';
   ```

   Publica os ficheiros da pasta `site` no repositório normal. Não é preciso colocar chaves da Cloudflare no GitHub nem modificar `needle.yml`. O URL do Worker não é secreto. Com a configuração vazia, a aplicação continua local.

## Utilização e ensaio inicial

- Abre `Sincronização` no rodapé; exporta primeiro os dados pessoais pelo modal Sobre, como precaução.
- Gera um código e guarda-o em segurança. Num segundo navegador (ou dispositivo), abre a mesma aplicação e introduz esse código. O primeiro perfil não exige conta. O código completo tem 43 caracteres e 256 bits aleatórios.
- Confirma favoritos, álbuns ouvidos, avaliação 4,5, histórico e preferências lista/grelha; muda um favorito num dispositivo, avalia um álbum no outro e usa `Sincronizar agora`. Testa offline com o segundo dispositivo e volta a ligar a Internet. Não testes com dados importantes antes de confirmar estes passos.
- As alterações são enviadas após aproximadamente 1,2 s sem novas interações, com consulta ao abrir/regressar à aplicação, ao recuperar ligação, e a cada dois minutos enquanto visível. O estado local mantém-se se o serviço falhar. O Wrapped é recalculado a partir dos dados pessoais sincronizados. Em caso de conflito no mesmo campo vence a última alteração aceite pelo servidor; para o álbum de um mesmo dia vence a primeira revelação aceite (dois dispositivos offline podem mostrar temporariamente escolhas diferentes). Ao associar um dispositivo com dados anteriores, o perfil remoto prevalece nos conflitos, mantendo os itens locais não conflitantes.
- A renovação do código revoga os restantes dispositivos; liga-os novamente com o novo código. Desligar localmente preserva os dados neste navegador. Eliminar o perfil apaga as linhas ativas do D1 e revoga todos os dispositivos; não apaga as cópias locais nem elimina imediatamente backups geridos pela Cloudflare (Time Travel). Sem código e sem dispositivos ligados não há recuperação por email.

## Segurança e desenho

Duas tabelas: `profiles` (snapshot cifrado, revisão, chave de dados envolvida, hash da prova do código) e `devices` (hash da credencial, identificador e nome opcional do dispositivo). O código é aleatório; o navegador deriva prova de associação e chave de envolvimento em domínios separados. Cada perfil tem chave de dados AES-256-GCM aleatória e cada cifra tem nonce aleatório de 96 bits. A chave de dados só é desencriptada no cliente. O Worker recebe uma prova de associação, não o código privado nem a chave de dados em claro. Os nomes de dispositivos e metadados técnicos ficam em claro. O navegador guarda localmente a credencial, código, chave e dados; quem tiver acesso ao navegador ou executar JavaScript malicioso na origem pode aceder a eles. Esta solução não protege contra um frontend adulterado, nem foi auditada externamente. Renovar o código invalida a associação anterior mas não recupera dados/cifras já copiados por terceiros.

O cliente combina mudanças por campo, e o Worker aplica compare-and-swap por revisão, com novas tentativas em conflito. O snapshot cifrado tem limite de 750.000 caracteres (~550 KB úteis); máximo de 20 dispositivos por perfil. Não são enviados ficheiros de música, imagens, catálogo, nem chaves de terceiros. O CORS só permite a origem configurada; a autorização usa credenciais independentes e consultas parametrizadas. O rate limiter é proteção inicial contra abuso, não uma quota global; acompanha o consumo Cloudflare antes de abrir o serviço a grande escala.

## Testes

`node --test tests/test-sync.mjs` (Node 22.13+; executar na raiz do repo). Inclui o Worker real sobre um adaptador SQLite em memória que imita o binding D1, criptografia e dois clientes com armazenamento isolado. Não substitui testes na Cloudflare real nem testes de integração completa na PWA. Não foram utilizadas credenciais reais.
