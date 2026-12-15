# needle. v0.4.0 — Seamless Sync & Visual Polish

Atualização incremental sobre a v0.3.11. Substituir apenas os ficheiros incluídos, mantendo catálogo, agenda, índices e restantes ficheiros existentes. Não inclui `.github/workflows/needle.yml`: os triggers atuais mantêm-se.

- Sincronização opcional por código privado, sem conta, com gestão de dispositivos e dados cifrados no cliente (AES-GCM). Consulte `cloudflare/README.md` para o deploy. O serviço fica desativado enquanto `site/sync-config.js` não tiver um URL.
- Sincroniza favoritos, ouvidos, meias estrelas, revelações pessoais, preferências lista/grelha e seleção diária de géneros. Histórico e Wrapped são reconstruídos a partir dos dados sincronizados e catálogo público. Mantém armazenamento local, inclusive offline.
- Imagem de partilha: sombra difusa atrás da capa arredondada, aplicada antes do recorte Canvas.
- Capa principal: sombra centrada mais leve; ligeiro aumento da margem de segurança da transformação geométrica para reduzir a exposição do fundo lateral durante a animação. Não altera a capa original nem o motor de vinis.

Validação: 9 testes Node passaram (Worker + SQLite local, criptografia, conflitos, autorização, dois clientes com alterações offline), além dos testes anteriores de meias estrelas, movimento de capa, géneros, Wrapped, ligações, fontes e pré-escutas. Sintaxe JS validada. Chromium bloqueou a navegação no ambiente de testes; a aplicação completa, as sombras com capas reais e a PWA publicada ainda precisam de teste. Cloudflare não foi provisionada nem testada online. Recomenda-se exportar os dados locais antes do primeiro teste e validar com dois navegadores.
