# needle. v0.2.1 — Spotify

Atualização incremental sobre a v0.2.0. Copiar o conteúdo do ZIP para a raiz do repositório, substituindo os ficheiros correspondentes. A pasta `.github` também deve ser atualizada. O workflow publica a página após o push.

- Spotify junto do TIDAL, na ficha de hoje e nas fichas do histórico/favoritos. Ligações diretas quando existe uma relação de álbum no MusicBrainz; pesquisa pelo artista e título caso contrário. Não usa API Spotify nem autenticação.
- Retiradas as integrações opcionais de API TIDAL e OpenAI. A ligação de reprodução TIDAL continua disponível; os dados técnicos documentados e os guias de escuta factuais sem IA mantêm-se. Caso existam notas geradas por IA anteriormente, são substituídas por notas factuais na atualização automática.
- As ligações Spotify são recolhidas nas relações públicas de edições MusicBrainz, durante o enriquecimento normal do catálogo. A disponibilidade regional depende do serviço.
- Preservados o armazenamento local, a agenda, o catálogo, as imagens, a instalação PWA e os restantes recursos da v0.2.0. O ZIP não inclui `site/data`.
- Nenhuma chave API necessária. Se tiveres criado secrets exclusivamente para as integrações removidas, podes apagá-los no GitHub (opcional).
