# needle. v0.3.7 — Authentic Vinyl Editions

Atualização incremental para uma instalação v0.3.6. Extrair na raiz do repositório, mantendo os restantes ficheiros. Não substituir o catálogo, agenda, índices de pré-escutas ou dados pessoais. O script iTunes e a revelação de áudio não são alterados.

## Configuração da Fanart.tv (primeira opção)

1. Criar conta em https://fanart.tv/ e abrir https://fanart.tv/get-an-api-key/.
2. Criar uma **Project API Key**, descrevendo o needle. como aplicação pública gratuita de descoberta de álbuns, com reprodução de imagens de discos na revelação. Confirmar com o fornecedor/titulares que a utilização das imagens no site público é permitida. A chave não equivale, por si só, a autorização dos direitos das imagens.
3. No repositório GitHub: Settings → Secrets and variables → Actions → Secrets → New repository secret. Nome `FANART_API_KEY`; valor: a chave. Não colar no código, README ou chat.
4. A chave permite pesquisar automaticamente candidatos. Para ativar imagens quando a respetiva utilização estiver autorizada, em Actions → Variables → New repository variable, criar `VINYL_ART_PERMITTED_SOURCES` e indicar `fanart` (ou uma lista separada por vírgulas dos fornecedores efetivamente autorizados). Não ativar indiscriminadamente fontes cujas imagens não têm direitos de reutilização confirmados.

## Discogs (segunda opção, opcional)

Em https://www.discogs.com/settings/developers, gerar um personal access token. Criar um repository secret `DISCOGS_TOKEN`. A procura valida artista, título e formato de edição. A API Discogs distingue metadados CC0 de fotografias restritas, e estabelece condições de atualidade e atribuição: https://support.discogs.com/hc/en-us/articles/360009334593-API-Terms-of-Use .

Só incluir `discogs` na variável de fontes permitidas após confirmar que a utilização pública proposta das imagens e ligações é permitida. O índice publicado não entra no histórico Git; imagens Discogs não entram no cache entre execuções nem no cache de imagens da PWA, e a referência expira após seis horas. O workflow habitual corre duas vezes por dia, pelo que a cobertura Discogs pode desaparecer entre execuções; nesses períodos regressa ao vinil recriado. Não se altera a cadência geral nesta versão. Não se guardam ficheiros fotográficos no repositório.

## Cover Art Archive (terceira opção)

Sem chave. Pesquisa apenas edições oficiais de vinil sem outros formatos misturados e imagens aprovadas `Medium`, não capas. A classificação Medium não garante um disco completo. Para seleção automática exige descrição de vinil/disco e imagem circular com transparência. Para ativar a publicação, incluir `caa` na variável apenas se os direitos da utilização pública estiverem confirmados. https://musicbrainz.org/doc/Cover_Art_Archive/API

## Aprovação individual de uma fotografia

Em alternativa à autorização ao nível da fonte, `scripts/vinyl_art_approved.json` permite aprovar um URL exato retornado pela API. Só adicionar quando verificados identidade, disco completo centrado e direitos de utilização na app. Exemplo fictício de estrutura (substituir pelo URL real retornado, não utilizar literalmente):

```json
{
  "https://assets.fanart.tv/fanart/music/exemplo.png": {
    "full_disc": true,
    "permission": "Referência documental da autorização para apresentação pública",
    "credit": "Autor / Fanart.tv"
  }
}
```

Uma aprovação individual permite também fotografias opacas já revistas manualmente, desde que mostrem um único disco completo centrado numa imagem quadrada. O JSON vem vazio; não há fotografias reais incluídas. Não escrever dados privados na referência da autorização. Não confundir imagens comunitárias com uma fotografia autêntica de uma prensagem específica.

## Publicação e diagnóstico

Executar workflow habitual Actions → needle — atualizar e publicar → Run workflow (main). Procurar a etapa `Identificar imagens de vinil (Fanart.tv, Discogs, CAA)` e enviar a linha `Vinyl art health:`. Esta apresenta candidatos por fonte, falhas, imagens disponíveis, configuração das chaves (só booleanos) e número de pedidos. Limite de seis álbuns por execução, priorizando a agenda, e máximo de 60 pedidos por fornecedor. Falhas isoladas não apagam dados das outras fontes. O índice é gerado em `site/vinyl-art/index.json` após o commit do catálogo; não é necessário criar o ficheiro manualmente. Sem credenciais, sem imagens autorizadas ou se a imagem não carregar durante o início da revelação, mantém-se o vinil recriado da v0.3.5.

## Testes

`python -m pip install Pillow` e `python -m unittest discover -s scripts -p test_vinyl_art.py` (13 testes, respostas simuladas). Teste opcional: `python scripts/test_vinyl_browser.py` com Playwright e Chromium em `/usr/bin/chromium`, a partir de repositório completo. Testes locais de revelação em 1440×900, 390×844 e falha da imagem em 390×844. Sintaxe JavaScript e YAML verificadas. Não foi feita validação live com chaves reais, nem medida a cobertura do catálogo. A imagem utilizada nos testes era um PNG circular sintético, não uma imagem da Fanart.tv. A transição usa o disco como camada completa durante a rotação e faz aparecer a capa na fase de encaixe. A pré-escuta mantém-se independente.
