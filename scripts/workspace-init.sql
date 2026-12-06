\getenv subject SUBJECT
\getenv model MODEL

BEGIN;
SELECT pg_advisory_xact_lock(hashtextextended(:'subject', 601));

SELECT COALESCE((
    SELECT t.id FROM tenants t JOIN tenant_memberships m ON m.tenant_id = t.id
    WHERE t.name = 'Personal workspace' AND m.subject = :'subject' AND m.role = 'owner'
    ORDER BY t.id LIMIT 1
), gen_random_uuid()) AS workspace_id \gset

INSERT INTO tenants (id, name) VALUES (:'workspace_id', 'Personal workspace')
ON CONFLICT (id) DO NOTHING;

INSERT INTO tenant_memberships (tenant_id, subject, role)
VALUES (:'workspace_id', :'subject', 'owner')
ON CONFLICT (tenant_id, subject) DO NOTHING;

INSERT INTO model_deployments (
    tenant_id, name, provider_kind, model_name, gateway_alias,
    context_tokens, max_output_tokens, max_classification
)
VALUES (:'workspace_id', 'Mock workflow', 'mock', 'aether-mock', 'aether-mock',
        16384, 32, 'confidential')
ON CONFLICT (tenant_id, name) DO NOTHING;

INSERT INTO model_deployments (
    tenant_id, name, provider_kind, model_name, gateway_alias,
    context_tokens, max_output_tokens, max_classification
)
SELECT :'workspace_id'::uuid, 'Local Ollama', 'ollama', :'model', 'aether-ollama',
       4096, 256, 'confidential'
WHERE :'model' <> ''
ON CONFLICT (tenant_id, name) DO UPDATE SET model_name = EXCLUDED.model_name
WHERE model_deployments.provider_kind = 'ollama'
  AND model_deployments.gateway_alias = 'aether-ollama';

COMMIT;
SELECT :'workspace_id' AS personal_workspace_id;
