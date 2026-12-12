# CineMax 3.1 — Universo dos Heróis
Atualização incremental sobre 3.0 ou 3.0.1, idempotente em 3.1. Executar `python preparar_310.py` na raiz do clone. Mantém entradas anteriores, IDs, URLs, resoluções, perfis e código do player. Adiciona 18 fichas de descoberta (sem links de vídeo comercial), com guias brasileiros do JustWatch. A seção gratuita e o player interno continuam separados. Max Steel tem opção gratuita relatada, mas é preciso confirmar na fonte. O botão Onde assistir abre o guia na mesma janela; a TV pode bloquear navegação externa. Voltar pelo controle remoto ou reabrir o app.

## Capas
Sem token, os 18 cartões são editoriais, não pôsteres. Opcionalmente, obter um token de leitura próprio em https://www.themoviedb.org/settings/api após aceitar os termos aplicáveis. No Termux, `read -rs TMDB_TOKEN; export TMDB_TOKEN; python preparar_310.py; unset TMDB_TOKEN` (digite o token após o read). O token não vai para o catálogo ou Git. A busca exige título original e ano coincidentes; falhas mantêm o cartão. Atribuições: TMDB (não endossa nem certifica este produto), JustWatch (guias). Respeitar os termos de API, incluindo autorização comercial se aplicável. A obtenção de imagens não foi testada ao vivo. Sem automação de atualizações nesta versão.

## Testes
A sintaxe JavaScript e Python foi verificada em cópias locais; inclusão repetida não duplica IDs. Não foi feita publicação, reprodução na TV ou confirmação de acesso externo pelo WebView. Nenhum stream comercial foi integrado. Testar antes de publicar.
