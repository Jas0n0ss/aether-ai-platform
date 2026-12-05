# ADR 0002: Verify identity at the API boundary

Status: accepted for Phase 2

Keycloak issues access tokens. The API validates the configured issuer, API audience, signature, and lifetime before resolving tenant and project membership in PostgreSQL. The browser will use Authorization Code with PKCE. Identity and role claims do not replace application membership checks. Tenant-owned tables will use RLS under a restricted runtime role.

Use a fixed, deployment-configured JWKS URL. It may use an internal service address for development while the issuer claim continues to identify the browser-facing realm. The API does not follow a key URL from a token. The local mock diagnostic remains restricted to the fixed development route.

The initial verifier caches a trusted key set for 60 seconds, including when a token presents an unknown key ID. This bounds JWKS requests during normal operation and means a new signing key can take up to 60 seconds to be recognized. If refresh fails when the cache has expired, identity requests fail closed.
