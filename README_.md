# needle. — v0.2.7 | Genre Discovery

Atualização incremental sobre a v0.2.6. Substituir os cinco ficheiros de `site/` no repositório, mantendo os restantes ficheiros e dados. Opcionalmente adicionar `scripts/test_genres.cjs` para testes locais (`node --test scripts/test_genres.cjs`). Executar o workflow de publicação habitual.

## Alterações
- Famílias de géneros expansíveis com contagem de álbuns elegíveis e subgéneros por ordem alfabética.
- Seleção de uma ou várias famílias/subgéneros; a correspondência é OR. A seleção de uma família inclui todos os seus subgéneros disponíveis. Limpar seleção repõe o modo universal.
- A classificação usa os géneros existentes no catálogo, com uma tabela explícita de aliases e famílias, normalização de acentos, capitalização e hífens. Géneros híbridos podem pertencer a várias famílias; cada álbum é contado uma vez por família. Géneros ainda não classificados ficam em Outros, sem inventar uma classificação. Apenas são apresentadas opções com candidatos elegíveis.
- O sorteio personalizado continua a privilegiar o tipo de álbum da agenda (recente/clássico) quando há candidatos compatíveis. O modo sem filtros, o bloqueio local diário, os dados pessoais e a agenda pública não foram alterados.
- A lista tem altura limitada com scroll próprio, sem compactar a ficha do álbum. A cache PWA passa para v0.2.7.

## Validação
13 testes Node passaram: quatro novos testes de géneros e nove regressões de sorteio, partilha e Wrapped. Verificações sintáticas JS passaram. A abertura da página em Chromium local foi bloqueada pelo ambiente (ERR_BLOCKED_BY_ADMINISTRATOR), pelo que a apresentação visual, o funcionamento dos controlos no navegador e a atualização PWA continuam por confirmar em publicação real. A taxonomia é curada localmente, não é uma classificação oficial universal; pode ser ampliada conforme o catálogo evolui.

Se já revelaste o álbum de hoje, o seletor só ficará visível na próxima edição diária. Não limpes o armazenamento pessoal para testar.
