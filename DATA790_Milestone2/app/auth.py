"""Server-side identity. The caller's role is NEVER taken from the request body.

Credentials, in precedence order:
1. `Authorization: Bearer <JWT>` - HS256, signed with JWT_SECRET; `exp`, `iss`,
   `aud`, `sub` are required; claims `role` and (for trainers) `doc_ids` set
   the AuthContext. The algorithm is pinned, so `alg=none`/RS-HS confusion fails.
2. `X-API-Key` - static key -> role (simple service accounts).
3. Anonymous -> `public`, unless REQUIRE_AUTH is on (then 401).

JWTs are minted by an operator (`python -m app.issue_token`); swap this seam for
institutional SSO/OIDC (e.g. Entra ID) when available.
"""
from __future__ import annotations

import hashlib
import hmac
import time
from dataclasses import dataclass

import jwt
from fastapi import HTTPException

from milestone2_security import AuthContext

from .config import Settings

VALID_ROLES = {"public", "coach", "staff", "trainer"}


@dataclass(frozen=True)
class Principal:
    actor: AuthContext
    identity: str  # stable, non-sensitive key for rate limiting / audit


def issue_token(settings: Settings, sub: str, role: str,
                doc_ids: list[str] | None = None, ttl_s: int = 3600) -> str:
    if role not in VALID_ROLES:
        raise ValueError("invalid role")
    if not settings.jwt_secret:
        raise ValueError("JWT_SECRET is not configured")
    now = int(time.time())
    claims = {"sub": sub, "role": role, "iss": settings.jwt_issuer,
              "aud": settings.jwt_audience, "iat": now, "exp": now + ttl_s}
    if doc_ids:
        claims["doc_ids"] = [str(d) for d in doc_ids]
    return jwt.encode(claims, settings.jwt_secret, algorithm="HS256")


def _from_jwt(settings: Settings, token: str) -> Principal:
    if not settings.jwt_secret:
        raise HTTPException(401, "invalid_token")
    try:
        claims = jwt.decode(
            token, settings.jwt_secret, algorithms=["HS256"],
            audience=settings.jwt_audience, issuer=settings.jwt_issuer,
            options={"require": ["exp", "iss", "aud", "sub"]})
    except jwt.PyJWTError:
        raise HTTPException(401, "invalid_token") from None
    role = claims.get("role")
    doc_ids = claims.get("doc_ids", [])
    if role not in VALID_ROLES or not isinstance(doc_ids, list) or \
            not all(isinstance(d, str) for d in doc_ids):
        raise HTTPException(401, "invalid_token")
    # Only trainers may carry restricted-document grants.
    allowed = frozenset(doc_ids) if role == "trainer" else frozenset()
    return Principal(AuthContext(role=role, authorized_doc_ids=allowed), f"sub:{claims['sub']}")


def resolve_principal(settings: Settings, authorization: str | None,
                      x_api_key: str | None, client_ip: str) -> Principal:
    if authorization is not None:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token:
            raise HTTPException(401, "invalid_token")
        return _from_jwt(settings, token.strip())
    if x_api_key is not None:
        for key, role in settings.api_keys.items():
            if hmac.compare_digest(key.encode(), x_api_key.encode()):
                digest = hashlib.sha256(key.encode()).hexdigest()[:12]
                return Principal(AuthContext(role=role), f"key:{digest}")
        raise HTTPException(401, "invalid_api_key")
    if settings.require_auth:
        raise HTTPException(401, "authentication_required")
    return Principal(AuthContext(role="public"), f"ip:{client_ip}")
