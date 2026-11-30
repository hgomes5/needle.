# needle. — 0.1.0

Um álbum por dia, escolhido para todos os visitantes. Página pública, sem conta, em português de Portugal. HTML/CSS/JavaScript nativos, Python 3.12 para a atualização, GitHub Pages para alojamento. Não é necessário Node, npm ou um backend.

## Publicar no GitHub Pages

1. Cria um repositório **público**, por exemplo `needle`, no GitHub, com a branch `main`.
2. Extrai o ZIP. Coloca **todo o conteúdo** na raiz do repositório, incluindo a pasta oculta `.github`. Não coloques a pasta `needle-0.1.0` inteira dentro do repositório.
3. Em **Settings → Pages → Build and deployment → Source**, escolhe **GitHub Actions**.
4. Em **Actions → needle — atualizar e publicar → Run workflow**, escolhe `main` e executa. Se o workflow não estiver visível, confirma que `.github/workflows/needle.yml` está na raiz e que Actions está ativo.
5. No final, consulta o URL publicado em **Settings → Pages**. Normalmente é `https://UTILIZADOR.github.io/needle/`.

O workflow precisa de poder escrever na branch `main` e publicar no ambiente `github-pages`. Se o repositório impedir o push do bot, ajusta as permissões e regras da branch (Settings → Actions → General e Settings → Rules). Se houver alterações concorrentes, volta a executar o workflow. Não é preciso configurar chaves. A atualização está agendada para as 03:17 e 15:17, hora de Lisboa. GitHub Actions pode atrasar ou suspender tarefas agendadas em repositórios públicos inativos.

## Testar localmente (Windows)

Com Python instalado, abre PowerShell na pasta extraída:

```powershell
py -3 -m http.server 8000 --directory site
```

Abre `http://localhost:8000` no browser. Não abras o HTML diretamente por `file://`, porque o carregamento dos JSON e a PWA dependem de HTTP. O pacote contém a agenda de 30/11 a 02/12/2026; para uma data posterior, corre `py -3 scripts/update.py` com acesso à Internet antes do teste. O modo offline só usa o catálogo incluído:

```powershell
py -3 scripts/update.py --offline
py -3 -m unittest discover -s scripts -v
```

## Funcionamento

- O sorteio é feito no script, não no navegador. Cada bloco fixo de dez dias, iniciado em 30/11/2026, contém sete dias de lançamentos recentes e três de clássicos, em ordem pseudoaleatória. A escolha usa apenas álbuns ainda não atribuídos. A janela de seis meses é de calendário.
- `site/data/agenda.json` é o registo público das escolhas. O script nunca altera entradas existentes e prepara hoje e os dois dias seguintes. Se não existir um candidato elegível, deixa a data indisponível e tenta novamente na atualização seguinte; não troca de categoria nem repete discos. O histórico começa no lançamento, não inventa datas anteriores. Uma data perdida não é preenchida retroativamente.
- O botão apenas revela a edição comum a todos. Limpar a cache não permite sortear um disco diferente. GitHub Pages é estático: um utilizador técnico pode consultar os JSON, descobrir as escolhas futuras e manipular o relógio do dispositivo. Não existe imposição segura de acesso temporal no servidor. Os dados pessoais são locais e podem ser apagados ou exportados/importados. A edição muda à meia-noite de Lisboa.
- Tema adaptado por análise da capa quando o servidor da imagem permite CORS, com cor definida no catálogo como alternativa. Sem conta, anúncios, analytics ou reprodução integrada.
- Os links TIDAL são diretos quando confirmados; caso contrário abre uma pesquisa. A disponibilidade no serviço pode depender da região e subscrição.
- A PWA inclui manifesto, ícones e service worker para cache do site e JSON. As capas externas podem precisar de rede. No Android/Chrome, usa Instalar; no iOS/Safari, Partilhar → Adicionar ao ecrã principal. A opção depende do browser.

## Fontes e limitações do catálogo

A primeira versão inclui 14 álbuns (7 recentes + 7 clássicos) com comentários originais. A atualização tenta acrescentar lançamentos a partir do feed oficial Pitchfork Best New Albums; só aceita correspondência exata de artista/título e um release-group do MusicBrainz classificado como Album, sem tipos secundários além de Live. A data original precisa de estar completa e dentro da janela. A atualização dos clássicos usa a série MusicBrainz da Rolling Stone 500 Greatest Albums 2023, em lotes até 20, excluindo coletâneas, EPs e bandas sonoras identificadas. O catálogo não contém ainda os 3.000 clássicos propostos inicialmente. Esta fonte suplementa a seleção inicial com referência ao Acclaimed Music. Não se copia o texto das críticas. Entradas automáticas têm uma nota genérica claramente assinalada, até edição manual de `comment`.

O MusicBrainz fornece metadados e créditos de algumas edições, com pedidos espaçados a pelo menos 1,15 s. Nem todas as relações ou capas existem. O Cover Art Archive fornece capas quando disponíveis, e algumas entradas usam um URL externo de capa indicado na referência crítica; verifica os direitos de utilização dessas imagens antes de alargar a distribuição pública. Qobuz/Bandcamp são fontes manuais para resolução digital de edições concretas. Não se consulta uma API privada de TIDAL ou Qobuz. Não se assume que a edição digital tenha a resolução do master original. O catálogo pode ser enriquecido manualmente no JSON com `original`, `original_medium`, `original_bits`, `original_khz`, `bits`, `khz`, `edition`, `format`, `audio_source`, `studio`, `producers`, `engineer`, `mastering`, `credit_source` e `tidal`. Não preencher sem evidência.

Fontes: https://pitchfork.com/info/rss/ · https://musicbrainz.org/doc/MusicBrainz_API · https://coverartarchive.org/ · https://www.acclaimedmusic.net/ · https://musicbrainz.org/series/bb3d9d84-75b8-4e67-8ad7-dcc38f764bf3 · https://www.qobuz.com/

## Estado de validação

Testes unitários da agenda (70/30, ausência de repetições, invariância a alterações de ordem, janela de seis meses, integridade de referências e catálogo vazio): passaram. JavaScript e service worker: verificação sintática Node passou. O ambiente de desenvolvimento bloqueou o navegador Chromium (ERR_BLOCKED_BY_ADMINISTRATOR) e as chamadas externas não foram executadas. A atualização online, o carregamento real de capas, a PWA e a publicação efetiva precisam de ser validados na primeira execução do GitHub Actions e num browser real. A recolha automática é experimental e pode exigir ajustes se o feed mudar ou o MusicBrainz não tiver dados. O site não foi publicado numa conta GitHub.
