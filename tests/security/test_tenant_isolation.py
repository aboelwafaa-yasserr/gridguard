"""اختبارات عزل المحطات (Tenant Isolation).

تشغيل من جذر المشروع:
    python -m pytest tests/security/test_tenant_isolation.py -v
"""
import base64
import json
import time
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import Body, Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient
from jose import jwt
from pydantic import ValidationError
from sqlalchemy import String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from sqlalchemy.pool import StaticPool

from backend.src.helpers.auth import (
    ALGORITHM,
    SECRET_KEY,
    create_access_token,
    create_refresh_token,
)
from backend.src.helpers.scope_validator import (
    apply_tenant_filter,
    enforce_scope,
    requested_substation_ids,
)
from backend.src.middleware.tenant_guard import (
    TenantGuardMiddleware,
    get_tenant_scope,
    register_tenant_handlers,
    resolve_scope,
)
from backend.src.schemas.tenant_scope import (
    ScopedAssetCreate,
    TenantAccessDenied,
    TenantScope,
)


# ---------- داتابيز وتطبيق تجريبي (موديل بسيط خاص بالاختبار) ----------

class TestBase(DeclarativeBase):
    __test__ = False


class Asset(TestBase):
    __tablename__ = "assets"
    __test__ = False
    id: Mapped[int] = mapped_column(primary_key=True)
    asset_id: Mapped[str] = mapped_column(String(50))
    name: Mapped[str] = mapped_column(String(120))
    manufacturer: Mapped[str] = mapped_column(String(100))
    substation_id: Mapped[int] = mapped_column(index=True)


def valid_asset(**extra):
    data = {"asset_id": "AST-TRF-100", "name": "New asset", "manufacturer": "ABB"}
    data.update(extra)
    return data


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestBase.metadata.create_all(engine)
    with Session(engine) as s:
        s.add_all(
            [
                Asset(asset_id="AST-A-1", name="A-1", manufacturer="ABB", substation_id=1),
                Asset(asset_id="AST-A-2", name="A-2", manufacturer="GE", substation_id=1),
                Asset(asset_id="AST-B-1", name="B-1", manufacturer="ABB", substation_id=2),
                Asset(asset_id="AST-B-2", name="B-2", manufacturer="GE", substation_id=2),
            ]
        )
        s.commit()

    def get_db():
        with Session(engine) as db:
            yield db

    app = FastAPI()
    app.add_middleware(TenantGuardMiddleware)
    register_tenant_handlers(app)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/auth/login")
    def login_stub():
        return {"ok": True}

    @app.get("/assets")
    def list_assets(scope=Depends(get_tenant_scope), db=Depends(get_db)):
        stmt = apply_tenant_filter(select(Asset), Asset, scope)
        return [
            {"id": a.id, "name": a.name, "substation_id": a.substation_id}
            for a in db.scalars(stmt).all()
        ]

    @app.get("/assets/{asset_id}")
    def get_asset(asset_id: int, scope=Depends(get_tenant_scope), db=Depends(get_db)):
        stmt = apply_tenant_filter(
            select(Asset).where(Asset.id == asset_id), Asset, scope
        )
        row = db.scalars(stmt).first()
        if row is None:
            # 404 مش 403: منكشفش إن الأصل موجود عند محطة تانية
            raise HTTPException(status_code=404, detail="Asset not found")
        return {"id": row.id, "name": row.name, "substation_id": row.substation_id}

    @app.get("/substations/{substation_id}/assets")
    def by_substation(
        substation_id: int, scope=Depends(get_tenant_scope), db=Depends(get_db)
    ):
        stmt = apply_tenant_filter(select(Asset), Asset, scope)
        return [a.name for a in db.scalars(stmt).all()]

    @app.post("/assets", status_code=201)
    def create_asset(
        body: dict = Body(...), scope=Depends(get_tenant_scope), db=Depends(get_db)
    ):
        try:
            payload = ScopedAssetCreate.for_scope(body, scope)
        except ValidationError:
            raise HTTPException(status_code=422, detail="Invalid asset payload")
        payload = payload.bind_substation(scope)
        row = Asset(
            asset_id=payload.asset_id,
            name=payload.name,
            manufacturer=payload.manufacturer,
            substation_id=payload.substation_id,
        )
        db.add(row)
        db.commit()
        return {"id": row.id, "substation_id": row.substation_id}

    return TestClient(app)


