"""Validate externally issued RS256 access tokens; never accept identity from chat."""

import os
from dataclasses import dataclass
from functools import lru_cache

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class Principal:
    customer_id: str
    scopes: frozenset[str]


@lru_cache(maxsize=1)
def jwks_client():
    url = os.environ.get("AUTH_JWKS_URL", "")
    if not url.startswith("https://"):
        raise RuntimeError("HTTPS JWKS configuration required")
    return jwt.PyJWKClient(url, timeout=5, cache_jwk_set=True, lifespan=300)


def authenticate(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> Principal:
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(401, "Bearer access token required", headers={"WWW-Authenticate": "Bearer"})
    issuer, audience = os.getenv("AUTH_ISSUER"), os.getenv("AUTH_AUDIENCE")
    if not issuer or not audience or not os.getenv("AUTH_JWKS_URL"):
        raise HTTPException(503, "Authentication is not configured")
    try:
        key = jwks_client().get_signing_key_from_jwt(credentials.credentials).key
        claims = jwt.decode(
            credentials.credentials,
            key,
            algorithms=["RS256"],
            issuer=issuer,
            audience=audience,
            options={"require": ["exp", "iat", "sub", "iss", "aud"]},
            leeway=5,
        )
        subject = claims["sub"]
        if not isinstance(subject, str) or not 1 <= len(subject) <= 200:
            raise ValueError("Invalid subject")
        scope = claims.get("scope", "")
        if not isinstance(scope, str):
            raise ValueError("Invalid scopes")
        return Principal(subject, frozenset(scope.split()))
    except jwt.PyJWKClientConnectionError as exc:
        raise HTTPException(503, "Identity provider unavailable") from exc
    except (jwt.PyJWTError, ValueError, TypeError, KeyError) as exc:
        raise HTTPException(401, "Invalid or expired access token", headers={"WWW-Authenticate": "Bearer"}) from exc


def customer(principal: Principal = Depends(authenticate)) -> Principal:
    if "customer" not in principal.scopes:
        raise HTTPException(403, "Customer scope required")
    return principal


def approver(principal: Principal = Depends(authenticate)) -> Principal:
    if "orders:approve" not in principal.scopes:
        raise HTTPException(403, "Approval scope required")
    return principal
