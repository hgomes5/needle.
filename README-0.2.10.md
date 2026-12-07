# needle. v0.2.10 — Desktop app links

Atualização incremental sobre a v0.2.9. Copiar os ficheiros da pasta `site/` para a pasta `site/` do repositório, substituindo os correspondentes e adicionando `native-links.js`. Executar o workflow habitual. Não substituir o catálogo, a agenda ou o workflow. O cache PWA passa para v0.2.10.

- Desktop: os botões com um identificador confirmado tentam abrir a aplicação através de `spotify:album:ID` ou `tidal://album/ID`. O sistema operativo precisa de ter o protocolo associado à app. O TIDAL é experimental no Windows: o formato foi inferido do protocolo de abertura em aplicações desktop; ainda não foi validado na aplicação oficial para Windows.
- O navegador pode apresentar uma confirmação de abertura de aplicações externas. Não existe deteção fiável de apps instaladas a partir de uma página estática. Por isso, depois da tentativa, surge um link discreto «Abrir ... no navegador», sem abrir automaticamente um segundo separador quando a app possa já estar a abrir. Ctrl+clique ou clique do meio mantém o link web normal.
- Álbuns sem ligação direta identificada mantêm a pesquisa web; nenhum ID é inventado. Os comportamentos mobile existentes permanecem intactos.
- Sem chaves API, alteração de sorteios, favoritos, dados pessoais ou animações.

Validação: 11 testes de ligações nativas com navegador e lançamento simulados; verificações de sintaxe JavaScript. A abertura das aplicações reais e o cache atualizado após publicação precisam de validação no Windows.

Referências: https://developer.spotify.com/documentation/web-api/concepts/spotify-uris-ids e https://github.com/Benehiko/tidalt/blob/main/docs/browser-url-handler.md (descrição não oficial do protocolo TIDAL).
