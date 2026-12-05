#!/bin/sh
set -eu
if [ -e .env ]; then
    printf '%s\n' '.env already exists.'
    exit 0
fi
umask 077
set -C
postgres_password=$(openssl rand -hex 24)
gateway_key=$(openssl rand -hex 24)
keycloak_password=$(openssl rand -hex 24)
cat > .env <<ENV
AETHER_PORT=8080
AETHER_IDENTITY_PORT=8081
POSTGRES_PASSWORD=$postgres_password
GATEWAY_KEY=sk-$gateway_key
KEYCLOAK_ADMIN_PASSWORD=$keycloak_password
ENV
printf '%s\n' 'Created .env with local development credentials.'
