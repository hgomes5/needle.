# needle. v0.6.3 — Interface

Atualização incremental sobre a v0.6.2. Extrair o ZIP e copiar os ficheiros para os caminhos correspondentes no repositório, mantendo os restantes recursos. Fazer commit e executar o workflow habitual do GitHub Pages. Não substituir nem apagar o catálogo, capas, fotografias dos equipamentos, configuração de sincronização ou workflows.

## Alterações

- **Hoje / ficha do álbum:** disposição das referências fornecidas, com capa e representação visual do vinil, título maior que a assinatura do artista, ano junto ao artista, botões TIDAL, Spotify e Partilhar numa fila no desktop; favoritos, ouvido, meias estrelas e ligação para Audiofilia na fila seguinte. Em ecrãs estreitos, as ações reorganizam-se. O temporizador fica por baixo das ações. Três cartões: créditos, qualidade de áudio e formato, e Histórico recente (até quatro edições anteriores, com navegação funcional). O vinil visível atrás da capa é ilustrativo; a animação existente continua a utilizar as imagens de vinil documentadas quando disponíveis. Não há selo sobre a capa nem ligação Termos & Privacidade; mantêm-se Sobre o needle., Fontes e a versão. Não são criadas contas, definições fictícias ou valores técnicos não confirmados.
- **Favoritos:** pesquisa por álbum, artista ou data, insensível a acentos; Todos (ordem habitual), Por data (mais recentes primeiro, segundo clique inverte a ordem), Classificação (melhores primeiro, meias estrelas preservadas e discos sem classificação no fim). Mantém lista/grelha e a preferência já guardada; na ausência de preferência, abre em grelha. A opção Adicionar aos favoritos abre o Histórico para escolher um álbum e marcá-lo. Não altera os favoritos automaticamente.
- **Audiofilia:** remoção das quatro frases solicitadas e contorno dourado idêntico ao da assinatura selecionada nos equipamentos recomendados da coleção. Mantém a explicação baseada em dados quando existe, a nota de metodologia, as fotografias e o modal de coleção. Não inventa classificações para equipamentos.
- **Wrapped:** estilo da referência: área de progresso, cinco métricas, dois pares de painéis, barras douradas e listas de álbuns. Mantém a lógica existente, os números do utilizador e os seletores Mensal/Anual.
- **Arranque mobile:** impede renderização antes de o catálogo estar pronto, evita a animação de entrada da ficha simultânea à medição do título, aplica a geometria inicial antes da pintura, usa viewport estável e ignora redimensionamentos apenas de altura no mobile. Reconhece antecipadamente a PWA instalada para não mostrar brevemente o botão Instalar. Preserva as animações de revelação e de vinil iniciadas pelo utilizador.
- Cache do service worker e URLs atualizadas para 0.6.3.

## Validação

- 30 testes Node passaram (8 testes novos de interface, 9 ligações nativas, 8 Audiofilia e 5 sincronização).
- Sintaxe dos scripts alterados, estrutura dos blocos CSS, ausência de IDs repetidos no HTML e integridade do ZIP verificadas.
- O teste de navegador `tests/test-interface-063.py` inclui 1920×1080, 1344×756, 390×844, 320×640, pesquisa/ordenação, navegação, coleção e Wrapped. O teste anterior de alinhamento foi atualizado para refletir a nova referência.
- **Limitação:** o executável Chromium não estava disponível neste ambiente e o navegador remoto não conseguiu aceder ao servidor de teste local. Os testes de navegador não foram executados; a equivalência visual, a animação no dispositivo real, a correção do glitch de arranque e o funcionamento offline da PWA ainda precisam de validação. Os testes Node não verificam pixels nem substituem essa validação.

Sem alterações aos dados, imagens, fontes de enriquecimento, motor de recomendação, lógica de sincronização ou ligações nativas de streaming.
