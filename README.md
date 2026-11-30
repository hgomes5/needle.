# needle. — v0.2.4

Atualização incremental para uma instalação existente da v0.2.3 no GitHub Pages.

## Instalação

1. Extrair o ZIP e copiar as pastas `site/` e `scripts/` para a raiz do repositório, substituindo apenas os ficheiros correspondentes. Não apagar as outras pastas ou ficheiros do repositório.
2. Executar o workflow **needle — atualizar e publicar** (ou deixar o push iniciá-lo). O workflow já existente é suficiente; a nova versão da recolha atualiza os dados do Akusmi e enriquece as fichas progressivamente.
3. Após publicação, abrir a página/PWA e verificar `v0.2.4` no rodapé. Se a versão anterior ainda aparecer, atualizar a página ou fechar e reabrir a PWA.

O pacote não inclui `site/data/catalog.json`, `site/data/agenda.json`, manifesto, ícones, dados pessoais ou alterações ao workflow. Não limpar os dados do navegador: favoritos, avaliações, escolhas diárias e histórico permanecem na mesma chave local.

## Alterações

- PNG de partilha: 1080 × 1920 (9:16), marca centrada, capa quadrada, título/artista/ano e género alinhados à margem esquerda da capa, legenda O ÁLBUM DO DIA centrada em baixo.
- Ficha do artista: ícones SVG de Instagram, Facebook, X, YouTube, TikTok, Bluesky, SoundCloud e Bandcamp, quando existirem ligações identificadas. Redes antes dos links de fonte.
- Recolha: relações do MusicBrainz, propriedades Wikidata, páginas oficiais associadas ao artista e Bandcamp, imagens identificadas e metadados públicos do Instagram quando acessíveis. A ausência de dados ou bloqueios externos não impedem a publicação.
- Fotografias: preferência por fontes verificadas; alternativas em caso de erro; crédito e ligação à fonte. Fotografias externas sem licença aberta confirmada não são copiadas para o repositório e continuam sujeitas aos direitos dos respetivos titulares. Os servidores externos podem alterar as URLs ou impedir a incorporação.
- Correção do enriquecimento: a informação curada da ficha do artista é atualizada mesmo que a versão antiga já esteja no catálogo. As restantes fichas são revistas progressivamente com `profile_v4`.
- Akusmi: Instagram `https://www.instagram.com/akusmi/`, Facebook `https://www.facebook.com/akusmimusic`, X `https://twitter.com/akusmi`, YouTube `https://www.youtube.com/@Akusmi` e Bandcamp. Redes documentadas no Bandcamp e no canal oficial de YouTube. Fotografia de Alex Kozobolis publicada no TwistedSoul, com alternativa no portefólio do fotógrafo.
- Modais: bloqueio de scroll do documento (incluindo dispositivos móveis), scroll interno quando necessário e recuperação da posição ao fechar pelo botão ou Escape. Aplicado também à partilha.
- Desktop: espaçamentos, tipografia e grelha de metadados compactados, sem ocultar créditos. Em conteúdo longo, zoom elevado ou janelas de altura reduzida, o scroll continua disponível para garantir acessibilidade.
- Cache PWA: versão 0.2.4 e parâmetros dos recursos atualizados.

## Fontes Akusmi

- https://akusmi.bandcamp.com/album/terra-incognita
- https://www.youtube.com/@Akusmi
- https://www.erasedtapesmusic.com/composers/akusmi
- https://twistedsoulmusic.org/2022/07/13/album-akusmi-fleeting-future/
- https://www.alexkozobolis.com/portraits/

## Validação

Na instalação de teste montada a partir das versões anteriores: 19 testes Python e 9 testes Node passaram. Verificações sintáticas Python e JavaScript passaram. Em Chromium, foi possível testar a interface com HTML/JS/CSS reais e dados locais simulados (a navegação normal é bloqueada pelo ambiente): PNG de 1080×1920, redes sociais em primeiro lugar, bloqueio/restauração do scroll e ausência de scroll vertical no álbum Akusmi em viewports 1920×920 e 1366×768. A geração testada usou a ilustração alternativa porque as imagens externas não estavam acessíveis no ambiente. A publicação real, carregamento remoto da fotografia e comportamento em dispositivos reais necessitam de confirmação. Não foram efetuadas alterações à agenda, histórico, motor de sorteios, Wrapped ou integração de streaming.
