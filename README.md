# needle. v0.6.0 — My Listening Collection

## Instalação
Atualização incremental sobre a v0.5.3. Extrair o ZIP para a raiz do repositório, substituir os ficheiros e executar o workflow habitual de atualização/publicação. Não alterar os workflows, os secrets ou a Cloudflare. Manter a pasta `site/audio-gear` existente (originais e miniaturas). Não executar revisão do catálogo.

## Audiofilia
- Botão «A minha coleção» alinhado à direita acima de `.audio-panel`. A coleção fica exclusivamente na modal, com dropdown pesquisável por marca/modelo, adição imediata, remoção, prevenção de duplicados e fichas individuais.
- 124 equipamentos com fios: 57 IEMs e 67 headphones. Dois vetores genéricos nas recomendações e coleção. As 12 fotografias anteriores permanecem exclusivamente nas propostas editoriais.
- Organização por tipo e assinatura; modelos sem perfil ficam em «Por caracterizar». 47 modelos têm perfil tonal editorial inicial com referências (12 existentes e 35 novos); 77 aguardam caracterização. Os vetores são descritores editoriais e não valores de medições. Os perfis novos não foram medidos pelo needle. Alguns têm apenas uma análise técnica disponível nesta revisão. Nenhuma característica é inferida para os restantes.
- Recomendações restritas aos modelos possuídos e caracterizados, até um IEM e um headphone. Coleção vazia: convite para adicionar ou explorar propostas. Coleção só com modelos por caracterizar: mensagem explícita, sem recomendações inventadas.
- Guia de assinaturas e glossário, acessíveis a principiantes. Sem novas APIs ou dependências externas.

## Dados pessoais
A coleção fica em `needle.personal.v1` no campo opcional `collection` (mapa ID → booleano). Incluída nos backups e na sincronização encriptada existente; remoções são preservadas como `false`. A fusão é por equipamento e mantém os dados antigos. O import segue a política existente de fusão (os campos explícitos do ficheiro importado prevalecem). As aplicações anteriores não conhecem este campo e podem omiti-lo ao publicar um snapshot: atualizar/reabrir todos os dispositivos sincronizados antes de usar a coleção. Não é necessário gerar novo código. Um cliente atualizado consegue recuperar os dados de coleção já conhecidos da sua base local quando recebe um snapshot antigo sem esse campo; não garante recuperar alterações nunca recebidas. Exportar dados antes da atualização é prudente.

## Validação local
- 36 testes Node aprovados, incluindo sincronização encriptada com dois clientes e um Worker/SQLite de teste, alterações offline e conflitos independentes.
- Chromium: 5 combinações de viewport/densidade, incluindo 320 px; modal, pesquisa, duplicados, remoção, backup/importação, navegação, proteção da revelação, fotografias das propostas, título e metadata.
- 24 miniaturas WebP verificadas sem alterações, correspondentes ao Lanczos; manifesto da cache atualizado.
- As chamadas de rede nos testes de interface são simuladas. A publicação, sincronização Cloudflare real e utilização offline da PWA instalada ainda não foram validadas no dispositivo do utilizador.