def make_token(
    substation_id=1,
    role="Technician",
    expires_in=300,
    token_type="access",
    secret=SECRET_KEY,
):
    now = datetime.now(timezone.utc)
    claims = {
        "sub": "user@gridguard.io",
        "exp": now + timedelta(seconds=expires_in),
        "iat": now,
        "type": token_type,
    }
    if substation_id is not None:
        claims["substation_id"] = substation_id
    if role is not None:
        claims["role"] = role
    return jwt.encode(claims, secret, algorithm=ALGORITHM)


def auth(token):
    return {"Authorization": f"Bearer {token}"}


# ---------- عزل القراءة ----------

def test_technician_sees_only_own_substation_assets(client):
    r = client.get("/assets", headers=auth(make_token(1)))
    assert r.status_code == 200
    assert len(r.json()) == 2
    assert {a["substation_id"] for a in r.json()} == {1}


def test_same_substation_query_param_allowed(client):
    r = client.get("/assets", params={"substation_id": 1}, headers=auth(make_token(1)))
    assert r.status_code == 200


def test_tampered_query_param_returns_403(client):
    r = client.get("/assets", params={"substation_id": 2}, headers=auth(make_token(1)))
    assert r.status_code == 403


def test_duplicate_query_param_cannot_hide_foreign_id(client):
    r = client.get("/assets?substation_id=1&substation_id=2", headers=auth(make_token(1)))
    assert r.status_code == 403


def test_lookalike_arabic_digit_rejected(client):
    r = client.get("/assets", params={"substation_id": "١"}, headers=auth(make_token(1)))
    assert r.status_code == 403


def test_non_numeric_substation_id_rejected(client):
    r = client.get("/assets", params={"substation_id": "abc"}, headers=auth(make_token(1)))
    assert r.status_code == 403


def test_tampered_path_returns_403(client):
    r = client.get("/substations/2/assets", headers=auth(make_token(1)))
    assert r.status_code == 403


def test_own_path_allowed(client):
    r = client.get("/substations/1/assets", headers=auth(make_token(1)))
    assert r.status_code == 200
    assert r.json() == ["A-1", "A-2"]


def test_cross_tenant_object_lookup_returns_404(client):
    token = make_token(1)
    assert client.get("/assets/1", headers=auth(token)).status_code == 200
    assert client.get("/assets/3", headers=auth(token)).status_code == 404


# ---------- عزل الكتابة ----------

def test_post_binds_asset_to_token_substation(client):
    r = client.post("/assets", json=valid_asset(), headers=auth(make_token(1)))
    assert r.status_code == 201
    assert r.json()["substation_id"] == 1


def test_post_with_own_substation_id_allowed(client):
    r = client.post(
        "/assets", json=valid_asset(substation_id=1), headers=auth(make_token(1))
    )
    assert r.status_code == 201


def test_post_with_foreign_substation_returns_403_and_creates_nothing(client):
    r = client.post(
        "/assets", json=valid_asset(substation_id=2), headers=auth(make_token(1))
    )
    assert r.status_code == 403
    admin_view = client.get("/assets", headers=auth(make_token(None, role="Admin"))).json()
    assert len(admin_view) == 4


def test_post_with_invalid_payload_returns_422(client):
    r = client.post("/assets", json={"name": "x"}, headers=auth(make_token(1)))
    assert r.status_code == 422


# ---------- الأدمن (رؤية كل المحطات زي الكود الحالي) ----------

def test_admin_sees_all_assets(client):
    r = client.get("/assets", headers=auth(make_token(None, role="Admin")))
    assert r.status_code == 200
    assert len(r.json()) == 4


def test_admin_can_query_any_substation(client):
    r = client.get(
        "/assets",
        params={"substation_id": 2},
        headers=auth(make_token(None, role="Admin")),
    )
    assert r.status_code == 200


def test_admin_post_without_substation_is_rejected(client):
    r = client.post(
        "/assets", json=valid_asset(), headers=auth(make_token(None, role="Admin"))
    )
    assert r.status_code == 403


