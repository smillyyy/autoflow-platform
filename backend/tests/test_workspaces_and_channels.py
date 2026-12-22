from pathlib import Path

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient

from alembic import command
from app.core.config import Settings, get_settings
from app.core.database import create_db_engine, create_session_factory, get_db
from app.core.rate_limit import auth_rate_limiter
from app.main import app
from app.modules.identity.service import request_email_verification
from app.modules.workspaces.service import create_invitation


@pytest.fixture()
def api_ctx(tmp_path: Path):
    auth_rate_limiter.reset()
    db_file = tmp_path / "test_stage_b.db"
    db_url = f"sqlite:///{db_file}"

    alembic_cfg = Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")

    engine = create_db_engine(db_url)
    session_factory = create_session_factory(engine)
    test_settings = Settings(
        app_env="test",
        database_url=db_url,
        jwt_secret_key="test-jwt-secret-key-at-least-32-characters",
        auth_rate_limit_max_attempts=100,
        auth_rate_limit_window_seconds=60,
    )

    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    def override_get_settings() -> Settings:
        return test_settings

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_get_settings

    try:
        with TestClient(app) as client:
            yield client, session_factory, test_settings
    finally:
        app.dependency_overrides.clear()
        auth_rate_limiter.reset()
        engine.dispose()


def _create_verified_user_headers(
    client: TestClient,
    session_factory,
    settings: Settings,
    *,
    email: str,
    full_name: str,
) -> tuple[dict[str, str], str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": full_name,
            "password": "StrongPassword123!",
        },
    )
    assert reg.status_code == 201
    user_id = reg.json()["id"]

    with session_factory() as db:
        token = request_email_verification(db, email, settings)
        assert token is not None
    assert (
        client.post("/api/v1/auth/verify-email", json={"token": token}).status_code
        == 200
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}, user_id


def test_workspace_isolation_and_rbac(api_ctx):
    client, session_factory, settings = api_ctx
    alice_headers, alice_id = _create_verified_user_headers(
        client, session_factory, settings, email="alice@example.com", full_name="Alice"
    )
    bob_headers, bob_id = _create_verified_user_headers(
        client, session_factory, settings, email="bob@example.com", full_name="Bob"
    )
    carol_headers, _ = _create_verified_user_headers(
        client, session_factory, settings, email="carol@example.com", full_name="Carol"
    )

    ws_a = client.post(
        "/api/v1/workspaces",
        headers=alice_headers,
        json={"name": "Alice Studio", "slug": "alice-studio"},
    )
    assert ws_a.status_code == 201
    ws_a_id = ws_a.json()["id"]

    ws_b = client.post(
        "/api/v1/workspaces",
        headers=bob_headers,
        json={"name": "Bob Studio", "slug": "bob-studio"},
    )
    assert ws_b.status_code == 201
    ws_b_id = ws_b.json()["id"]

    # Bob cannot see or touch Alice's workspace
    assert (
        client.get(f"/api/v1/workspaces/{ws_a_id}", headers=bob_headers).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/v1/workspaces/{ws_a_id}/channels", headers=bob_headers
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/v1/workspaces/{ws_a_id}/audit-logs", headers=bob_headers
        ).status_code
        == 404
    )

    # Alice creates a brand in Workspace A; Bob cannot link it into Workspace B
    brand_a = client.post(
        f"/api/v1/workspaces/{ws_a_id}/brands",
        headers=alice_headers,
        json={"name": "Alice Brand", "slug": "alice-brand"},
    )
    assert brand_a.status_code == 201
    cross_channel = client.post(
        f"/api/v1/workspaces/{ws_b_id}/channels",
        headers=bob_headers,
        json={
            "name": "Cross Leak",
            "slug": "cross-leak",
            "brand_id": brand_a.json()["id"],
        },
    )
    assert cross_channel.status_code == 404

    # Alice cannot demote herself as the sole owner
    demote_self = client.patch(
        f"/api/v1/workspaces/{ws_a_id}/members/{alice_id}",
        headers=alice_headers,
        json={"role": "admin"},
    )
    assert demote_self.status_code == 403

    # Invite Carol as operator; Bob (wrong email) cannot accept Carol's token
    with session_factory() as db:
        from app.modules.workspaces.schemas import WorkspaceInvitationCreateRequest
        from app.modules.workspaces.service import get_active_membership

        resolved = get_active_membership(db, workspace_id=ws_a_id, user_id=alice_id)
        assert resolved is not None
        _, alice_membership = resolved
        _, raw_invite = create_invitation(
            db,
            workspace_id=ws_a_id,
            actor_membership=alice_membership,
            payload=WorkspaceInvitationCreateRequest(
                email="carol@example.com", role="operator"
            ),
        )

    assert (
        client.post(
            "/api/v1/workspaces/invitations/accept",
            headers=bob_headers,
            json={"token": raw_invite},
        ).status_code
        == 400
    )

    # Wait: the invitation was atomically marked accepted_at? Let's verify Carol gets
    # a fresh valid invite after Bob's mismatched attempt rolled back!
    accept_carol = client.post(
        "/api/v1/workspaces/invitations/accept",
        headers=carol_headers,
        json={"token": raw_invite},
    )
    assert accept_carol.status_code == 200
    assert accept_carol.json()["role"] == "operator"

    # Operator Carol can view channels, but cannot create channels or read audit logs
    assert (
        client.post(
            f"/api/v1/workspaces/{ws_a_id}/channels",
            headers=carol_headers,
            json={"name": "Blocked Channel", "slug": "blocked-ch"},
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/v1/workspaces/{ws_a_id}/audit-logs",
            headers=carol_headers,
        ).status_code
        == 403
    )

    # Alice can view audit logs
    logs = client.get(
        f"/api/v1/workspaces/{ws_a_id}/audit-logs",
        headers=alice_headers,
    )
    assert logs.status_code == 200
    actions = {entry["action"] for entry in logs.json()}
    assert "workspace.created" in actions
    assert "workspace.invitation_accepted" in actions


