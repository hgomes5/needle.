# needle. v0.3.3 — Sources & Reveal Audio

Atualização incremental sobre a v0.3.2 e Preview Hotfix. Extrair na raiz do repositório, mantendo todos os outros ficheiros. Inclui `.github/workflows/needle.yml`. Não substituir catálogo, agenda, índices de descoberta ou dados pessoais. O workflow antigo do iTunes foi substituído por um índice separado (`site/data/reveal-audio-index.json`), preservando `preview-index.json` no repositório, mas deixando de o utilizar na animação.

## Fontes

As referências da ficha são agrupadas por plataforma. URLs regionais com o mesmo identificador de edição Qobuz são agrupados; IDs distintos e Discogs master/release são preservados. Clicar numa plataforma com várias referências abre uma modal com links e finalidades. A fonte principal de resolução digital aparece primeiro. Testado com os dados reais de Abbey Road (6 referências Discogs, 3 IDs Qobuz) e com Chromium, dados locais, 1440 × 900.

## Pré-escuta

A autorização de uma plataforma para oferecer previews não implica autorização para usar o áudio como parte de uma animação audiovisual. A Apple limita a utilização promocional; Spotify, TIDAL e Deezer restringem combinações com conteúdo audiovisual. Não são usados endpoints privados, cookies de conta, chaves de terceiros nem gravações de outros artistas como substitutos.

O motor aceita uma gravação inicial exata com licença CC BY/CC0 ou autorização audiovisual explícita, através de `site/data/licensed-previews.json` (não criado/substituído automaticamente) ou de um campo `reveal_preview` no álbum. O ficheiro tem chaves iguais ao `id` do catálogo. Exemplo fictício de estrutura — não contém um excerto real:

```json
{
  "id-do-album": {
    "album": "Título exato",
    "artist": "Artista exato",
    "release_year": "2020",
    "title": "Primeira faixa",
    "disc": 1,
    "track": 1,
    "starts_at": 0,
    "credit": "Autor/titular",
    "provider": "Editora",
    "url": "https://example.org/first-track.mp3",
    "source": "https://example.org/release",
    "license_url": "https://creativecommons.org/licenses/by/4.0/"
  }
}
```

A licença deve aplicar-se à gravação e aos demais direitos necessários para a utilização audiovisual; não basta declarar a licença no JSON. Em caso de autorização específica documentada, em vez de `license_url` utilizar `permission: "audiovisual"` e `permission_url` com o documento da autorização. O código verifica os campos, não a titularidade dos direitos. Não incluir URLs privadas, tokens ou conteúdo sem licença. Os excertos são reproduzidos em streaming, nunca descarregados pelo workflow.

## Jamendo (opcional, não configurado por defeito)

Para ampliar as fontes, o workflow suporta a API oficial Jamendo, após registo da aplicação e aceitação dos termos para utilização não comercial. A chave `JAMENDO_CLIENT_ID` deve ser configurada em Settings → Secrets and variables → Actions → New repository secret; não publicar a chave no código. Só são aceites correspondências exatas de artista, álbum, ano, primeira faixa (nome já conhecido), posição e contagem de faixas quando disponível, com licença CC BY ou CC0. Não se alteram os sorteios nem se escolhem músicas de substituição. Consulta-se a API em lotes pequenos, com memória das verificações e limites de falhas. Os resultados podem ser escassos para discos comerciais; não se garante cobertura.

Sem chave Jamendo e sem gravações autorizadas no manifesto, a revelação continuará silenciosa; o workflow informa quantos excertos foram confirmados. O índice antigo do iTunes não é utilizado para a animação. Os botões de ouvir no Spotify e TIDAL continuam disponíveis.

O motor inicia o áudio ao clicar quando já está preparado, faz fade in de 1,1 s e termina no máximo aos 30 s. Ao clicar para encaixar o vinil na ficha, o fade out dura cerca de 850 ms. Cancelamentos de pesquisa pendente impedem arranques tardios. Se o navegador bloquear autoplay, existe botão manual no painel da revelação. Em browsers móveis que não permitem ajustar `HTMLMediaElement.volume`, a paragem continua a funcionar mas o fade pode não ser audível. Não foi testada a reprodução real num dispositivo móvel.

## Testes

- 10 testes JS para agrupamento e áudio (áudio simulado), 9 testes Python do índice e correspondência Jamendo (respostas simuladas).
- 29 testes JS de regressão (links nativos, géneros, animações de capa, Wrapped).
- Teste Chromium da abertura e fecho das modais de fontes com dados locais de Abbey Road.
- Não validado: pedidos reais Jamendo sem Client ID, disponibilidade de excertos autorizados para o catálogo atual, áudio físico e fade no iOS.

Referências oficiais: https://developer.tidal.com/documentation/guidelines/guidelines-developer-terms-3_0 ; https://developer.spotify.com/personal/documentation/policy ; https://developers.deezer.com/termsofuse ; https://performance-partners.apple.com/search-api ; https://devportal.jamendo.com/api_terms_of_use ; https://developer.jamendo.com/v3.0/albums/tracks .
