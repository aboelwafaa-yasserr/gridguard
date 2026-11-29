# Tenant Isolation Specification

Sprint 2, Lane 6 (AppSec & API Security)
Reference: OWASP API Security Top 10 2023, API1:2023 Broken Object Level Authorization (BOLA)

## 1. Purpose

Each substation is a tenant. A user belonging to substation A must never read,
create, modify or delete assets that belong to substation B. This document
defines the scoping rules, where they are enforced, and what is still pending.

## 2. Deliverables in this change

| File | Role |
|---|---|
| `backend/src/schemas/tenant_scope.py` | `TenantScope`, `TenantAccessDenied`, `ScopedAssetCreate` |
| `backend/src/helpers/scope_validator.py` | Compare requested ids with the token, apply the SQLAlchemy tenant filter |
| `backend/src/middleware/tenant_guard.py` | Middleware: verify JWT, extract claims, enforce scope |
| `tests/security/test_tenant_isolation.py` | Security tests (read, write, auth, performance) |

This change adds new files only. It does not modify `main.py`, `routes/*`,
`services/*` or `models/*` (see section 10 for the integration plan).

## 3. Findings in the current code (observed by code review)

1. `User` has no `substation_id` column, so `_get_user_substation_scope`
   in `routes/assets.py` always returns `None` for non-admin users.
2. `AssetService` only enforces the substation check when the scope is not
   `None`. Therefore a non-admin user currently gets no substation restriction.
   This was inferred from reading the code and should be confirmed by running
   the integration tests listed in section 10.
3. `/auth/login` issues tokens with `sub`, `user_id` and `role`, but no
   `substation_id`. The middleware in this change requires the claim for
   non-admin roles, so those users are denied until the claim is issued.
4. `list_assets` and the other endpoints accept `substation_id` from the query
   string. Client-supplied values must only ever be compared with the token.
5. `helpers/auth.py` falls back to a hard-coded development secret when
   `JWT_SECRET_KEY` is not set. Anyone who reads the repository could forge
   tokens in an environment that relies on the fallback. The environment
   variable must be set everywhere, and the fallback should be removed.

## 4. Threat model

| Attack | Example | Defense |
|---|---|---|
| Query tampering | `GET /assets?substation_id=2` with a token for substation 1 | Middleware returns 403 |
| Path tampering | `GET /substations/2/assets` | Middleware returns 403 |
| Hidden duplicate parameter | `?substation_id=1&substation_id=2` | All values are checked |
| Look-alike digits | `?substation_id=١` | Only ASCII digits are accepted |
| Payload binding | `POST /assets` with `"substation_id": 2` | Validator raises 403 |
| Object ID guessing | `GET /assets/3` owned by another substation | Filtered query, response is 404 |
| Account without a substation | Non-admin token with no `substation_id` | Denied (fail closed) |
| Forged or wrong-type token | Bad signature, `alg=none`, expired, refresh token | Middleware returns 401 |

## 5. Trust model

- The only trusted source of the caller's tenant is the verified JWT.
- Query parameters, path parameters, headers (other than Authorization) and
  the request body are untrusted. They are compared against the token and are
  never used to decide which tenant's data is returned.
- The substation written on a new asset comes from the token.

## 6. JWT requirements

| Claim | Rule |
|---|---|
| `exp` | Required. Expired tokens are rejected |
| `type` | Must be `access`. Refresh tokens are rejected |
| `role` | Required string, 1 to 32 characters |
| `substation_id` | Positive integer. Required for every role except those in `CROSS_TENANT_ROLES` |

The secret and algorithm come from `helpers/auth.py` (`SECRET_KEY`, `ALGORITHM`,
HS256 only), so the middleware and the login endpoint can never disagree.
The secret must be at least 32 characters.

## 7. Role policy

`CROSS_TENANT_ROLES` in `schemas/tenant_scope.py` is `{"Admin", "SuperAdmin"}`.
This mirrors the existing behaviour of `_get_user_substation_scope`, where
these roles have global visibility. Other roles are confined to the substation
in their token. When an admin creates an asset, `substation_id` is mandatory in
the payload. **Pending team decision:** confirm that admins should keep global
visibility, or move to a stricter model.

## 8. Request flow

1. Public paths and CORS preflight (`OPTIONS`) skip the check. The public list
   includes `/auth/login`, `/auth/register` and `/auth/refresh`.
2. Read `Authorization: Bearer <token>`. Missing or wrong scheme: 401.
3. Verify signature, expiry and token type, then build a `TenantScope`.
   Invalid: 401.
4. Collect every substation id in the query string and path. Malformed or
   different from the token: 403. A non-admin token without a substation: 403.
5. Store the scope in `request.state.tenant_scope`.

The middleware makes no I/O calls, so each check is CPU-only. The test suite
asserts an average under 5 ms.

**Token revocation:** the middleware does not query the Redis blacklist
(it would add network I/O to every request). Endpoints must keep
`Depends(get_current_user)`, which rejects revoked tokens and fails closed if
Redis is unavailable.

## 9. Status codes

| Code | Meaning |
|---|---|
| 401 | Missing, malformed, expired, forged or wrong-type token, or invalid claims |
| 403 | Valid token, but the request names a different substation, or the account has no substation |
| 404 | Asset not found in the caller's substation (also returned for other tenants' assets, so their existence is not revealed) |
| 422 | Payload failed validation |

## 10. Integration plan (not part of this change)

1. Add `app.add_middleware(TenantGuardMiddleware)` in `main.py` after CORS, and
   `register_tenant_handlers(app)`.
2. Add a `substation_id` column to `User` (with a migration) and include
   `substation_id` in the access token built in `routes/auth.py`.
3. Replace `_get_user_substation_scope` in `routes/assets.py` with
   `Depends(get_tenant_scope)`, and route all asset queries through
   `apply_tenant_filter`. Return 404 instead of 403 for assets of other
   tenants.
4. Use `ScopedAssetCreate` in `POST /assets` and always write the substation
   from `bind_substation`.
5. Apply the same pattern to `work_orders` endpoints and the spatial radius query.
6. Add integration tests that call the real `/assets` routes with tokens from
   two different substations.
7. Remove the hard-coded fallback secret in `helpers/auth.py`.

## 11. Rules for endpoint authors

1. Every non-public endpoint depends on `get_tenant_scope` and `get_current_user`.
2. Every query on a tenant-owned table goes through `apply_tenant_filter`.
3. Never filter data by a substation id taken from the client.
4. Models of tenant-owned tables must have a `substation_id` column.
   `apply_tenant_filter` refuses to build a query without it.

## 12. Testing

Run from the project root:

```
python -m pytest tests/security/test_tenant_isolation.py -v
```

The suite covers read isolation, write isolation, admin behaviour, accounts
without a substation, authentication failures (including `alg=none` and
refresh tokens), fail-closed behaviour and the latency budget. It runs against
a small test application that uses the real middleware and validators.

## 13. Known limitations

- The tests do not exercise `routes/assets.py` because the middleware is not
  wired into `main.py` yet (section 10).
- Path scoping recognizes only `/substations/<id>/...` and
  `/api/v<N>/substations/<id>/...`. New patterns must be added to `_PATH_RE`.
- Isolation depends on every query using `apply_tenant_filter`. Database
  row-level security (for example PostgreSQL RLS) is recommended as a second
  layer.
- Access tokens remain valid until expiry unless blacklisted. Keep their
  lifetime short.