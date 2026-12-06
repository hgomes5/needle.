# needle. 0.2.8 — Live Covers & Artist Signatures

Atualização incremental: extrair no repositório, substituir apenas os ficheiros fornecidos (incluindo `.github/workflows/needle.yml`) e executar o workflow habitual. Não substituir nem apagar `site/data`.

- Cinco fontes manuscritas Google Fonts (Caveat, Dancing Script, Sacramento, Permanent Marker, Rock Salt), escolhidas deterministicamente pelo artista e género. O nome original mantém-se como texto acessível, sem uma segunda linha visível. O ícone de informação continua centrado verticalmente.
- Cinco ambientes de animação CSS na capa principal: atmosférico, cinematográfico, quente, pulsante e etéreo. Sem vídeos ou processamento de imagens por IA. Pausa quando a página fica oculta e desativação com `prefers-reduced-motion`.
- Fotografias: a legenda só aparece após a imagem carregar; as alternativas são tentadas em sequência. O workflow gera até 35 conjuntos de tentativas de retratos Wikimedia com licença de reutilização, redimensionados para WebP. As imagens com direitos reservados continuam externas. O ficheiro de índice é criado durante o build, depois do commit do catálogo, e não é necessário carregá-lo manualmente. Os retratos locais são servidos pelo próprio GitHub Pages.
- Mantém o hotfix Pages da versão anterior, a agenda, os dados pessoais e as regras de sorteio. As fontes são carregadas por Google Fonts, com fallback local do sistema caso não estejam disponíveis.

Validação: 20 testes Python, suites JavaScript anteriores, teste determinístico dos cinco estilos, sintaxe JavaScript e YAML. A apresentação visual, a rede externa, o carregamento de fontes e a publicação real no GitHub não foram verificados nesta execução. A fotografia do Akusmi tem direitos reservados na referência atual; a correção não garante que o servidor externo permita o carregamento.
