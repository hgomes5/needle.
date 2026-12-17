# needle. v0.6.1 — Interface e coleção

Atualização incremental para a v0.6.0. Extrair na raiz do repositório, substituir os ficheiros e executar o workflow habitual de atualização e publicação. Não requer alterações ao catálogo, secrets, Cloudflare ou workflows.

- Removido o texto introdutório da modal A minha coleção.
- Todas as oito modais HTML usam a mesma regra de fecho por clique: o gesto tem de começar e acabar fora do retângulo real da modal. Os botões X e a tecla Escape continuam funcionais.
- As 12 fotografias existentes, incluindo as miniaturas WebP da v0.5.3, são reutilizadas na coleção, recomendações e fichas. Para os restantes modelos mantêm-se os dois vetores genéricos.
- Nova hierarquia: O meu próximo equipamento, Assinaturas sonoras e Propostas de equipamentos.
- Carregamento de imagens com n. animado suavemente; após falha definitiva ou ausência de imagem, n. estático. Respeita a preferência por movimento reduzido. Abrange capas, fotografias de artistas e equipamentos, pré-visualização de partilha e a etiqueta da revelação. Sem alterações aos conteúdos gráficos existentes.
- Fontes centrado dentro do footer.
- Como disfrutar deste disco centrado verticalmente entre Partilhar e personal, mantendo o ícone e a tipografia.
- Cache PWA v0.6.1. Os originais e miniaturas já existentes não são reenviados.

Validação local: 13 testes unitários de Audiofilia e sincronização da coleção; testes Chromium em 1920×1080, 390×844, 320×640, incluindo cliques dentro/fora de todas as modais nativas, gesto iniciado dentro e terminado fora, fotografia ou vetor conforme modelo, ficha sobre coleção, centragem do footer e ligação, e estados de carregamento/erro/sucesso. As chamadas de rede são simuladas e a sincronização remota, o workflow publicado e a PWA instalada não foram testados. O teste de miniaturas compara os ficheiros originais e derivados. Nenhuma alteração ao motor de recomendações ou à camada de sincronização.
