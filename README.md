# needle. v0.4.1 — Connected Interface & Metadata

Atualização incremental sobre a v0.4.0. Copiar apenas os ficheiros incluídos, preservando todos os outros.

## Instalação

1. Substituir os ficheiros de `site/`, `scripts/`, `tests/` e `.github/workflows/needle.yml` incluídos. O pacote **não** inclui `site/sync-config.js`, `site/data/`, nem `cloudflare/`. Mantém o URL do Worker existente, a D1, os dados pessoais, o catálogo e a agenda.
2. Configurar as fontes autorizadas de enriquecimento complementar (abaixo).
3. No GitHub Actions, executar manualmente o workflow `needle — atualizar e publicar`. Continua a existir apenas `workflow_dispatch` e a execução agendada às 03:17 e 15:17, hora de Lisboa. O `git push` interno que grava o catálogo não foi removido.
4. Confirmar v0.4.1 no rodapé. Se a PWA ainda mostrar a versão anterior, fechar e reabrir a aplicação após a publicação. Não apagar armazenamento local.

## Sincronização

A navegação tem uma coluna central independente dos botões do lado direito. Em ecrãs estreitos, fica numa linha própria centrada. O botão de sincronização está junto de Instalar e fica verde escuro quando a associação local está ativa. Não significa que o último pedido remoto tenha acabado: a informação de estado continua dentro da modal. Instalar usa o pedido nativo quando disponível, ou apresenta instruções do navegador.

A exportação/importação anterior foi transferida para a modal de sincronização; funciona mesmo sem ligação ao Worker. Exporta o mesmo formato que antes (revelações, estados de álbuns), sem incluir a chave privada ou credenciais.

Para associar por QR: abrir a sincronização num dispositivo associado, carregar em Mostrar código QR, ler com a câmara nativa de outro dispositivo de confiança, abrir o endereço do needle. e confirmar Ligar este dispositivo. O QR é produzido no próprio navegador por uma biblioteca incluída (licenças em site/QR-LICENSE.txt e site/QR-ADAPTER-LICENSE.txt), sem serviços externos. O código fica no fragmento do endereço, que não é enviado nos pedidos HTTP; o cliente retira-o do URL ao carregar a página. O QR é a chave privada completa: não partilhar, fotografar ou ler com aplicações que enviem conteúdos para servidores. Não existe leitor de câmara dentro da PWA nesta versão. Em alguns sistemas, o QR abre a página no navegador em vez da PWA instalada; nesse caso usar o código textual no contexto de armazenamento pretendido. A infraestrutura Cloudflare e o protocolo existente não mudaram.

## Enriquecimento complementar

Novo `scripts/extra_enrichment.py`. Cria um índice separado (`site/enrichment-extra/index.json`) publicado no artefacto Pages, sem sobrescrever dados confirmados. Os créditos do Discogs só são selecionados para artista, título e ano coincidentes e não são guardados no catálogo. Cada crédito tem atribuição. Fotografias externas e biografias só são consultadas mediante autorização/configuração explícita. Etiquetas Last.fm são apresentadas separadamente, sem alterar o sorteio.

Em Settings → Secrets and variables → Actions → Variables, criar **Repository variable** `EXTRA_ENRICHMENT_PERMITTED_SOURCES`. Exemplo de valor, apenas depois de confirmar as permissões para os dados e imagens em causa: `discogs,fanart,theaudiodb,lastfm`. A variável dos vinis (`VINYL_ART_PERMITTED_SOURCES`) permanece independente e inalterada.

Secrets (Repository secrets):
- `DISCOGS_TOKEN` — já existe.
- `FANART_API_KEY` — já existe.
- `THEAUDIODB_API_KEY` — chave de projeto autorizada para o uso público pretendido; https://www.theaudiodb.com/free_music_api (não usar chave de teste se não autorizada).
- `LASTFM_API_KEY` — https://www.last.fm/api/account/create ; aceitar termos e confirmar adequação ao projeto.

Sem chave/variável, a fonte não é chamada. Não há credenciais no frontend. Cada execução tenta até 10 álbuns, com prioridade à agenda próxima e rotação por data de verificação. Os pedidos são limitados e os fornecedores são suspensos perante falhas. O log `Extra enrichment health:` indica fontes ativadas, pesquisas, falhas e entradas disponíveis. Não assumir disponibilidade em produção antes de confirmar esse log.

Discogs: a informação só é mostrada durante 5h55 após recolha e não é guardada no cache persistente; apenas timestamps de tentativas. O JSON do deploy estático permanece no alojamento até à publicação seguinte (que pode ocorrer depois da validade), apesar de o cliente não mostrar os créditos expirados. A frequência de 12 h não garante disponibilidade contínua. Manter a fonte desligada se a autorização não abranger esta forma de publicação. Para disponibilidade contínua seria necessário negociar autorização apropriada ou uma consulta autenticada em tempo real.

Fanart.tv: `artistthumb`, MBID do artista, ordenação por votos, fallback de foto. TheAudioDB: MBID e nome, origem, género/estilo, data e biografia de fallback; fotos externas apenas quando identificadas como CC e autorizadas. Last.fm: etiquetas de álbum com identificação confirmada. Não são copiadas fotografias destes fornecedores para o repositório.

Qobuz / Bandcamp / AllMusic / Rate Your Music: sem scraping automático; o Qobuz exige acesso autorizado à API e o AllMusic utiliza dados licenciados. O Bandcamp não fornece uma API pública geral para estes créditos, e não foi confirmado acesso autorizado ao RYM. As referências anteriores permanecem. Foi criado `scripts/extra_verified.json` (inicialmente vazio) para adicionar dados de edições concretas e referências após verificação e permissão. Por exemplo:

```json
[
  {"id":"ID_DO_ALBUM_NO_CATALOGO","artist":"Artista exato","title":"Álbum exato","provider":"qobuz","source":"https://www.qobuz.com/...","permission":"Autorização/verificação documentada","edition":"Edição específica e ano","bits":24,"khz":96}
]
```

Exemplo estrutural, não uma edição real. Para `bandcamp`, `allmusic`, `rym`, utilizar a URL exata da fonte, `fields` com créditos factuais autorizados e a referência de permissão. Não inferir resolução a partir da plataforma, master ou formato. Este mecanismo não equivale a uma integração automática dessas quatro APIs.

## Validação local

- 9 testes originais do cliente/Worker/SQLite e 2 testes de QR passaram; QR decodificado com OpenCV.
- 6 testes do enriquecimento complementar passaram com respostas simuladas.
- Testes de regressão JS de meias estrelas, ligações nativas, fontes, Wrapped, previews e géneros passaram.
- Chromium isolado com HTML/CSS/JS reais, catálogo de teste e fetch simulado: 1440×900 e 390×844, capa quadrada alinhada a 1440×900 em casos com e sem guia de escuta, menu centrado, botões e modal sem erros; partilha PNG 1080×1920 validada com arte de fallback. O glow foi comparado visualmente com o mockup. Em ecrãs estreitos e textos excecionalmente longos, o alinhamento é limitado pela largura disponível e a legibilidade tem prioridade.
- A navegação para uma página de teste foi bloqueada pelo ambiente. Falta validar a PWA publicada, a abertura de convites QR em dispositivos reais, o visual com capas reais e chamadas aos fornecedores em produção. Não foi feita uma nova publicação do Worker.
