# needle. — v0.2.12 | Cinematic Album Reveal

Atualização incremental sobre a v0.2.11. Substituir no repositório os quatro ficheiros de `site/` presentes neste ZIP: `app.js`, `style.css`, `index.html`, `sw.js`. Executar o workflow habitual. Não substituir nem remover os restantes ficheiros (incluindo `cover-motion.js`, `wrapped-share.js`, catálogo, agenda, fotos e ícones).

## Sequência

- A escolha diária é guardada antes da animação. A revelação não realiza um segundo sorteio.
- 0–4 s: o vinil original desloca-se e cresce até à zona central, rodando; cabeçalho, conteúdo e rodapé desaparecem suavemente. A etiqueta ganha um recorte circular ampliado da capa do álbum. O título e o artista surgem em sequência, usando o lettering da ficha e a mesma assinatura escolhida pela função visualStyle.
- Após 4 s: a composição permanece no centro sem avançar automaticamente. Tocar/clicar no disco, texto ou fundo (ou usar o botão/tecla Enter) inicia a segunda fase.
- Cerca de 1,85 s: o disco desloca-se para as coordenadas reais da capa final; a etiqueta aumenta e perde a máscara circular, revelando a capa completa. A ficha reaparece em fade; a capa original só é apresentada quando a transição termina. O motor de movimento da capa é reativado nessa altura.
- A tecla Escape permite terminar a sequência. A preferência de sistema de movimento reduzido abre a ficha imediatamente. Se a capa estiver indisponível, há uma etiqueta provisória e depois uma indicação de capa indisponível.
- Uma mudança de orientação durante o reveal recalcula a posição central; durante o encaixe, conclui a transição para evitar uma deslocação incorreta. Sem alterações à lógica de géneros, streaming, fotografias, dados pessoais, partilha, Wrapped ou workflow.

## Validação

Sintaxe JavaScript e service worker verificada. Testes em Chromium com HTML, CSS e JavaScript reais, carregados diretamente, catálogo, armazenamento e capa de teste simulados: desktop 1440 × 900, mobile 390 × 844, temporização inicial de 4 s, manutenção da cena até clique, fade da ficha, alinhamento central, mudança de estado dos controlos, persistência da escolha e favorito em armazenamento simulado, ausência de segunda revelação após renderização e movimento reduzido. Navegação direta bloqueada pelo ambiente; ficam por validar as fontes externas, o carregamento real de capas, a PWA publicada e a fluidez em dispositivos reais.
