from __future__ import annotations

from typing import Any, Mapping, Optional

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator

from .asset import AssetCreate as BaseAssetCreate

# الأدوار اللي ليها رؤية كل المحطات. نفس المعمول به في routes/assets.py حالياً.
CROSS_TENANT_ROLES: frozenset[str] = frozenset({"Admin", "SuperAdmin"})


class TenantAccessDenied(Exception):
    """بتتعمل لما حد يحاول يوصل لمحطة مش بتاعته (HTTP 403).

    مش وارثة من ValueError عن قصد: Pydantic كان هيحوّلها لـ 422،
    واحنا عايزين 403.
    """

    def __init__(self, detail: str = "Access to this substation is forbidden") -> None:
        super().__init__(detail)
        self.detail = detail


class TenantScope(BaseModel):
    """هوية المستخدم المستخرجة من الـ JWT. المصدر الوحيد للحقيقة."""

    model_config = ConfigDict(frozen=True)

    substation_id: Optional[int] = Field(default=None, gt=0)
    role: str = Field(min_length=1, max_length=32)

    @property
    def can_cross_tenants(self) -> bool:
        return self.role in CROSS_TENANT_ROLES


class ScopedAssetCreate(BaseAssetCreate):
    """نفس AssetCreate الموجود، بس substation_id بيتراجع قبل ما يتقبل."""

    substation_id: Optional[int] = None

    @field_validator("substation_id")
    @classmethod
    def _must_match_scope(
        cls, value: Optional[int], info: ValidationInfo
    ) -> Optional[int]:
        if value is None:
            return value
        scope = (info.context or {}).get("scope")
        if scope is None:
            # fail closed: مفيش scope نقارن بيه
            raise TenantAccessDenied("Tenant scope unavailable")
        if scope.can_cross_tenants:
            return value
        if value != scope.substation_id:
            raise TenantAccessDenied("Cannot bind an asset to a foreign substation")
        return value

    @classmethod
    def for_scope(
        cls, data: Mapping[str, Any], scope: TenantScope
    ) -> "ScopedAssetCreate":
        return cls.model_validate(data, context={"scope": scope})

    def bind_substation(self, scope: TenantScope) -> "ScopedAssetCreate":
        """بترجّع نسخة المحطة فيها دايماً من التوكن مش من العميل."""
        if scope.can_cross_tenants:
            if self.substation_id is None:
                raise TenantAccessDenied("substation_id is required")
            return self
        if scope.substation_id is None:
            raise TenantAccessDenied("No substation assigned to this account")
        return self.model_copy(update={"substation_id": scope.substation_id})