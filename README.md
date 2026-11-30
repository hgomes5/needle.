# needle. — 0.1.1 | atualização incremental

## Atualizar a instalação existente (não criar outro repositório)

1. Extrai o ZIP na raiz de uma cópia **atual** do repositório GitHub, ou carrega os ficheiros extraídos na raiz do repositório existente. Confirma a substituição dos ficheiros de código. Não apagues nem substituas `site/data/catalog.json` ou `site/data/agenda.json`: estes dois ficheiros **não estão incluídos** no ZIP de atualização, de propósito.
2. Mantém a configuração de Pages e o endereço atual. Faz commit/push para `main` (ou carrega os ficheiros pelo GitHub). O workflow já existente corre automaticamente; também podes usar Actions → needle — atualizar e publicar → Run workflow.
3. Aguarda que o workflow termine no GitHub e atualiza a página. O rodapé deve indicar v0.1.1. Se ainda vires a versão antiga, atualiza novamente; o novo service worker é instalado automaticamente. Não precisas de limpar os dados do site (isso apagaria os favoritos e avaliações locais).

## O que muda

- O evento `visibilitychange` deixa de reconstruir a página indiscriminadamente. Atualização de dados após 15 minutos, sem redesenhar se o álbum visível for igual. Na mudança de dia, mantém a regra de meia-noite de Lisboa. Favoritos, estado ouvido e estrelas mudam sem reconstruir o álbum. Cache de capas com limite de 60 entradas, fallback quando disponível; a cor amostrada também é reutilizada na sessão. Uma imagem externa pode continuar indisponível se a fonte falhar.
- Nome do artista abre uma ficha com biografia, origem, tipo, datas, géneros e fontes, quando disponíveis. MusicBrainz + Wikidata + Wikipédia (excertos atribuídos e licenciados CC BY-SA). Preferência por português, inglês como alternativa. Sem consulta por nome ambíguo à Wikipédia: usa ligações da entidade MusicBrainz. Algumas fichas iniciais têm uma alternativa editorial verificada.
- A recolha MusicBrainz consulta até três edições oficiais do ano original, incluindo relações ao nível das gravações, e regista os links das fontes. Apresenta também mistura, duração, faixas e formatos de edição. Se não há crédito do ano original, não atribui automaticamente crédito de remaster a gravação original.
- Os links de edições Discogs, Bandcamp, Qobuz e TIDAL que o MusicBrainz documenta são apresentados quando encontrados. Os dados verificados manualmente em `scripts/verified.json` são adicionados sem substituir valores existentes; inclui nove novas referências de resolução Qobuz e créditos de artistas/editoras. Resolução Qobuz de uma edição e região específicas, não promessa de qualidade TIDAL. O CD áudio é uma referência PCM de 16 bits/44,1 kHz apenas quando existe edição CD documentada. Não comprova resolução do master. Gravação analógica não tem profundidade de bits ou frequência de amostragem original. Não se usam APIs privadas nem se inventam valores.
- O enriquecimento corre em lotes até oito álbuns por execução, priorizando a agenda e preenchendo o restante catálogo progressivamente. Dados não obtidos podem ser revistos nas execuções posteriores. O catálogo continua a ser atualizado com Pitchfork e MusicBrainz; os limites das fontes mantêm-se. Os comentários editoriais novos continuam a ser genéricos quando não há uma nota individual verificada. Não existe ainda um catálogo de 3000 clássicos ou garantia de resolução digital automática para todos os discos.
- Agenda, proporção 70/30, histórico, dados locais, PWA, exportação/importação e links TIDAL mantêm-se. Não é necessário configurar chaves novas.

## Validação

Com os dados existentes no repositório, `python -m unittest discover -s scripts -v` executa oito testes (agenda e enriquecimento). Também foram verificadas a sintaxe JavaScript e Python. O navegador de teste bloqueou o acesso ao servidor local; a correção visual e as integrações externas devem ser confirmadas no GitHub e num navegador real. Para verificar localmente: `python -m http.server 8000 --directory site` e abrir http://localhost:8000. Não é necessário recompilar nem instalar dependências.

Fontes técnicas: https://musicbrainz.org/doc/MusicBrainz_API · https://www.mediawiki.org/wiki/Extension:TextExtracts · https://www.wikidata.org/ · https://support.tidal.com/hc/en-us/articles/17412130162961-HiRes-FLAC-audio. As URLs das fontes de créditos e resolução constam no ficheiro `scripts/verified.json` e são publicadas nos álbuns.
