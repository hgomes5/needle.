# needle. v0.5.0 — The Listening Experience

Base: v0.4.7 (interface v0.4.5). Não instalar sobre a pasta candidata 02-ATUALIZAR da v0.4.8, que não foi aprovada.

## Instalar
1. Extrair o ZIP e copiar as pastas `site` e `tests` para a raiz do repositório, mantendo os restantes ficheiros. A pasta `tests` é opcional para a publicação.
2. Executar manualmente o workflow habitual `needle — atualizar e publicar` ou aguardar a publicação diária. Não executar a revisão intensiva do catálogo. O ficheiro needle.yml permanece inalterado.
3. Reabrir a PWA depois da publicação; o service worker passa para `needle-v0.5.0` e pré-carrega os novos recursos.

Não há novos secrets, APIs, alterações à Cloudflare, migrações, reset de catálogo, nem alterações ao sorteio ou enriquecimento. Os dados pessoais e IDs mantêm-se. `native-links.js` não é substituído.

## Audiofilia
- Quinto item de navegação, antes de Wrapped; 5 colunas em mobile, com toda a largura útil.
- Ligação «Como ouvir este disco» abaixo de «Partilhar»; também acessível na ficha dos discos anteriores. Abre a recomendação para o álbum selecionado e permite regressar à ficha. A secção não revela discos antes da revelação diária.
- 12 modelos definidos pelo utilizador, 2 IEMs e 2 headphones por assinatura. Corrigida apenas a grafia ZERO: RED.
- Filtros de assinatura e tipo; ficha individual com características, variantes de referência, pontos fortes, limitações, especificações confirmadas quando disponíveis, gama de preço indicativa e referências.
- Motor determinístico local, em `audiophile.js`. Usa os géneros existentes no catálogo, os metadados core e as tags ListenBrainz, e termos em contexto/comentário editorial com URL de origem. Não descarrega novas críticas. Os termos são apenas indícios editoriais, não análise acústica ou interpretação semântica integral. As regras e os vetores ordinais são ajustáveis no ficheiro; não correspondem a medições em dB. Com dados insuficientes, sugere escuta de referência. Recomenda um IEM e um headphone independentemente, podendo pertencer a assinaturas diferentes.
- Sem percentagens, níveis de confiança, anúncios ou links de afiliados. Não apresenta as reproduções/ouvintes ListenBrainz nem a nota correspondente na ficha do álbum. A integração ListenBrainz e respetivas atribuições continuam nas fontes.

## Referências e limitações
Squiglink (bases GadgetryTech e TheAudioStore) e RTINGS são as referências principais; GraphWorks e avaliações com medições complementam os modelos não cobertos. LETSHUOER D02: análise Headfonics e ficha oficial; não se confirmou uma curva Squiglink independente nesta execução. Os links individuais estão no catálogo JS. Os dados técnicos não são recolhidos diariamente.

Para não reproduzir fotografias ou curvas sem permissão confirmada, as fichas usam ilustrações vetoriais genéricas originais e remetem às fontes externas para as fotografias e medições. Os gráficos das três assinaturas são conceptuais. Preços são estimativas editoriais em euros, não cotações atuais; faltam valores técnicos onde a unidade ou especificação não foi confirmada. Não se comparam diretamente dB de rigs diferentes. Não há análise de gravações integrais nem prova da intenção do engenheiro de som.

## Testes locais
Executados sobre a base reconstruída dos ZIPs anteriormente entregues:

```
node --test tests/test-audiophile.cjs tests/test-native-links.cjs tests/test-sync.mjs tests/test-sync-qr.cjs tests/test-core-metadata.cjs
python tests/test-audiophile-browser.py
```

27 testes Node passaram. Teste de integração Chromium com fetch simulado passou em 1920×1080, 1366×768, 390×844, 320×640. Abrange filtros, modal e Escape, ausência de revelação prematura, recomendações para hoje e histórico, posição do link, retorno à ficha, remoção das estatísticas e ausência de overflow horizontal. Atualizado o teste antigo de estatísticas para verificar a sua remoção e preservação de referências. Sem testes no GitHub Pages real, dispositivos físicos ou chamadas a APIs; o teste Chromium não exercita o ciclo real do service worker. Não são incluídos os dados de catálogo antigos usados nos testes.
