# CineMax TV / CineCLT — atualização web 2.94

Base: ZIP cineMax-master enviado (2.93). Este pacote é uma atualização dos arquivos web; não é APK e não contém a chave de assinatura. Nenhuma alteração foi publicada no GitHub.

## Publicar na TV

1. Faça backup ou crie uma branch de teste no repositório `vanderson1991/cineMax`. Confira se a versão publicada ainda é 2.93; se for outra, compare antes de substituir.
2. Abra `index.html` e `catalogo.js` do pacote e revise os conteúdos. Mantenha as pastas originais `capas/`, `avatars/` e `APK/`. Copie `index.html`, `catalogo.js` e as três novas capas SVG para a raiz/pasta `capas/` do repositório. Não apague os pôsteres ou avatares antigos.
3. Teste a página no navegador (servidor local ou branch de teste). Verifique o fluxo na TV com o controle: entrar no perfil, Filmes, Assistir, Pausar, +10 s, Voltar, Séries, selecionar episódio. Confira o áudio e o retorno à tela de detalhes.
4. Só depois de confirmar a publicação dos demais arquivos, publique `version.json` 2.94. O APK instalado que usa a configuração de atualização remota deverá detectar a versão superior e carregar a página. Se não acontecer, confira a URL configurada no WebView. A migração de um APK local para o site remoto pode separar os perfis por origem de armazenamento; não desinstale o APK por conta disso.
5. Se a versão publicada não for 2.93, adapte o número ao valor atual e altere `APP_VERSION`, o selo visual e `version.json` em conjunto. Para rollback, publique os arquivos anteriores com número de versão superior ao publicado.

## Adicionar títulos e fontes

`catalogo.js` contém dois blocos: `CINE_FONTES` para associar URLs aos IDs antigos (0 a 23, definidos no index.html), e `CINE_CATALOGO` para cadastrar novos títulos com IDs inteiros únicos a partir de 24. Use HTTPS, URLs de mídia que não expiram ou um vídeo oficial com incorporação permitida. Informe os créditos, licença e mantenha os pôsteres autorizados na pasta capas. A categoria `Filmes` identifica filmes e `series` identifica séries. Cada episódio tem season, number, t e url. Copie o formato dos registros existentes. Não reutilize IDs ou a posição do episódio já cadastrado, pois favoritos e progresso usam esses identificadores.

O player direto suporta MP4, WebM, OGV e M4V conforme codecs do aparelho. HLS (.m3u8) depende de suporte nativo do WebView; não foi acrescentado hls.js. YouTube é reproduzido pelo iframe oficial e oferece botão para abrir a fonte; pode exigir app externo dependendo das restrições do vídeo/TV. URLs sem extensão reconhecida serão apresentadas como fonte externa. O progresso é salvo para vídeo HTML5 direto, não para iframe YouTube.

## Fontes iniciais

- Big Buck Bunny: © 2008 Blender Foundation / www.bigbuckbunny.org. CC BY 3.0. https://peach.blender.org/about/ . Vídeo HTTPS público no bucket de amostras de vídeo do Google. Sem alterações ao vídeo.
- Sintel: © Blender Foundation / www.sintel.org. CC BY 3.0. https://studio.blender.org/films/ . Vídeo HTTPS público no mesmo bucket. Sem alterações ao vídeo.
- Caminandes: https://caminandes.com/ e https://studio.blender.org/projects/caminandes-2/ . Três episódios vinculados às publicações do YouTube da Blender; créditos de Llama Drama: Pablo Vazquez, Beorn Leonard e Francesco Siddi, música e som Jan Morgenstern. Não foram baixados ou alterados os vídeos.
- Licença CC BY 3.0: https://creativecommons.org/licenses/by/3.0/ . As três capas SVG são cartões tipográficos novos, não pôsteres oficiais.
- Os dois links antigos do ZIP (IDs 1 e 23) foram preservados e marcados como vídeos vinculados não verificados como filmes completos. Confirme o conteúdo e autorização antes da publicação. Os demais títulos antigos permanecem no código sem fonte e não aparecem como disponíveis até serem vinculados.

## Verificações

- `node --check` no JavaScript principal e em catalogo.js: aprovado.
- 14 testes isolados em Node: cadastro de títulos, disponibilidade, filtros Filmes/Séries/Minha lista, continuar assistindo, seleção de filmes e episódios, validação de host YouTube, ausência de fonte e comparação de versões: aprovados.
- O Chromium deste ambiente bloqueou a abertura de URL local e de arquivo, e a rede não resolveu o servidor de mídia. Assim, não houve teste real de reprodução, de controle remoto nem de renderização na TV. A compatibilidade dos links e codecs deve ser conferida no aparelho antes da publicação da atualização.
