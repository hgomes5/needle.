# needle. v0.4.3 — Sources & Native Playback

Atualização incremental para a v0.4.2. Copia os ficheiros incluídos para os respetivos caminhos no repositório, incluindo `.github`. Não apagues `site/data`, outros scripts, secrets, configuração Cloudflare, favoritos ou dados de sincronização. Executa manualmente o workflow `needle.yml` para atualizar e publicar. O workflow conserva exclusivamente `workflow_dispatch` e `schedule`.

## Interface
- Retirada a lista de faixas na página e na modal de detalhes. A recolha das faixas continua internamente para a duração total e o número de faixas.
- Retiradas referências sob os créditos e a qualidade de áudio. O botão de texto **Fontes**, centrado imediatamente acima do rodapé, abre uma modal com referências por fornecedor e funções, incluindo créditos, áudio, perfil e fotografia do artista, dados complementares, vinil, fontes editoriais e atribuições. Redes sociais continuam na ficha do artista.
- Retirada a frase sobre resolução da edição digital. Valores técnicos desconhecidos não são inventados. A secção mostra apenas os dados conhecidos e indica explicitamente quando a resolução digital ainda não foi confirmada.

## Áudio
A v0.4.2 apenas lia os campos de áudio legados do catálogo e referências Qobuz manuais; o novo índice core não alimentava estes campos. A v0.4.3 consome `digital_audio`, os suportes oficiais MusicBrainz e a referência CD, sem confundir a norma CD áudio com a resolução do master ou de uma edição digital. Preserva os campos legados e referências manuais verificadas. A resolução máxima da edição Qobuz não é uma medição da gravação original.

Ficha verificada: Lex Walton — ULTIMATE LOVE FOREVER, 26/08/2026, 24 bits / 96 kHz, estéreo, Qobuz: https://www.qobuz.com/se-en/album/ultimate-love-forever-lex-walton/w2cibau6yccdc . Inclui ligação Spotify de álbum confirmada: https://open.spotify.com/album/1HAX0TGlTlX3OPC3itekn7 . A ficha verificada é incorporada mesmo quando existe um cache anterior. A revisão do cache prioriza Hoje, Amanhã e os últimos cinco dias. O catálogo integral e as agendas reais não foram disponibilizados no pacote incremental, pelo que não foi possível verificar os outros quatro álbuns.

### Qobuz opcional
O MusicBrainz não fornece profundidade de bits ou frequência de amostragem de todas as edições digitais. A recolha automática da resolução pelo Qobuz só se ativa com uma chave de aplicação emitida pela Qobuz (`QOBUZ_APP_ID`, secret GitHub Actions) e autorização explícita de utilização/publicação (`QOBUZ_METADATA_AUTHORIZED=true`, variável GitHub Actions). Não utilizar identificadores de aplicações de terceiros. O adaptador procura correspondência única de artista, título, ano, número de faixas, URL de edição e valores válidos; rejeita ambiguidades. Não utiliza scraping e não pede streams. A API autorizada não foi testada com uma chave real. Se não existir autorização, deixa a variável desativada. Fontes: https://static.qobuz.com/apps/api/QobuzAPI-TermsofUse.pdf ; https://developer.tidal.com/reference . A referência editorial factual de Lex Walton e os suportes MusicBrainz não exigem esta chave.

## TIDAL / Spotify: regra permanente
`site/native-links.js` contém um módulo independente: links de álbum validados, tentativa nativa primeiro, fallback HTTPS quando a aplicação não é aberta, intents Android Chromium com package e fallback explícitos. Em desktop/iOS/outros browsers, protocolo nativo e fallback após 2,2 segundos se a página permanecer visível e focada. Não é possível detetar com certeza se uma aplicação está instalada a partir de uma página web; o browser controla o diálogo de confirmação e pode bloquear navegação ou emitir blur por outros motivos. Não abrir outro separador se a perda de foco/visibilidade indicar passagem para a app. Ctrl/Cmd+clique conserva o comportamento explícito do browser. Onde não há ligação de álbum confirmada mantém a pesquisa web anterior; o índice core tenta recuperar ligações diretas das relações MusicBrainz. Não inventar IDs. Não alterar este comportamento em futuras versões sem pedido do utilizador. Referência Spotify: https://developer.spotify.com/personal/documentation/ios/tutorials/content-linking .

## Testar
- Abrir Hoje e um álbum do Histórico, desktop/mobile. Verificar «Fontes», ausência de referências inline e ausência de lista de faixas mesmo na modal compacta.
- Verificar Lex Walton (24 bits, 96 kHz) e os cinco álbuns recentes. No GitHub Actions, copiar `Core metadata health:` e as linhas `Core metadata:` com os dados de áudio se faltarem resultados.
- Testar TIDAL e Spotify com e sem aplicações instaladas, especialmente Edge/Windows e Android. Os testes locais simulam protocolos, intents, foco e fallback; não têm acesso aos programas instalados nem ao site publicado.
- Confirmar versão 0.4.3 no rodapé. Se a PWA ainda mostrar a versão antiga, fechar e reabrir após a atualização do service worker. Não limpar dados do site.
