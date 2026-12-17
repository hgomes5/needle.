# needle. v0.6.2 — Native Links & Sharing

Atualização incremental sobre a v0.6.1. Copiar os ficheiros para os caminhos correspondentes no repositório e executar o workflow habitual de atualização e publicação. Não substituir nem apagar o catálogo, as imagens, a configuração de sincronização ou os workflows.

## Alterações
- Spotify e TIDAL: tentar abrir o álbum diretamente na app se existir ID; caso contrário, tentar a pesquisa nativa, com fallback HTTPS. Reconhece também URIs de álbum e formatos web válidos; preserva o comportamento de cliques modificados. O suporte de pesquisa depende das apps e o browser não consegue confirmar com fiabilidade a instalação ou a resolução do destino. Não foram testadas apps reais. A pesquisa TIDAL por URI é tentativa experimental; Android Chromium usa intents com fallback; restantes browsers usam o mecanismo temporal existente.
- Partilha disponível em Hoje, Histórico e Favoritos para os álbuns já acessíveis. Apenas o álbum do dia revelado recebe a legenda «álbum do dia» no PNG e a referência ao dia no texto partilhado. Mantém o layout e a resolução 1080 × 1920. Se a capa original falhar, pode usar a miniatura local validada.
- Pré-visualização da partilha centrada, com a mesma largura e altura da imagem.
- Ícone de informação do glossário junto ao subtítulo «Assinaturas sonoras».
- Versão da cache e URLs de recursos atualizadas para 0.6.2.

## Testes locais
- `node --test tests/test-native-links-062.cjs`: 9 testes passaram (URIs, intents, fallback, validação de hosts e sinais de foco/visibilidade simulados).
- `python tests/test-share-062.py`: 1920×1080, 390×844, 320×640; partilha do dia/anterior via Histórico/Favoritos, legenda PNG e texto, dimensões, glossário.
- `python tests/test-ui-061.py`: as mesmas três resoluções; regressão de modais, coleção, imagens, footer e alinhamento.
- Testes Python requerem checkout completo (incluindo recursos existentes), Playwright e Chromium em `/usr/bin/chromium`. Rede simulada; sem validação do GitHub Pages publicado, PWA offline ou apps Spotify/TIDAL reais.
