# Tenant access in development

Run `make init` and `make up`. For an existing install, initialization adds a separate random runtime password to the existing ignored environment file. The migration job provisions the `aether_runtime` login and applies the schema. The API connects as that login. Keep migration credentials out of API containers. Roll back by deploying the previous API/configuration first. Leave additive tables in place to preserve data unless an operator explicitly authorizes and backs up a schema downgrade.

A trusted database operator provisions a tenant by inserting a row in `tenants`, then adding the user's verified `/api/v1/me` subject to `tenant_memberships`. Insert projects with their tenant ID. Grant project access to a member or viewer by inserting the same tenant ID, project ID, and subject into `project_memberships`. Owners and admins can read every project in their own tenant. The runtime has no permission to provision or change membership.

The API takes the subject from a verified token and sets subject and tenant context only inside a database transaction. PostgreSQL row policies constrain the restricted login even when a read statement omits its tenant filter. Tenant listing and project reads produce append-only audit events. Owners and admins can query tenant-scoped activity. Denied project reads and tenant-list events have no tenant scope and are reserved for an operator. Additional mutation events can be added when the corresponding write APIs exist.

## Verify two identities

Use a disposable Compose project with free ports. The checker inserts randomized fixtures and leaves them in that disposable database.

```sh
make init
export COMPOSE_PROJECT_NAME=aether-tenancy
export AETHER_PORT=18082 AETHER_IDENTITY_PORT=18083
make up
export AETHER_TEST_OWNER_URL="postgresql+asyncpg://aether:$(sed -n 's/^POSTGRES_PASSWORD=//p' .env)@postgres:5432/aether"
docker-compose --env-file .env exec -T -e AETHER_TEST_OWNER_URL api python - < scripts/check_tenant_isolation.py
unset AETHER_TEST_OWNER_URL
```

Use `docker compose` in place of `docker-compose` if your installation uses the plugin. The checker exercises FastAPI with two locally signed tokens and the actual migrated PostgreSQL database. It verifies object access, unauthenticated rejection, restricted database privileges, row isolation and cleanup of the transaction context. Browser login against the real Keycloak realm is tracked separately.


## Model registry

The database operator can register a deployment by inserting a tenant ID, a display name, and `provider_kind = 'mock'`, `model_name = 'aether-mock'`, and `gateway_alias = 'aether-mock'` into `model_deployments`. PostgreSQL assigns the deployment ID. For new mock routes, also set `context_tokens`, `max_output_tokens`, and `max_classification` (for example, `16384`, `32`, and `'confidential'`). A mock entry with undeclared limits is visible as metadata and cannot be used by the workflow. The tenant's `data_classification` defaults to `internal`. A trusted database operator can change it. Tenants can use the same mock gateway alias without sharing their registry rows. Membership permits viewing deployment metadata. The API database role has no write privileges on the registry.

An operator can also register the fixed local alias using the [Ollama setup guide](ollama.md). The registry stores no endpoint URLs or credentials. Listing a deployment does not invoke LiteLLM or modify routing. The two-identity checker above seeds a different mock deployment in each tenant and registers Ollama for only one tenant, and verifies isolation through both the API and direct PostgreSQL reads.
