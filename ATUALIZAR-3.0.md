# CineCLT 3.0 — atualização incremental

Base aceita: 2.95 ou 2.96 publicada. Não substitua catalogo.js por um arquivo antigo. O pacote contém interface e preparadores, não os vídeos. Execute `python preparar_296.py` caso ainda esteja na versão 2.95, depois `python preparar_300.py`. O primeiro preserva IDs e prepara variantes do Blender; o segundo adiciona sete títulos e testa as fontes progressivas de três deles. Os links sem teste ou sem suporte de reprodução direta permanecem como links externos oficiais. As duas produções do YouTube dependem de incorporação permitida. Não há garantia de áudio dublado nem de disponibilidade regional.

Imagens reais: o preparador usa miniaturas da fonte Blender/Wikimedia/YouTube; cartões tipográficos identificados são usados quando não há imagem autorizada disponível. Créditos e licenças no detalhe de cada filme. Não remova créditos dos vídeos. Star Wreck é não comercial e sem derivações. SCP: Containment Breach é uma prova de conceito, não um longa completo.

## Testar
`node --check catalogo.js`, `git diff --check`, `python -m http.server 8080 --bind 127.0.0.1`. Teste ação, terror, qualidade e o botão voltar. A validação de cabeçalho não comprova decodificação nem reprodução completa na TV. Pare o servidor com Ctrl+C antes de publicar.

## Atualização futura
`python preparar_300.py` pode ser repetido sem duplicar os IDs. O catálogo permanece curado: novos títulos exigem avaliação de licença antes de serem adicionados. A descoberta automática de filmes novos e a publicação agendada não estão ativadas. O GitHub Pages distribui os arquivos após o push, sujeito ao sistema remoto do APK.
