# needle. v0.3.8 — Vinyl Image Intelligence

Atualização incremental para a v0.3.7 com Vinyl Hotfix. Copiar as pastas `site`, `scripts` e `.github` para a raiz do repositório, substituindo apenas os ficheiros presentes no ZIP. Não remover os restantes. Executar um novo workflow em Actions (não Re-run de um commit anterior).

## Alterações
- Ordem de pesquisa preservada: Fanart.tv → Discogs → Cover Art Archive → vinil recriado. Chaves e variável de permissões existentes mantêm-se. Só ativar fontes com autorização de utilização e de apresentação recortada, se aplicável.
- Novo `scripts/vinyl_geometry.py` com Pillow + OpenCV: deteta contornos circulares completos e círculos descentrados; verifica a borda, sulcos e etiqueta. Para Fanart.tv sem tipo e CAA ambíguo, exige adicionalmente evidência de um furo central pequeno. CDs identificados são sempre excluídos. Não se considera que uma imagem circular por si só é um vinil. O CAA pode classificar uma etiqueta isolada como Medium; comentários que indicam apenas etiquetas/embalagens são excluídos.
- Fotografias retangulares, discos coloridos e fundos não uniformes podem ser aceites se passarem na validação. São guardadas apenas coordenadas normalizadas da área do disco no índice: o navegador apresenta a fotografia original numa máscara circular, sem guardar uma cópia modificada. Não é uma segmentação IA; discos inclinados, cortados, com pouca definição ou transparentes sem borda visível podem ser rejeitados. Não garante classificação perfeita.
- Novo limite de até 15 álbuns por execução, com prioridade até quatro próximos sorteios; os restantes são ordenados pela última tentativa. Até 10 imagens por fonte/álbum; limites de pedidos por fornecedor e janela interna de 6 minutos para não bloquear o workflow. O número efetivo pode ser inferior a 15.
- Novo relatório `Vinyl art selected:` com nome do álbum, fornecedor, referência da edição, identificador/URL da imagem e modo de validação, incluindo coordenadas quando recortado. `accepted_visual_medium` indica aceitação heurística; `accepted_crop` indica recorte de suporte conhecido. `visual_medium_review` indica candidatos sujeitos à verificação mais estrita.
- O Discogs continua com validade de 6 horas. A publicação programada atual é de 12 em 12 horas: pode haver períodos sem imagem Discogs, durante os quais é usado o vinil recriado. Não se guardam URLs de imagens Discogs no cache entre execuções. As restantes imagens continuam sujeitas à autorização de utilização. As chaves nunca vão para a interface.
- A pré-escuta, a agenda, o catálogo, a avaliação, a navegação e os dados pessoais não foram alterados.

## Validação local
```
python -m pip install Pillow opencv-python-headless
cd scripts
python -m unittest test_vinyl_art test_vinyl_geometry
```
30 testes passaram em dados sintéticos e respostas simuladas. Testes Chromium de revelação PNG, fallback e fotografia recortada passaram em desktop/mobile com dados simulados. A cobertura e precisão em fotografias reais dos fornecedores só poderão ser avaliadas com uma nova execução GitHub e inspeção das imagens selecionadas. O teste Chromium opcional requer Playwright, Chromium e os outros módulos da app no site (`python scripts/test_vinyl_browser.py site`).

Enviar linhas `Vinyl art selected:` e `Vinyl art health:` após a nova execução. A etapa passa a instalar também `opencv-python-headless`, sem necessidade de configurar qualquer novo serviço.
