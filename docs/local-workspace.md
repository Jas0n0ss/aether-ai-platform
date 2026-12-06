# Run the personal workspace locally

## Start with an installed Ollama model

1. Start Ollama on the host. Use `ollama list` to choose an installed local tag. The example uses `qwen2.5-coder:14b`.
2. From the repository root, start the local stack:

   ```sh
   make init
   export AETHER_OLLAMA_MODEL=ollama_chat/qwen2.5-coder:14b
   make up COMPOSE='docker-compose -f docker-compose.yml -f compose.ollama.yml'
   ```

   If you use the Docker CLI plugin, replace `docker-compose` with `docker compose`.

3. Create a regular user in the `aether` realm in the [local Keycloak admin console](http://127.0.0.1:8081/auth/). Set a password under **Credentials**. Use this regular account to sign in at [Aether](http://127.0.0.1:8080/).
4. Copy the workspace initialization command shown after sign-in, and append the installed model tag. For example:

   ```sh
   make workspace-init SUBJECT='<subject shown in Aether>' MODEL=qwen2.5-coder:14b
   ```

5. Reload Aether, sign in again, select **Ollama · local inference**, and run a short task. The task appears under **Background tasks**. When it succeeds, select **Open result** to view the Planner, Executor and Reviewer outputs. You can close the page and later sign in again to find the task. **Recent runs** also includes older completed runs.

The workspace setup command is safe to rerun for the same subject. It provisions a personal tenant and a default mock deployment. Supplying `MODEL` also configures the fixed local Ollama alias. The model tag must match `AETHER_OLLAMA_MODEL`, excluding the adapter prefix.

For the mock-only experience, run `make up` without the Ollama override and omit `MODEL` from initialization. The mock returns fixture outputs. The Ollama path performs real inference on the host. Both use the same tenant and data-policy checks. Caller-provided URLs and model credentials are not supported.

## Submission behavior

The workbench sends an `Idempotency-Key` and receives a run ID as soon as PostgreSQL accepts the job. Repeating the same request with the same key returns its current state. Reusing the key for different input is rejected.

The Compose worker processes queued tasks and saves each completed role in PostgreSQL. After a restart it can continue from the last completed role. If the worker stopped with a model call in progress, the job appears as **Interrupted**. Submit a new task if you want to repeat it. Task status is updated by polling.

Select **Cancel task** next to a queued job in **Background tasks**. If the worker claims it first, the page refreshes its status. A successfully cancelled job remains visible in the workspace.
