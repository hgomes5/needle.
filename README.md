# needle. v0.3.10 — Reveal Motion & Preview Diagnostics

Atualização incremental sobre a v0.3.9. Copiar apenas os ficheiros deste pacote para as pastas correspondentes do repositório, mantendo os outros ficheiros. Publicar manualmente com Actions → Run workflow (não altera needle.yml nem os seus triggers). Não substitui catálogo, agenda, índices ou dados pessoais.

## Revelação
- O deslocamento/escala do disco e a rotação de uma única camada interior são independentes.
- A trajetória de entrada não é reiniciada por alterações de fontes, preparação da ficha ou pequenos eventos de resize. As alterações reais de viewport são reconciliadas depois da rotação.
- A montagem pesada da ficha acontece depois de terminar a rotação, não a meio dela; a duração nominal de entrada continua a ser quatro segundos.
- O recorte e as coordenadas do vinil são mantidos; foi removida apenas a duplicação da máscara CSS. A máscara circular do recorte permanece.
- A abertura da ficha, o fade out e os 30 s de pré-escuta são preservados.

## Pré-escuta
- O relatório `sample: null` da v0.3.9 significava ausência de `sample_tracks[0]` no catálogo, não ausência de URL. `matched` exige uma URL válida.
- O relatório agora distingue `catalog_first_track`, `preview_url_present` e `audio_host` (sem expor URLs completas).
- O índice começa a carregar logo no arranque da aplicação; a preparação da escolha demora menos antes do clique. O iTunes mantém a prioridade.
- Consola do navegador (F12 → Console, filtro `needle preview`): `index_hit`, `prepared_hit`, `lookup_pending`, `url_ready`, `playing`, `play_rejected`, `media_error`, `load_timeout`, `no_preview`. A mensagem `playing` indica que a promessa de play foi resolvida; não prova por si só que o som é audível.
- Se o browser bloquear o áudio, continua disponível o botão manual de reprodução na revelação. Não há novas fontes, nem armazenamento de áudio.

## Testes
15 testes Python e 11 testes JavaScript passaram, incluindo a ausência da primeira faixa no catálogo. Sintaxe JS e Python verificada. O teste de navegador foi impedido por ERR_BLOCKED_BY_ADMINISTRATOR no ambiente de execução, pelo que a fluidez visual e a reprodução real continuam por validar no dispositivo publicado.
