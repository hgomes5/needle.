# needle. v0.3.7 — Vinyl discovery hotfix

Atualização incremental para a v0.3.7. Extrair na raiz do repositório, substituindo `scripts/vinyl_art.py` e `scripts/test_vinyl_art.py`. Não substituir `scripts/vinyl_art_approved.json`, o catálogo, a agenda ou o workflow. Mantêm-se os secrets e a variável já configurados; ativar apenas fontes com autorização de reutilização confirmada.

## Alterações

- Fanart.tv: contagem `raw_cdart` antes do filtro, `no_cdart`, `unclassified_disc`, `unknown_disc_type`, `cd_or_other_disc`, `other_disc` e `invalid_url`. Reconhece identificações explícitas de vinil e LP em campos de formato; não assume que um CDArt circular seja vinil quando falta o tipo. Aprovação individual existente pode confirmar um disco não classificado, mas CDs identificados são excluídos.
- Discogs / CAA: além de PNG/WebP recortado, aceita JPEG/PNG/WebP opaco quando o disco escuro ocupa quase toda a imagem quadrada, está centrado e tem fundo claro e uniforme. O CSS existente aplica recorte circular visual. A heurística é conservadora, não prova autenticidade; imagens ambíguas, coloridas claras ou com fundos complexos podem continuar a exigir revisão individual. Nenhum ficheiro fotográfico é gravado.
- Até dez candidatos únicos por álbum e fornecedor, com prioridade às aprovações individuais e PNG/WebP. Metadados e downloads têm limites separados (60 pedidos por grupo). Mantém a ordem Fanart → Discogs → CAA.
- Erros 500/502/503/504: uma nova tentativa após pelo menos 5 segundos, respeitando Retry-After numérico até 30 segundos. Se o servidor pedir mais tempo ou persistir a falha, adia o fornecedor. Não insiste perante 401/403/429. Um erro do CDN não bloqueia a consulta dos metadados. O relatório separa falhas reais e pedidos adiados.
- `Vinyl art album:` identifica o álbum pesquisado; `Vinyl art health:` inclui `details` por fonte (contadores de imagens analisadas, aceites, rejeitadas, falhas e adiamentos). Não imprime chaves nem respostas completas. As verificações antigas são reiniciadas uma vez para experimentar os novos filtros. A seleção de álbuns não prioritários roda entre execuções.
- Mantém a expiração das referências Discogs, a ausência de armazenamento de imagens e a verificação de permissões. A apresentação de áudio e o frontend permanecem inalterados.

## Teste

Executar o workflow habitual e enviar as linhas `Vinyl art album:` e `Vinyl art health:`. Não é necessário alterar a configuração ou o orçamento. Testes locais: `python -m unittest discover -s scripts -p test_vinyl_art.py` (20 passaram com imagens sintéticas e APIs simuladas). A cobertura real das fontes, a disponibilidade das imagens e a precisão geométrica nas fotografias reais ainda não foram validadas.
