# needle. v0.3.6 — Sliding Navigation & Half-star Ratings

Atualização incremental sobre a v0.3.5. Substituir os cinco ficheiros da pasta `site` pelos incluídos neste ZIP. Não apagar os outros ficheiros do repositório, nem substituir `site/data`. Não são necessárias alterações ao workflow, novas credenciais ou limpeza do armazenamento local.

## Navegação
- Um único indicador de 2 px desloca-se e ajusta a largura à palavra ativa (Hoje, Histórico, Favoritos, Wrapped), em 340 ms, mantendo a cor adaptativa. Recalcula a geometria após redimensionamento e carregamento das fontes, incluindo a disposição mobile. Mantém o estado correto ao navegar com o histórico do navegador. Respeita `prefers-reduced-motion`.

## Avaliações
- Cinco estrelas com duas áreas clicáveis por estrela: esquerda = meia estrela; direita = estrela completa. Avaliações de 0,5 a 5 em passos de 0,5; repetir a seleção remove a avaliação. Setas do teclado mudam em passos de 0,5, Home/End selecionam mínimo/máximo, Delete/Backspace limpam a avaliação. Grupo de rádio com etiquetas acessíveis e um ponto de tabulação.
- Mantém a chave de armazenamento e os valores inteiros anteriores. A validação de dados locais, importação/exportação e sincronização entre separadores aceita meias estrelas. Histórico e Favoritos mostram valores com vírgula decimal. Wrapped inclui avaliações fracionárias na média e ordenação.

## Vinis
Sem alterações ao motor de vinis da v0.3.5. O nível 2 está parcialmente implementado: consulta automática de edições oficiais de vinil pelo MusicBrainz (até seis álbuns por execução), mais cinco referências editoriais iniciais. Não há integração automática direta com o Discogs nem fotografias reais de vinis. As variantes são recriações CSS com base na informação documentada; a falta de informação mantém o vinil preto. O índice publicado não foi disponibilizado para confirmar o número de edições reais recolhidas.

## Validação
- Sintaxe dos três JavaScript alterados validada com Node. Teste `node scripts/test_half_stars.cjs` executado da raiz do repositório: todos os 10 valores válidos, 8 valores inválidos, estado guardado, representação das metades, média e ordenação Wrapped passaram.
- Chromium com os ficheiros reais da interface, catálogo local e armazenamento/rede simulados: navegação e alinhamento do indicador, seleção por clique e teclado, persistência do valor e apresentação no Histórico e Wrapped, em 1440 × 900 e 390 × 844. A navegação direta foi bloqueada no ambiente; o teste carregou o HTML, CSS e JavaScript na página de teste. Sem erros JavaScript durante estas verificações.
- Falta confirmar a publicação e atualização da cache na PWA real. O catálogo atual do GitHub e o índice dos vinis não foram substituídos. O código de pré-escutas, os protocolos Spotify/TIDAL, os scripts de recolha e a animação de revelação não foram alterados.
