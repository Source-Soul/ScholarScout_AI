"""Phase 2 tests: Alembic migrations, portable models, backup export, JWT auth, RBAC, isolation.

Uses an isolated temporary SQLite database to verify schema, auth, and user isolation
without fabricating a live Supabase connection.
"""

import json
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from app.core.config import Settings, get_settings
from app.core.security import SlidingWindowRateLimiter
from app.db.models import Scholarship, ScholarshipEmbedding, UserProfile
from app.db.session import get_db, normalize_database_url, reset_db_cache
from app.main import app

TEST_JWT_SECRET = "test-only-hs256-secret-key-at-least-32-bytes-long"


def _make_token(sub: uuid.UUID, email: str, expired: bool = False, secret: str = TEST_JWT_SECRET) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(sub),
        "email": email,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=-5 if expired else 30)).timestamp()),
    }
    return jwt.encode(payload, secret, algorithm="HS256")


@pytest.fixture()
def isolated_env(tmp_path: Path):
    db_file = tmp_path / "phase2_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parent.parent
    alembic_cfg = Config(str(backend_dir / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(backend_dir / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")

    engine = create_engine(db_url, connect_args={"check_same_thread": False}, future=True)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    test_settings = Settings(
        database_url=db_url,
        supabase_jwt_secret=TEST_JWT_SECRET,
        supabase_url="https://example.supabase.co",
    )

    def override_get_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = lambda: test_settings

    yield {
        "client": TestClient(app),
        "engine": engine,
        "SessionLocal": SessionLocal,
        "alembic_cfg": alembic_cfg,
        "tmp_path": tmp_path,
        "db_url": db_url,
    }

    app.dependency_overrides.clear()
    engine.dispose()
    reset_db_cache()


def test_normalize_database_url_uses_psycopg_v3() -> None:
    assert normalize_database_url("postgres://u:p@h:5432/db").startswith("postgresql+psycopg://")
    assert normalize_database_url("postgresql://u:p@h:5432/db").startswith("postgresql+psycopg://")
    assert normalize_database_url("sqlite:///./local.db") == "sqlite:///./local.db"


def test_alembic_migration_creates_all_tables_and_downgrades(isolated_env) -> None:
    inspector = inspect(isolated_env["engine"])
    tables = set(inspector.get_table_names())
    expected = {
        "user_profiles",
        "scholarship_sources",
        "scholarships",
        "eligibility_requirements",
        "application_deadlines",
        "verification_history",
        "saved_scholarships",
        "application_tracking",
        "scholarship_embeddings",
        "job_run_logs",
    }
    assert expected.issubset(tables)

    command.downgrade(isolated_env["alembic_cfg"], "base")
    inspector_after = inspect(isolated_env["engine"])
    assert "scholarships" not in set(inspector_after.get_table_names())


def test_portable_embedding_round_trip(isolated_env) -> None:
    SessionLocal = isolated_env["SessionLocal"]
    with SessionLocal() as db:
        s = Scholarship(
            slug="test-scholarship-vec",
            title="Test Scholarship",
            provider="Test University",
            official_source_url="https://university.edu/scholarship",
            degree_levels=["Master"],
            fields_of_study=["CS"],
            missing_information=["deadline"],
        )
        db.add(s)
        db.flush()
        vec = [0.01 * i for i in range(4)] + [0.0] * 380
        emb = ScholarshipEmbedding(
            scholarship_id=s.id,
            chunk_index=0,
            chunk_text="Test text",
            embedding=vec,
        )
        db.add(emb)
        db.commit()

        loaded = db.get(ScholarshipEmbedding, emb.id)
        assert loaded is not None
        assert len(loaded.embedding) == 384
        assert abs(loaded.embedding[2] - 0.02) < 1e-6


def test_auth_rejects_missing_expired_and_invalid_tokens(isolated_env) -> None:
    client = isolated_env["client"]
    user_id = uuid.uuid4()

    assert client.get("/api/v1/profile/me").status_code == 401

    expired_token = _make_token(user_id, "exp@example.com", expired=True)
    res_exp = client.get("/api/v1/profile/me", headers={"Authorization": f"Bearer {expired_token}"})
    assert res_exp.status_code == 401

    bad_sig_token = _make_token(user_id, "bad@example.com", secret="wrong-secret-key-not-matching-123456")
    res_bad = client.get("/api/v1/profile/me", headers={"Authorization": f"Bearer {bad_sig_token}"})
    assert res_bad.status_code == 401


def test_profile_update_prevents_role_escalation(isolated_env) -> None:
    client = isolated_env["client"]
    user_id = uuid.uuid4()
    token = _make_token(user_id, "student@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    res_get = client.get("/api/v1/profile/me", headers=headers)
    assert res_get.status_code == 200
    assert res_get.json()["role"] == "user"

    res_patch = client.patch(
        "/api/v1/profile/me",
        headers=headers,
        json={"citizenship_country": "Bangladesh", "gpa": 3.8, "role": "admin"},
    )
    assert res_patch.status_code == 200
    body = res_patch.json()
    assert body["citizenship_country"] == "Bangladesh"
    assert body["gpa"] == 3.8
    assert body["role"] == "user"  # role MUST remain user


def test_saved_and_applications_isolate_users(isolated_env) -> None:
    client = isolated_env["client"]
    SessionLocal = isolated_env["SessionLocal"]

    with SessionLocal() as db:
        s = Scholarship(
            slug="official-fellowship",
            title="Official Fellowship",
            provider="Ministry of Education",
            official_source_url="https://gov.example/fellowship",
            degree_levels=["PhD"],
            fields_of_study=["Physics"],
            missing_information=[],
        )
        db.add(s)
        db.commit()
        scholarship_id = str(s.id)

    user_a = _make_token(uuid.uuid4(), "a@example.com")
    user_b = _make_token(uuid.uuid4(), "b@example.com")
    headers_a = {"Authorization": f"Bearer {user_a}"}
    headers_b = {"Authorization": f"Bearer {user_b}"}

    save_res = client.post(
        "/api/v1/saved", headers=headers_a, json={"scholarship_id": scholarship_id, "notes": "Top choice"}
    )
    assert save_res.status_code == 201

    assert len(client.get("/api/v1/saved", headers=headers_a).json()) == 1
    assert len(client.get("/api/v1/saved", headers=headers_b).json()) == 0
    assert client.delete(f"/api/v1/saved/{scholarship_id}", headers=headers_b).status_code == 404

    track_res = client.put(
        f"/api/v1/applications/{scholarship_id}",
        headers=headers_a,
        json={"stage": "preparing", "checklist": [{"item": "Transcript", "done": False}]},
    )
    assert track_res.status_code == 200
    assert len(client.get("/api/v1/applications", headers=headers_b).json()) == 0


def test_admin_endpoint_enforces_db_rbac(isolated_env) -> None:
    client = isolated_env["client"]
    SessionLocal = isolated_env["SessionLocal"]

    normal_id = uuid.uuid4()
    admin_id = uuid.uuid4()
    with SessionLocal() as db:
        db.add(UserProfile(id=admin_id, email="admin@example.com", role="admin", preferred_countries=[]))
        db.commit()

    normal_headers = {"Authorization": f"Bearer {_make_token(normal_id, 'user@example.com')}"}
    admin_headers = {"Authorization": f"Bearer {_make_token(admin_id, 'admin@example.com')}"}

    assert client.get("/api/v1/admin/db-summary", headers=normal_headers).status_code == 403
    res_admin = client.get("/api/v1/admin/db-summary", headers=admin_headers)
    assert res_admin.status_code == 200
    assert res_admin.json()["user_profiles"] == 2


def test_rate_limiter_enforces_window() -> None:
    limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=60)
    assert limiter.allow("ip-1") is True
    assert limiter.allow("ip-1") is True
    assert limiter.allow("ip-1") is False
    assert limiter.allow("ip-2") is True


def test_backup_export_writes_jsonl_and_manifest(isolated_env, monkeypatch) -> None:
    backend_dir = Path(__file__).resolve().parent.parent
    scripts_dir = backend_dir / "scripts"
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    import backup_db

    with isolated_env["SessionLocal"]() as db:
        db.add(
            Scholarship(
                slug="backup-test-sch",
                title="Backup Test Scholarship",
                provider="National Council",
                official_source_url="https://council.example/sch",
                degree_levels=[],
                fields_of_study=[],
                missing_information=[],
            )
        )
        db.commit()

    monkeypatch.setattr(backup_db, "get_session_factory", lambda: isolated_env["SessionLocal"])
    out_dir = backup_db.export_backup(output_root=isolated_env["tmp_path"] / "backups")
    manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["tables"]["scholarships"]["rows"] == 1
    assert len(manifest["tables"]["scholarships"]["sha256"]) == 64
