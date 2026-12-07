# needle. v0.2.9 — Interactive Cover Motion

Atualização incremental sobre a v0.2.8. Copiar `site/app.js`, `site/style.css`, `site/index.html`, `site/sw.js` e o novo `site/cover-motion.js` para os mesmos caminhos no repositório. Não substituir os dados nem o workflow. O cache da PWA muda para v0.2.9 e inclui o novo script. Confirmar a publicação e reabrir a PWA.

## Alterações
- Remoção das animações de luz, mistura de cores e filtros da v0.2.8. Mantém a imagem original, sem tintas, iluminação artificial ou alterações de saturação. O fundo adaptativo da página permanece.
- Movimento contínuo geométrico, com perspectiva e resposta amortecida à posição do rato ou à inclinação do dispositivo. Em repouso, existe uma pequena deriva. Os botões ficam imóveis. A imagem sofre um pequeno zoom para evitar margens vazias.
- Movimento localizado por regiões: `Stick Around For Tea` (Worldpeace DMT) tem máscaras sobre o vapor; `Terra Incognita` (Akusmi) tem máscaras sobre as zonas abstratas. Deslocação de bandas da própria imagem, com máscara suave, sem gerar conteúdo novo. As zonas específicas estão declaradas em `scene()`.
- Para outros discos, tenta identificar texturas periféricas de baixa densidade de contornos quando a imagem permite leitura CORS. Não é segmentação semântica, e não adivinha objetos. Quando a análise falha ou não existem regiões adequadas, usa apenas o movimento de perspectiva da capa inteira. Nenhuma dependência externa nova, sem envio de imagens ou dados de sensores.
- Mobile: DeviceOrientationEvent, calibrado na primeira leitura, eixos ajustados à rotação do ecrã. Alguns browsers (como Safari iOS) exigem um toque explícito no botão de inclinação no canto superior direito. Se não houver sensor/permissão, permanece a animação automática e a resposta ao toque quando possível. Não impede o scroll normal.
- Animações pausam em segundo plano, fora do ecrã e durante modais; `prefers-reduced-motion` desativa efeitos. O ficheiro de partilha continua a usar a capa original estática. As assinaturas da v0.2.8 e os restantes componentes não mudam.

## Verificações
- `node --test scripts/test_cover_motion.cjs scripts/test_genres.cjs scripts/test_wrapped.cjs`: 16 testes aprovados (6 novos).
- `node --check` nos scripts atualizados.
- Chromium isolado com uma cópia local da captura enviada: alteração real de píxeis na camada de movimento ao longo do tempo, ausência de filtros/luz, resposta e retorno do rato, pausa com modal, redução de movimento e limpeza de recursos. Teste adicional em modo mobile com permissão e eventos de orientação simulados.
- O ambiente bloqueou a navegação para o servidor local; o teste isolado não valida a página publicada, PWA, fontes remotas, performance ou o giroscópio físico. Validar em dispositivos reais. Não foi incluída nenhuma fotografia/capa no pacote.
