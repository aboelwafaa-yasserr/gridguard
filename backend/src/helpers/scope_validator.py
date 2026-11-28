from __future__ import annotations

import re
from typing import Any, Iterable

from ..schemas.tenant_scope import TenantAccessDenied, TenantScope

QUERY_KEY = "substation_id"

# بتلقط /substations/5/... أو /api/v1/substations/5/...
_PATH_RE = re.compile(r"^/(?:api/v\d+/)?substations/([^/]+)(?:/|$)")


def _parse_id(raw: str) -> int:
    """بتقبل أرقام إنجليزية عادية بس. غير كده يترفض.

    isascii بتمنع الأرقام الشبيهة (int("٥") بتساوي 5 في بايثون).
    """
    if not (raw.isascii() and raw.isdigit()):
        raise TenantAccessDenied("Malformed substation_id")
    return int(raw)


def requested_substation_ids(
    query_items: Iterable[tuple[str, str]], path: str
) -> list[int]:
    """كل أرقام المحطات اللي العميل ذكرها في الـ query أو الـ path.

    لازم query_items تيجي من multi_items() عشان
    ?substation_id=1&substation_id=2 مايخبّيش القيمة التانية.
    """
    ids = [_parse_id(v) for k, v in query_items if k == QUERY_KEY]
    match = _PATH_RE.match(path)
    if match:
        ids.append(_parse_id(match.group(1)))
    return ids


def enforce_scope(scope: TenantScope, requested_ids: Iterable[int]) -> None:
    """لو أي رقم مختلف عن محطة المستخدم في التوكن: 403.

    مستخدم عادي من غير محطة في التوكن بيترفض حتى لو مطلبش محطة (fail closed).
    """
    if scope.can_cross_tenants:
        return
    if scope.substation_id is None:
        raise TenantAccessDenied("No substation assigned to this account")
    for rid in requested_ids:
        if rid != scope.substation_id:
            raise TenantAccessDenied()


def apply_tenant_filter(stmt: Any, model: Any, scope: TenantScope) -> Any:
    """بتضيف WHERE substation_id = <محطة التوكن> لأي استعلام SQLAlchemy.

    بترفض لو الموديل مفيهوش عمود substation_id بدل ما ترجّع داتا من غير فلتر.
    """
    column = getattr(model, "substation_id", None)
    if column is None:
        raise RuntimeError(
            f"{getattr(model, '__name__', model)} has no substation_id column; "
            "refusing to run an unscoped query"
        )
    if scope.can_cross_tenants:
        return stmt
    if scope.substation_id is None:
        raise TenantAccessDenied("No substation assigned to this account")
    return stmt.where(column == scope.substation_id)