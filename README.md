# needle. v0.2.2 — Share & Wrapped

Atualização incremental sobre a v0.2.1. Extrair o ZIP na raiz do repositório, substituindo os ficheiros correspondentes e incluindo `.github/workflows/needle.yml`. O GitHub Actions publica a página após o push. Não apagar as pastas existentes nem substituir `site/data`, os ícones, o manifesto PWA ou os restantes scripts de catálogo. Não são necessárias chaves API, novas contas, nem serviços pagos.

## Partilha do álbum do dia

Depois de revelar a escolha de hoje, o botão **Partilhar** abre uma pré-visualização de um cartão PNG de 1080 × 1350 (4:5), com capa, título, artista, ano, género (quando conhecido), data da edição e identidade needle. As cores são extraídas da capa quando disponível. O PNG é gerado localmente no navegador. É possível guardá-lo, partilhá-lo através do menu nativo do sistema quando suportado, ou copiar a recomendação em texto com a ligação à página.

O novo passo do workflow prepara cópias das capas públicas da agenda dos próximos três dias, incluindo hoje, no artefacto publicado (não as adiciona ao histórico Git). Assim, o canvas pode utilizar uma imagem da mesma origem, evitando bloqueios CORS. Se a fonte não responder, for demasiado grande, ou não autorizar a transferência, tenta-se a imagem remota diretamente; quando nenhuma estiver disponível, é apresentada uma alternativa gráfica de disco com aviso explícito. As capas continuam a pertencer aos respetivos titulares. A partilha nativa de ficheiros depende do navegador/SO; guardar PNG e copiar a recomendação são alternativas.

## needle. Wrapped

O novo separador **Wrapped** apresenta uma retrospetiva mensal ou anual. Escolher o ano e, no modo mensal, o mês. Inclui edições disponíveis, álbuns revelados, ouvidos, favoritos, quantidade de avaliações, média de classificação, duração conhecida dos álbuns marcados como ouvidos, géneros e artistas mais presentes entre os ouvidos, e até cinco discos mais bem avaliados e favoritos. Clicar num disco abre a sua ficha; voltar regressa à retrospetiva. Nenhuma edição futura ou álbum de hoje ainda não revelado é mostrado.

Os totais são agrupados pela data original da edição diária, usando o estado pessoal atual. As versões anteriores não registam datas ou tempos de audição efetivos, pelo que a retrospetiva não é um registo de reprodução do TIDAL/Spotify. A duração é uma soma das durações conhecidas, não minutos efetivamente escutados. O armazenamento local `needle.personal.v1` mantém-se inalterado; favoritos, avaliações, audições e importação/exportação continuam compatíveis. Não há sincronização entre dispositivos.

## Validação

- `node --check site/app.js`, `node --check site/wrapped-share.js`, `node --check site/sw.js`.
- `node --test scripts/test_wrapped.cjs` (6 testes).
- `python -m unittest discover -s scripts -p 'test_*.py'` (15 testes na base v0.2.1 com esta atualização aplicada, incluindo 3 testes da preparação de capas).
- A navegação automatizada em Chromium foi bloqueada pelo ambiente (`ERR_BLOCKED_BY_ADMINISTRATOR`). A composição visual, a transferência real das capas no GitHub, a partilha nativa e a atualização PWA necessitam de confirmação no ambiente publicado.

## Teste após publicação

1. Confirmar v0.2.2 no rodapé; se necessário, fechar e reabrir a PWA.
2. Revelar hoje (caso ainda não revelado), abrir Partilhar e verificar a capa no PNG.
3. Guardar a imagem; num telemóvel compatível, testar a partilha nativa.
4. Marcar um álbum como ouvido, atribuir estrelas, guardar nos favoritos e abrir Wrapped; alternar entre mês/ano e verificar as métricas e a navegação para a ficha do álbum.
5. Confirmar que os sorteios e dados locais anteriores se mantêm.
