from __future__ import annotations

from typing import Iterable, Optional

from fastapi import FastAPI, HTTPException, Request
from jose import JWTError, jwt
from pydantic import ValidationError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from ..helpers.auth import ALGORITHM, SECRET_KEY
from ..helpers.scope_validator import enforce_scope, requested_substation_ids
from ..schemas.tenant_scope import TenantAccessDenied, TenantScope

# مسارات مفتوحة من غير توكن. /auth/refresh بتاخد الـ refresh token في الـ body
# وبتتحقق منه بنفسها، فلازم تكون هنا.
PUBLIC_PATHS = frozenset(
    {
        "/",
        "/health",
        "/docs",
        "/redoc",
        "/openapi.json",
        "/auth/login",
        "/auth/register",
        "/auth/refresh",
    }
)
MIN_SECRET_LENGTH = 32


class TenantAuthError(Exception):
    """توكن ناقص أو مزوّر أو منتهي أو من النوع الغلط (HTTP 401)."""


def resolve_scope(
    token: str, secret: str, algorithms: Iterable[str] = (ALGORITHM,)
) -> TenantScope:
    """بتتأكد من التوكن وتطلّع منه محطة المستخدم ودوره."""
    try:
        claims = jwt.decode(
            token,
            secret,
            algorithms=list(algorithms),  # قائمة صريحة: بتمنع alg=none
            options={"require_exp": True},
        )
    except (JWTError, ValueError) as exc:
        raise TenantAuthError("Invalid or expired token") from exc

    if claims.get("type") != "access":
        raise TenantAuthError("Invalid token type")

    try:
        return TenantScope(
            substation_id=claims.get("substation_id"),
            role=claims.get("role"),
        )
    except ValidationError as exc:
        raise TenantAuthError("Invalid token claims") from exc


def _json(status: int, detail: str, headers: Optional[dict] = None) -> JSONResponse:
    return JSONResponse({"detail": detail}, status_code=status, headers=headers)


class TenantGuardMiddleware(BaseHTTPMiddleware):
    def __init__(
        self,
        app,
        secret: Optional[str] = None,
        algorithms: Iterable[str] = (ALGORITHM,),
        public_paths: Iterable[str] = PUBLIC_PATHS,
    ) -> None:
        secret = secret or SECRET_KEY
        if len(secret) < MIN_SECRET_LENGTH:
            raise ValueError(
                f"JWT secret must be at least {MIN_SECRET_LENGTH} characters"
            )
        super().__init__(app)
        self._secret = secret
        self._algorithms = tuple(algorithms)
        self._public_paths = frozenset(public_paths)

    async def dispatch(self, request: Request, call_next):
        # طلبات CORS preflight والصفحات العامة مش محتاجة توكن
        if request.method == "OPTIONS" or request.url.path in self._public_paths:
            return await call_next(request)

        scheme, _, token = request.headers.get("authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not token.strip():
            return _json(401, "Missing bearer token", {"WWW-Authenticate": "Bearer"})

        try:
            scope = resolve_scope(token.strip(), self._secret, self._algorithms)
        except TenantAuthError as exc:
            return _json(401, str(exc), {"WWW-Authenticate": "Bearer"})

        try:
            enforce_scope(
                scope,
                requested_substation_ids(
                    request.query_params.multi_items(), request.url.path
                ),
            )
        except TenantAccessDenied as exc:
            return _json(403, exc.detail)

        request.state.tenant_scope = scope
        return await call_next(request)


def get_tenant_scope(request: Request) -> TenantScope:
    """Dependency للـ endpoints. لو الـ middleware ماشتغلش يرفض.

    مهم: الـ middleware ما بيفحصش الـ blacklist (عشان مفيش I/O وقيد الـ 5ms).
    فلازم الـ endpoint يفضل عنده Depends(get_current_user) كمان،
    لأنه هو اللي بيرفض التوكنات الملغية.
    """
    scope = getattr(request.state, "tenant_scope", None)
    if scope is None:
        raise HTTPException(status_code=401, detail="Tenant scope unavailable")
    return scope


def register_tenant_handlers(app: FastAPI) -> None:
    """بتحوّل TenantAccessDenied اللي بتحصل جوه الـ endpoints لـ 403."""

    @app.exception_handler(TenantAccessDenied)
    async def _denied(_: Request, exc: TenantAccessDenied) -> JSONResponse:
        return _json(403, exc.detail)