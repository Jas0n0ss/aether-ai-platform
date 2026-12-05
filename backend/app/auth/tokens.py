from asyncio import Lock
from time import monotonic
from typing import Literal

import httpx
import jwt
from pydantic import BaseModel, Field


class AccessIdentity(BaseModel):
    sub: str = Field(min_length=1, max_length=255)
    typ: Literal["Bearer"]


class IdentityUnavailable(Exception):
    """The service could not obtain a trusted signing key set."""


class TokenVerifier:
    def __init__(self, client: httpx.AsyncClient, jwks_url: str, issuer: str, audience: str):
        self.client = client
        self.jwks_url = jwks_url
        self.issuer = issuer
        self.audience = audience
        self.keys: dict[str, jwt.PyJWK] = {}
        self.expires_at = 0.0
        self.lock = Lock()

    async def _signing_keys(self) -> dict[str, jwt.PyJWK]:
        async with self.lock:
            if monotonic() >= self.expires_at:
                try:
                    response = await self.client.get(self.jwks_url)
                    response.raise_for_status()
                    key_set = jwt.PyJWKSet.from_dict(response.json())
                    keys: dict[str, jwt.PyJWK] = {}
                    for key in key_set.keys:
                        if key.algorithm_name != "RS256" or not key.key_id:
                            continue
                        if key.public_key_use not in (None, "sig") or key.key_id in keys:
                            continue
                        keys[key.key_id] = key
                    if not keys:
                        raise IdentityUnavailable
                except (httpx.HTTPError, jwt.PyJWTError, ValueError, TypeError, AttributeError):
                    raise IdentityUnavailable from None
                self.keys = keys
                self.expires_at = monotonic() + 60
            return self.keys

    async def verify(self, token: str) -> AccessIdentity:
        if len(token) > 16_384:
            raise jwt.InvalidTokenError("Token too large")
        header = jwt.get_unverified_header(token)
        kid = header.get("kid")
        if not isinstance(kid, str) or header.get("alg") != "RS256":
            raise jwt.InvalidTokenError("Unsupported token header")
        key = (await self._signing_keys()).get(kid)
        if key is None:
            raise jwt.InvalidTokenError("Unknown signing key")
        claims = jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            issuer=self.issuer,
            audience=self.audience,
            options={"require": ["exp", "iat", "iss", "aud", "sub", "typ"]},
        )
        return AccessIdentity.model_validate(claims)
