# needle. v0.6.4 — Ajustes de interface e vinil

Atualização incremental sobre a v0.6.3. Extrair o ZIP e copiar os ficheiros para os caminhos correspondentes no repositório, mantendo os restantes recursos. Fazer commit e executar o procedimento habitual de publicação no GitHub Pages.

## Correções

- Removido do HTML o SVG brand-mark: a marca na navegação passa a ser apenas o nome needle.
- Centragem vertical da ficha .album-layout no espaço útil entre o cabeçalho e o footer, com margens verticais automáticas e espaçamento simétrico. Quando a informação excede a altura disponível, é preservado o scroll, sem cortar conteúdo. O mobile mantém o fluxo vertical normal.
- Audiofilia: os cartões dos equipamentos recomendados recuperam o contorno neutro; o botão «A minha coleção» recebe o mesmo contorno dourado da assinatura selecionada.
- Histórico: a avaliação pessoal usa o dourado das estrelas da ficha e dos favoritos, sem alterar a avaliação ou a cor dos outros estados.
- Modais: fundo e texto usam a paleta cinzenta escura da interface atual.
- Vinil: o elemento decorativo anterior foi substituído por um disco no DOM, alinhado ao centro vertical da capa. O mesmo elemento viaja até ao centro e regressa por transformação à posição de repouso, sempre atrás da capa na hierarquia visual. Não há substituição por um segundo disco, animação de opacidade no disco, regresso à capa quadrada ou troca de imagem na chegada. O movimento mede a geometria real da posição de repouso, incluindo o zoom adaptativo e os redimensionamentos. A interface esmaece separadamente, sem esmaecer o disco. O retorno demora 1050 ms. No mobile o disco parte de trás da capa, conservando a largura da ficha.
- Preservadas as fontes de vinil documentado e a recriação de referência. Respostas de imagens que cheguem durante o percurso não substituem o disco que está em movimento. A revelação diária, áudio e preferências não foram alterados.
- O cache do service worker e as URLs dos recursos passam para 0.6.4.

## Validação

- 36 testes Node aprovados: os 30 testes anteriores ajustados aos requisitos atuais e 6 novos testes de geometria/estado do vinil. Verificam a centragem matemática, o CSS zoom de 82%, viewport estreito, regresso à transformação identidade, Escape prematuro, carregamento tardio e movimento reduzido.
- Sintaxe dos scripts e integridade do pacote verificadas. O teste Playwright tests/test-interface-063.py foi estendido para verificar alinhamento vertical e identidade do disco durante a animação, contornos, cores e modais em quatro resoluções.
- O executável Chromium continua indisponível neste ambiente. Os testes de navegador não foram executados; a validação visual no navegador real, especialmente do movimento e geometria, fica por confirmar. Os testes de estado não equivalem a uma validação de píxeis.

Sem alterações ao catálogo, imagens, dados locais, motor das recomendações, sincronização ou workflows.
