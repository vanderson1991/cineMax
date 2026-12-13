#!/usr/bin/env bash
set -euo pipefail
# Fresh Ubuntu VM. Run with sudo after DNS points to its public IP.
if [[ $EUID -ne 0 ]]; then echo 'Execute com sudo.' >&2; exit 1; fi
if [[ ! -f /etc/os-release ]]; then exit 1; fi
. /etc/os-release
if [[ ${ID:-} != ubuntu ]]; then echo 'Use uma VM Ubuntu.' >&2; exit 1; fi
read -rp 'Dominio DNS apontando para o IP publico da VM: ' DOMAIN
if [[ ! $DOMAIN =~ ^[A-Za-z0-9]([A-Za-z0-9.-]*[A-Za-z0-9])?\.[A-Za-z]{2,63}$ ]]; then echo 'Dominio invalido.' >&2; exit 1; fi
if [[ -e /srv/cinemax ]]; then echo 'Instalacao existente: nao sobrescrever.' >&2; exit 1; fi
apt-get update
apt-get install -y git docker.io openssl
systemctl enable --now docker
umask 077
install -d -m 700 /srv/cinemax /srv/cinemax/media /srv/cinemax/proxy
git clone --depth 1 --branch cinemax-4.0 https://github.com/vanderson1991/cineMax.git /srv/cinemax/repo
PASSWORD=$(openssl rand -hex 24)
printf 'CINE_ADMIN_PASSWORD=%s\nCINE_HOST=0.0.0.0\nCINE_DATA=/data\nPORT=8080\n' "$PASSWORD" > /srv/cinemax/admin.env
printf '%s {\n    reverse_proxy cinemax:8080\n}\n' "$DOMAIN" > /srv/cinemax/proxy/Caddyfile
docker build -t cinemax:4.0 /srv/cinemax/repo
docker network create cinemax-net
docker run -d --name cinemax --restart unless-stopped --network cinemax-net --env-file /srv/cinemax/admin.env -v /srv/cinemax/media:/data cinemax:4.0
docker run -d --name cinemax-https --restart unless-stopped --network cinemax-net -p 80:80 -p 443:443 -v /srv/cinemax/proxy/Caddyfile:/etc/caddy/Caddyfile:ro -v cinemax-caddy-data:/data -v cinemax-caddy-config:/config caddy:2
printf '\nPainel: https://%s/admin.html\nTV: https://%s/\n' "$DOMAIN" "$DOMAIN"
printf 'Senha inicial do painel (guarde em local privado): %s\n' "$PASSWORD"
echo 'Confira o HTTPS antes de enviar arquivos. DNS e portas 80/443 precisam estar liberados na OCI e no firewall da VM.'
echo 'Biblioteca persistente: /srv/cinemax/media. Faça backups. O catalogo de videos e publico; publique apenas conteudo autorizado.'
