# CineMax 3.2 FREE

Atualização incremental da 3.1.1. `python preparar_320.py` acrescenta Os Mercenários 2 e 6 Balas, ambos filmes de 2012 disponibilizados gratuitamente pelo canal oficial Adrenalina Pura TV BR. As miniaturas vêm do YouTube; não são pôsteres TMDB. O player, perfis, favoritos, créditos TMDB e filtro FREE permanecem. O vídeo é exibido pelo player oficial incorporado, sujeito a anúncios, região e regras da plataforma.

Busca opcional: habilite YouTube Data API v3 no Google Cloud e crie uma chave restrita a essa API. No Termux execute `read -rs YOUTUBE_API_KEY; export YOUTUBE_API_KEY; python preparar_320.py --buscar; unset YOUTUBE_API_KEY`. Não publique a chave. O script examina até 100 uploads do canal oficial Adrenalina Pura TV BR e filtra vídeos públicos, incorporáveis, de 60 minutos ou mais, não bloqueados no Brasil e identificados como completos. Gera candidatos_320.json local para revisão humana, sem adicionar automaticamente ao catálogo. Outros canais, TMDB para novos pôsteres e agendamento diário não estão implementados. Ano de upload não é ano de lançamento. Não há garantia de reprodução na TV; teste antes de publicar.

Fontes: https://www.youtube.com/watch?v=jBUaAHxS9NQ e https://www.youtube.com/watch?v=2mvqfmLagfc. Documentação: https://developers.google.com/youtube/v3/docs/videos/list
