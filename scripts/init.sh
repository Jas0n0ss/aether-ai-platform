#!/bin/sh
set -eu
if [ -e .env ]; then
    if ! grep -q '^AETHER_RUNTIME_DB_PASSWORD=' .env; then
        runtime_password=$(openssl rand -hex 24)
        printf '\nAETHER_RUNTIME_DB_PASSWORD=%s\n' "$runtime_password" >> .env
        printf '%s\n' 'Added the runtime database credential to .env.'
    fi
    if ! grep -q '^AETHER_WORKER_DB_PASSWORD=' .env; then
        worker_password=$(openssl rand -hex 24)
        printf '\nAETHER_WORKER_DB_PASSWORD=%s\n' "$worker_password" >> .env
        printf '%s\n' 'Added the worker database credential to .env.'
    else
        printf '%s\n' '.env already exists.'
    fi
    exit 0
fi
umask 077
set -C
postgres_password=$(openssl rand -hex 24)
runtime_password=$(openssl rand -hex 24)
worker_password=$(openssl rand -hex 24)
gateway_key=$(openssl rand -hex 24)
keycloak_password=$(openssl rand -hex 24)
cat > .env <<ENV
AETHER_PORT=8080
AETHER_IDENTITY_PORT=8081
POSTGRES_PASSWORD=$postgres_password
AETHER_RUNTIME_DB_PASSWORD=$runtime_password
AETHER_WORKER_DB_PASSWORD=$worker_password
GATEWAY_KEY=sk-$gateway_key
KEYCLOAK_ADMIN_PASSWORD=$keycloak_password
ENV
printf '%s\n' 'Created .env with local development credentials.'
