#!/usr/bin/env bash
set -euo pipefail
umask 077
port=${AETHER_PORT:-8080}
[[ $port =~ ^[0-9]{1,5}$ ]] && (( 10#$port > 0 && 10#$port <= 65535 ))
origin="http://127.0.0.1:$port"
temporary=$(mktemp -d)
trap 'rm -rf "$temporary"' EXIT
admin() {
  /opt/keycloak/bin/kcadm.sh "$@" --config "$temporary/admin.config"
}
admin config credentials --server http://127.0.0.1:8080/auth --realm master \
  --user "$KC_BOOTSTRAP_ADMIN_USERNAME" --password "$KC_BOOTSTRAP_ADMIN_PASSWORD"
cat > "$temporary/client.json" <<JSON
{
  "clientId": "aether-web",
  "protocol": "openid-connect",
  "enabled": true,
  "publicClient": true,
  "standardFlowEnabled": true,
  "directAccessGrantsEnabled": false,
  "implicitFlowEnabled": false,
  "serviceAccountsEnabled": false,
  "redirectUris": ["$origin/"],
  "webOrigins": ["$origin"],
  "attributes": {
    "pkce.code.challenge.method": "S256",
    "post.logout.redirect.uris": "$origin/"
  }
}
JSON
lookup_client() {
  admin get clients -r aether -q clientId=aether-web --fields id --format csv --noquotes |
    sed -nE '/^[a-f0-9-]{36}$/p'
}
client_id=$(lookup_client)
if [[ -z $client_id ]]; then
  client_id=$(admin create clients -r aether -f "$temporary/client.json" -i)
else
  admin update "clients/$client_id" -r aether -f "$temporary/client.json"
fi
cat > "$temporary/mapper.json" <<'JSON'
{
  "name": "aether-api-audience",
  "protocol": "openid-connect",
  "protocolMapper": "oidc-audience-mapper",
  "config": {
    "included.custom.audience": "aether-api",
    "access.token.claim": "true",
    "id.token.claim": "false"
  }
}
JSON
endpoint="clients/$client_id/protocol-mappers/models"
mappers=$(admin get "$endpoint" -r aether --fields name,id --format csv --noquotes)
mapper_id=
while IFS=, read -r first second; do
  if [[ $first == aether-api-audience ]]; then
    mapper_id=$second
  elif [[ $second == aether-api-audience ]]; then
    mapper_id=$first
  fi
done <<< "$mappers"
if [[ -z $mapper_id ]]; then
  admin create "$endpoint" -r aether -f "$temporary/mapper.json"
else
  admin update "$endpoint/$mapper_id" -r aether -f "$temporary/mapper.json"
fi