def test_admin_post_to_chosen_substation(client):
    r = client.post(
        "/assets",
        json=valid_asset(substation_id=2),
        headers=auth(make_token(None, role="Admin")),
    )
    assert r.status_code == 201
    assert r.json()["substation_id"] == 2


# ---------- مستخدم من غير محطة (fail closed) ----------

def test_technician_without_substation_claim_is_denied(client):
    r = client.get("/assets", headers=auth(make_token(None, role="Technician")))
    assert r.status_code == 403


def test_token_issued_by_login_today_has_no_substation_claim(client):
    # نفس بيانات التوكن اللي routes/auth.py بتصدرها حالياً: مفيهاش substation_id
    token = create_access_token(
        {"sub": "tech@gridguard.io", "user_id": 7, "role": "Technician"}
    )
    r = client.get("/assets", headers=auth(token))
    assert r.status_code == 403


def test_real_auth_helper_admin_token_is_accepted(client):
    token = create_access_token(
        {"sub": "admin@gridguard.io", "user_id": 1, "role": "Admin"}
    )
    assert client.get("/assets", headers=auth(token)).status_code == 200


# ---------- المصادقة (401) ----------

def test_missing_token_returns_401(client):
    assert client.get("/assets").status_code == 401


def test_non_bearer_scheme_returns_401(client):
    r = client.get("/assets", headers={"Authorization": "Basic abc"})
    assert r.status_code == 401


def test_wrong_secret_returns_401(client):
    bad = make_token(1, secret="another-secret-key-with-32-chars-min!!")
    assert client.get("/assets", headers=auth(bad)).status_code == 401


def test_expired_token_returns_401(client):
    assert client.get("/assets", headers=auth(make_token(1, expires_in=-10))).status_code == 401


def test_missing_role_claim_returns_401(client):
    assert client.get("/assets", headers=auth(make_token(1, role=None))).status_code == 401


def test_alg_none_token_returns_401(client):
    def b64(d):
        return base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()

    payload = {
        "sub": "x@y.z",
        "substation_id": 1,
        "role": "Technician",
        "type": "access",
        "exp": int(time.time()) + 300,
    }
    forged = f"{b64({'alg': 'none', 'typ': 'JWT'})}.{b64(payload)}."
    assert client.get("/assets", headers=auth(forged)).status_code == 401


def test_invalid_substation_claim_returns_401(client):
    assert client.get("/assets", headers=auth(make_token(0))).status_code == 401


def test_refresh_token_is_rejected(client):
    refresh = create_refresh_token(
        {"sub": "x@y.z", "role": "Technician", "substation_id": 1}
    )
    assert client.get("/assets", headers=auth(refresh)).status_code == 401


def test_login_path_is_public(client):
    assert client.post("/auth/login").status_code == 200


def test_health_is_public(client):
    assert client.get("/health").status_code == 200


# ---------- اختبارات الدوال مباشرة ----------

def test_apply_tenant_filter_refuses_model_without_substation_column():
    scope = TenantScope(substation_id=1, role="Technician")
    with pytest.raises(RuntimeError):
        apply_tenant_filter(select(Asset), object, scope)


def test_apply_tenant_filter_denies_user_without_substation():
    scope = TenantScope(role="Technician")
    with pytest.raises(TenantAccessDenied):
        apply_tenant_filter(select(Asset), Asset, scope)


def test_scoped_asset_create_fails_closed_without_scope_context():
    with pytest.raises(TenantAccessDenied):
        ScopedAssetCreate.model_validate(valid_asset(substation_id=1))


# ---------- الأداء: أقل من 5 ميلي ثانية ----------

def test_guard_check_takes_under_5ms():
    token = make_token(1)
    runs = 500
    start = time.perf_counter()
    for _ in range(runs):
        scope = resolve_scope(token, SECRET_KEY)
        enforce_scope(
            scope, requested_substation_ids([("substation_id", "1")], "/assets")
        )
    avg_ms = (time.perf_counter() - start) * 1000 / runs
    print(f"average guard check: {avg_ms:.3f} ms")
    assert avg_ms < 5
    