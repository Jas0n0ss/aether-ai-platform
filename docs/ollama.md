# Use an existing Ollama model through LiteLLM

This development override connects the internal LiteLLM gateway to a host-native Ollama instance. It keeps the default mock route available. No model is downloaded, no additional port is published, and the Aether web/API surface is unchanged.

## Run on macOS with Colima

Start Ollama on the host, then use `ollama list` to select a model already installed locally. Use a local model tag, not an Ollama Cloud model. The example below uses `qwen2.5-coder:14b`.

```sh
make init
export AETHER_OLLAMA_MODEL=ollama_chat/qwen2.5-coder:14b
make up COMPOSE='docker-compose -f docker-compose.yml -f compose.ollama.yml'
docker-compose --env-file .env -f docker-compose.yml -f compose.ollama.yml \
  exec -T api python - < scripts/check_ollama.py
```

Use `docker compose` in place of `docker-compose` if your installation uses the plugin. The checker submits a short request to each gateway alias and checks that the mock remains deterministic and Ollama returns text. The gateway key comes from the API container environment.

The default Compose configuration keeps LiteLLM on its internal network. The override adds an unpublished Nginx relay on a separate network that can reach the host. That relay only accepts `POST /api/chat` to the fixed host Ollama endpoint. It strips the gateway authorization header. Test host reachability separately on Docker runtimes that do not resolve `host.docker.internal` to the host; this setup is verified on Colima.

To return to the mock-only gateway, run the following from the same Compose project:

```sh
docker-compose --env-file .env up -d --wait litellm
docker-compose --env-file .env -f docker-compose.yml -f compose.ollama.yml stop ollama-relay
```

## Register the local model for a tenant

After the gateway check passes, a trusted database operator can record an Ollama deployment:

```sql
INSERT INTO model_deployments (tenant_id, name, provider_kind, model_name, gateway_alias)
VALUES ('<tenant-uuid>', 'Local Ollama', 'ollama', 'qwen2.5-coder:14b', 'aether-ollama');
```

Use the installed model name without the `ollama_chat/` prefix. Members of the configured tenant can read the deployment using `GET /api/v1/tenants/{tenant_id}/models`. Other tenants need their own row. The stored name is metadata and must match the model in the operator-managed gateway configuration. This registry entry does not provision the gateway, check its live availability, or grant tenant users direct gateway access.
