# CineMax TV 4.0 — biblioteca própria

Esta versão está isolada na branch cinemax-4.0. A versão pública 3.2.1 permanece na master.

## Desenvolvimento e teste local

Requer Python 3.11+, espaço em disco e dependências em requirements.txt.
Execute na raiz desta branch:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
read -rs CINE_ADMIN_PASSWORD
export CINE_ADMIN_PASSWORD
export CINE_INSECURE_LOCAL=1
python servidor.py
```

A senha deve ter pelo menos 12 caracteres. Acesse http://127.0.0.1:8080/admin.html
para enviar um MP4 e capa. A TV web é http://127.0.0.1:8080/.
O modo inseguro é exclusivamente para teste local; não exponha essa configuração na rede.

## Implantação futura

Hospede a aplicação Python (não apenas GitHub Pages) atrás de HTTPS com disco persistente.
Defina CINE_ADMIN_PASSWORD como segredo, CINE_DATA apontando para volume persistente e
CINE_HOST=0.0.0.0 se exigido pelo provedor; deixe CINE_INSECURE_LOCAL desativado.
Configure o proxy para permitir uploads grandes e respostas Range. O limite inicial do
MP4 é 4096 MiB, ajustável via CINE_MAX_VIDEO_MB. Faça backup consistente do diretório de
dados (SQLite e mídia), com uploads pausados. Não publique as mídias ou senhas no GitHub.
O catálogo é público por projeto; o painel e as alterações são autenticados no servidor.
Para acesso exclusivamente privado, implemente autenticação também para espectadores
antes de implantar. Só publique conteúdo e imagens que possa legalmente disponibilizar.

## Fluxo

Upload MP4 e capa -> gravação persistente -> atualização de catálogo -> TV verifica
a revisão a cada 60 segundos sem interromper a reprodução. O player de 3.2.1 permanece.
Preferir H.264/AAC e MP4 com faststart. A verificação de cabeçalho não garante codec
compatível; não existe transcodificação automática nesta etapa.

O APK instalado ainda aponta para o endereço anterior. Após definir um domínio
HTTPS, será necessário testar a migração do endereço remoto e as permissões de rede
do APK, mantendo os dados de perfil conforme as limitações do WebView.

## Testes

Instale ffmpeg e rode python -m unittest -v test_servidor.
Testes de autenticação, upload, catálogo, Range e exclusão. O teste da TV física
e a hospedagem 24 horas permanecem pendentes. Upload de episódios, capas via TMDB,
transcodificação e backup automático não fazem parte desta primeira etapa.

## Upload MKV e DUAL (4.0)
Instale FFmpeg e ffprobe no servidor (Termux: `pkg install ffmpeg`). O painel aceita MP4 e MKV. Para MKV H.264 8 bits, remultiplexa em MP4 com faststart sem recodificar a imagem. Selecione faixa padrão, português, inglês ou faixa 1/2. Publica somente uma faixa de áudio e converte áudio incompatível para AAC estéreo. MP4 no modo Original permanece como enviado. Legendas internas e troca de áudio na TV ainda não disponíveis para os MKV convertidos. Durante a preparação, mantenha a aba aberta. É necessário espaço temporário para entrada e saída.