def test_independent_channel_profiles_inheritance_versioning_and_rollback(api_ctx):
    client, session_factory, settings = api_ctx
    headers, _ = _create_verified_user_headers(
        client, session_factory, settings, email="owner@example.com", full_name="Owner"
    )

    ws = client.post(
        "/api/v1/workspaces",
        headers=headers,
        json={"name": "Factory WS", "slug": "factory-ws"},
    ).json()
    ws_id = ws["id"]

    # Workspace default sets language & timezone
    ws_settings = client.patch(
        f"/api/v1/workspaces/{ws_id}/settings",
        headers=headers,
        json={
            "profile_defaults": {
                "identity": {"language": "en", "region": "US"},
                "publishing": {"timezone": "Asia/Karachi"},
            }
        },
    )
    assert ws_settings.status_code == 200

    # Brand sets typography
    brand = client.post(
        f"/api/v1/workspaces/{ws_id}/brands",
        headers=headers,
        json={
            "name": "Storyverse",
            "slug": "storyverse",
            "defaults": {"visual": {"typography": "Space Grotesk"}},
        },
    ).json()

    # Channel A: Roblox 3D Shorts
    ch_roblox = client.post(
        f"/api/v1/workspaces/{ws_id}/channels",
        headers=headers,
        json={
            "name": "Roblox Town Stories",
            "slug": "roblox-town",
            "niche": "roblox_storytelling",
            "brand_id": brand["id"],
            "initial_profile": {
                "visual": {
                    "aspect_ratio": "9:16",
                    "resolution": "1080x1920",
                    "fps": 60,
                },
                "production": {"renderer": "blender", "scene_style": "roblox_3d"},
            },
        },
    )
    assert ch_roblox.status_code == 201
    ch_roblox_id = ch_roblox.json()["id"]

    # Channel B: History Documentary (completely independent in the same workspace)
    ch_history = client.post(
        f"/api/v1/workspaces/{ws_id}/channels",
        headers=headers,
        json={
            "name": "Hidden History",
            "slug": "hidden-history",
            "niche": "history_documentary",
            "initial_profile": {
                "visual": {
                    "aspect_ratio": "16:9",
                    "resolution": "1920x1080",
                    "fps": 24,
                },
                "production": {"renderer": "ffmpeg", "scene_style": "archival_maps"},
                "editorial": {"target_duration_seconds": 600},
            },
        },
    )
    assert ch_history.status_code == 201
    ch_history_id = ch_history.json()["id"]

    # Verify deterministic inheritance on Channel A (platform -> ws -> brand -> channel)
    resolved_a = client.get(
        f"/api/v1/workspaces/{ws_id}/channels/{ch_roblox_id}/resolved-profile",
        headers=headers,
    ).json()
    assert resolved_a["active_profile_version"] == 1
    assert resolved_a["resolved"]["publishing"]["timezone"] == "Asia/Karachi"
    assert resolved_a["resolved"]["visual"]["typography"] == "Space Grotesk"
    assert resolved_a["resolved"]["visual"]["aspect_ratio"] == "9:16"
    assert resolved_a["resolved"]["production"]["renderer"] == "blender"
    assert resolved_a["resolved"]["production"]["max_concurrency"] == 1
    assert resolved_a["resolved"]["autonomy"]["max_cost_usd"] == 0.0

    # Channel B retains its own documentary configuration
    resolved_b = client.get(
        f"/api/v1/workspaces/{ws_id}/channels/{ch_history_id}/resolved-profile",
        headers=headers,
    ).json()
    assert resolved_b["resolved"]["visual"]["aspect_ratio"] == "16:9"
    assert resolved_b["resolved"]["production"]["renderer"] == "ffmpeg"
    assert resolved_b["resolved"]["editorial"]["target_duration_seconds"] == 600

    # Project 1 created on Channel A under v1 with project-level override
    proj_1 = client.post(
        f"/api/v1/workspaces/{ws_id}/channels/{ch_roblox_id}/projects",
        headers=headers,
        json={
            "title": "Lost Dog Episode",
            "slug": "lost-dog-ep",
            "raw_idea": "Dog gets lost in Roblox Town",
            "overrides": {"editorial": {"target_duration_seconds": 45}},
        },
    )
    assert proj_1.status_code == 201
    proj_1_data = proj_1.json()
    assert proj_1_data["pinned_profile_version"] == 1
    assert proj_1_data["resolved_snapshot_json"]["production"]["renderer"] == "blender"
    assert (
        proj_1_data["resolved_snapshot_json"]["editorial"]["target_duration_seconds"]
        == 45
    )

    # Publish Channel A profile v2 switching renderer to remotion
    v2 = client.post(
        f"/api/v1/workspaces/{ws_id}/channels/{ch_roblox_id}/profiles",
        headers=headers,
        json={
            "change_summary": "Switch to Remotion composition",
            "activate": True,
            "profile": {
                "visual": {
                    "aspect_ratio": "9:16",
                    "resolution": "1080x1920",
                    "fps": 30,
                },
                "production": {"renderer": "remotion", "scene_style": "roblox_ui"},
            },
        },
    )
    assert v2.status_code == 201
    assert v2.json()["version"] == 2

    # Existing Project 1 MUST still retain its pinned v1 snapshot (blender)
    proj_1_after = client.get(
        f"/api/v1/workspaces/{ws_id}/projects/{proj_1_data['id']}",
        headers=headers,
    ).json()
    assert proj_1_after["pinned_profile_version"] == 1
    assert proj_1_after["resolved_snapshot_json"]["production"]["renderer"] == "blender"

    # New Project 2 picks up v2 (remotion)
    proj_2 = client.post(
        f"/api/v1/workspaces/{ws_id}/channels/{ch_roblox_id}/projects",
        headers=headers,
        json={"title": "Remotion Ep", "slug": "remotion-ep"},
    ).json()
    assert proj_2["pinned_profile_version"] == 2
    assert proj_2["resolved_snapshot_json"]["production"]["renderer"] == "remotion"

    # Roll back Channel A to v1
    rollback = client.post(
        f"/api/v1/workspaces/{ws_id}/channels/{ch_roblox_id}/profiles/1/activate",
        headers=headers,
    )
    assert rollback.status_code == 200
    assert (
        client.get(
            f"/api/v1/workspaces/{ws_id}/channels/{ch_roblox_id}/resolved-profile",
            headers=headers,
        ).json()["active_profile_version"]
        == 1
    )


def test_profile_rejects_embedded_secrets_and_invalid_fields(api_ctx):
    client, session_factory, settings = api_ctx
    headers, _ = _create_verified_user_headers(
        client, session_factory, settings, email="sec@example.com", full_name="Sec"
    )
    ws_id = client.post(
        "/api/v1/workspaces",
        headers=headers,
        json={"name": "Sec WS", "slug": "sec-ws"},
    ).json()["id"]

    # Reject secret-like keys in workspace settings
    bad_ws = client.patch(
        f"/api/v1/workspaces/{ws_id}/settings",
        headers=headers,
        json={"profile_defaults": {"api_key": "should-never-store-here"}},
    )
    assert bad_ws.status_code == 422

    # Reject secret-like keys or unknown fields in channel profile
    bad_ch = client.post(
        f"/api/v1/workspaces/{ws_id}/channels",
        headers=headers,
        json={
            "name": "Bad Channel",
            "slug": "bad-ch",
            "initial_profile": {"publishing": {"oauth_token": "leak"}},
        },
    )
    assert bad_ch.status_code == 422
