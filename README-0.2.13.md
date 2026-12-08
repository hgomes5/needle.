# needle. — v0.2.13 | Seamless Reveal & First-track Preview

Atualização incremental sobre a v0.2.12. Copiar os seis ficheiros de `site/` para a pasta correspondente no repositório, mantendo `site/data`, restantes recursos e `.github` intactos. Fazer commit e executar o workflow habitual. Não requer serviços pagos, credenciais, alterações ao catálogo ou à agenda. A PWA utiliza a nova cache `needle-v0.2.13`.

## Revelação
- O movimento e a rotação do vinil terminam aos 3,3 s; o fragmento da capa aparece imediatamente em fade de 420 ms. A fase central continua a durar 4 s.
- A capa do candidato é preparada em segundo plano, incluindo após a alteração da seleção de géneros. Se a rede atrasar a imagem, o fade começa assim que a capa está disponível, sem atrasar o resto da revelação.
- O encaixe aguarda a conclusão efetiva da animação. A imagem final é alinhada com a capa já existente na interface; verifica-se o seu carregamento, a geometria e o raio real dos cantos. Durante a troca, a imagem animada mantém-se sobre a imagem definitiva, desaparecendo suavemente em vez de ser retirada num único frame. As sombras e os efeitos de movimento regressam gradualmente.
- A segunda fase continua dependente de clique/toque. O sorteio diário continua único. O modo de movimento reduzido mantém-se.

## Pré-escuta da primeira faixa
- Consulta a iTunes Search API no catálogo português antes do clique para identificar o álbum. Exige correspondência de título, artista, ano e (quando conhecido numericamente) número de faixas. Faz uma consulta das faixas e seleciona exclusivamente a faixa 1 do disco 1, nunca outra música.
- A consulta de metadados não reproduz áudio nem altera o sorteio. No clique de revelação é tentada a reprodução da pré-escuta oficial em streaming. Entrada em fade de 1,1 s e saída nos últimos 1,3 s, com limite máximo de 30 s de áudio. Continua durante a fase central e o encaixe, caso ainda esteja a tocar. Não volta a tocar ao recarregar ou regressar à ficha.
- Mostra um pequeno controlo para parar, a identificação da faixa, atribuição `provided courtesy of iTunes` e ligação promocional ao iTunes Store com o badge oficial. Não sincroniza áudio com vídeo nem guarda o ficheiro de áudio. O service worker exclui pedidos de áudio e vídeo. Não altera os botões TIDAL e Spotify.
- Se não existir uma pré-escuta verificável, a revelação decorre normalmente em silêncio. Se o navegador bloquear a reprodução automática (por exemplo, quando a pesquisa termina depois do clique), surge um controlo para iniciar manualmente. Os navegadores que não permitem controlar o volume por JavaScript podem não aplicar o fade de áudio. A Apple não garante que o excerto promocional comece no segundo zero da gravação original; trata-se de uma pré-escuta da primeira faixa, não de uma extração dos seus primeiros 30 segundos. A duração também pode ser inferior.
- A reprodução é interrompida ao mudar de separador da aplicação, abrir uma plataforma de streaming, ocultar ou sair da página. Os pedidos de metadados consultam apenas os servidores oficiais; não há proxy.
- Documentação: https://performance-partners.apple.com/search-api (inclui termos para uso promocional, atribuição e streaming); https://marketing.services.apple/itunes-identity-guidelines.

## Validação
- Sintaxe JavaScript e service worker verificados.
- 12 verificações automatizadas de correspondência de álbum/faixa, validação de origem HTTPS e ligação de loja.
- Testes Chromium com catálogo, capa e respostas de áudio simulados: desktop 1440 × 900, mobile 390 × 844, movimento reduzido. Verificadas a duração de 4 s, etiqueta inicialmente invisível e visível após a rotação, a sobreposição da capa animada e da capa definitiva (diferença inferior a 1 px), ausência de deslocação na troca, preservação do sorteio, entrada e saída do áudio e paragem ao atingir 30 s. Sem erros JavaScript observados.
- O ambiente não permite resolver o domínio externo do iTunes. Não foi possível confirmar a disponibilidade efetiva das pré-escutas, o início instantâneo com rede real ou os efeitos de áudio no hardware móvel. Confirmar no GitHub Pages/PWA.
