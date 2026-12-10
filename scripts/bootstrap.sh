#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
environment="${1:-dev}"
case "$environment" in dev|staging) ;; *) echo 'dev vagy staging szükséges'; exit 1 ;; esac
mkdir -p ".secrets/$environment"
chmod 700 .secrets ".secrets/$environment"
if [ ! -f ".secrets/$environment/admin_token" ]; then
  umask 077
  head -c 48 /dev/urandom | base64 > ".secrets/$environment/admin_token"
fi
# A könyvtár védi a hoston; a bind-mountolt fájl a nem root konténerből olvasható.
chmod 644 ".secrets/$environment/admin_token"
docker compose --env-file "deploy/$environment.env" up -d --build --wait
