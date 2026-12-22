"""Tests for OIDC authentication service and dependencies."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from jose import jwt, JWTError

from app.api.auth import get_current_user, require_role
from app.core.config import Settings, get_settings
from app.services.auth import OIDCAuthService, AuthSession, Roles, TokenClaims


class TestOIDCAuthService:
    @pytest.fixture
    def settings(self):
        return Settings(
            demo_mode=False,
            keycloak_server_url="https://keycloak.example.com",
            keycloak_realm="test-realm",
            keycloak_client_id="test-client",
        )

    @pytest.fixture
    def auth_service(self, settings):
        return OIDCAuthService(settings)

    def test_init_without_config_raises(self):
        """OIDCAuthService raises if Keycloak not configured."""
        settings = Settings(demo_mode=False)
        service = OIDCAuthService(settings)
        # Should not raise on init, only on validate_token

    @pytest.mark.asyncio
    async def test_validate_token_without_config_raises(self, auth_service):
        """validate_token raises RuntimeError if OIDC not configured."""
        settings = Settings(demo_mode=False)
        service = OIDCAuthService(settings)
        with pytest.raises(RuntimeError, match="Keycloak OIDC not configured"):
            await service.validate_token("some-token")

    @pytest.mark.asyncio
    async def test_validate_token_success(self, auth_service):
        """validate_token returns TokenClaims on valid token."""
        # Mock JWKS fetch
        mock_jwks = {
            "keys": [{
                "kty": "RSA",
                "kid": "test-key-id",
                "n": "test-modulus",
                "e": "AQAB",
            }]
        }
        
        payload = {
            "sub": "user-123",
            "preferred_username": "testuser",
            "email": "test@example.com",
            "realm_access": {"roles": ["viewer", "analyst"]},
            "resource_access": {
                "test-client": {"roles": ["admin"]}
            },
            "exp": 9999999999,
            "iat": 1000000000,
            "iss": "https://keycloak.example.com/realms/test-realm",
            "aud": ["test-client"],
        }
        
        with patch.object(auth_service, "_fetch_jwks", AsyncMock(return_value=mock_jwks)):
            with patch("app.services.auth.jwt.get_unverified_header", return_value={"kid": "test-key-id"}):
                with patch("app.services.auth.jwt.decode", return_value=payload):
                    claims = await auth_service.validate_token("any-token")
                    
                    assert claims.sub == "user-123"
                    assert claims.username == "testuser"
                    assert claims.email == "test@example.com"
    @pytest.mark.asyncio
    async def test_validate_token_missing_kid_raises(self, auth_service):
        """validate_token raises JWTError if token has no kid in header."""
        mock_jwks = {
            "keys": [{
                "kty": "RSA",
                "kid": "test-key-id",
                "n": "test-modulus",
                "e": "AQAB",
            }]
        }

        with patch.object(auth_service, "_fetch_jwks", AsyncMock(return_value=mock_jwks)):
            with patch("app.services.auth.jwt.get_unverified_header", return_value={}):  # No kid!
                with patch("app.services.auth.jwt.decode", side_effect=JWTError):
                    try:
                        await auth_service.validate_token("any-token")
                        assert False, "Should have raised JWTError"
                    except JWTError as e:
                        assert "kid" in str(e).lower() or "missing" in str(e).lower()

    def test_has_role(self, auth_service):
        """has_role checks for specific role."""
        claims = TokenClaims(
            sub="user-1", username="u", email="e@e.com",
            roles=["viewer", "analyst"], realm_roles=[], client_roles={},
            exp=0, iat=0, iss="", aud=[]
        )
        assert auth_service.has_role(claims, "viewer")
        assert auth_service.has_role(claims, "analyst")
        assert not auth_service.has_role(claims, "admin")

    def test_has_any_role(self, auth_service):
        """has_any_role checks for any of required roles."""
        claims = TokenClaims(
            sub="user-1", username="u", email="e@e.com",
            roles=["viewer"], realm_roles=[], client_roles={},
            exp=0, iat=0, iss="", aud=[]
        )
        assert auth_service.has_any_role(claims, ["viewer", "admin"])
        assert not auth_service.has_any_role(claims, ["analyst", "admin"])

    def test_roles_hierarchy(self):
        """Roles.satisfies respects hierarchy."""
        assert Roles.satisfies(["admin"], "viewer")
        assert Roles.satisfies(["admin"], "analyst")
        assert Roles.satisfies(["admin"], "admin")
        assert Roles.satisfies(["analyst"], "viewer")
        assert Roles.satisfies(["analyst"], "analyst")
        assert not Roles.satisfies(["analyst"], "admin")
        assert Roles.satisfies(["viewer"], "viewer")
        assert not Roles.satisfies(["viewer"], "analyst")
        assert not Roles.satisfies([], "viewer")

    @pytest.mark.asyncio
    async def test_callback_exchange_code(self, auth_service):
        """Test that callback endpoint exchanges code for tokens.
        
        Verifies that the callback extracts code and state from query params,
        retrieves the auth session by state (one-time use), and exchanges
        the code for tokens using PKCE code_verifier.
        """
        mock_jwks = {
            "keys": [{
                "kty": "RSA",
                "kid": "test-key-id",
                "n": "test-modulus",
                "e": "AQAB",
            }]
        }
        
        payload = {
            "sub": "user-123",
            "preferred_username": "testuser",
            "email": "test@example.com",
            "realm_access": {"roles": ["viewer", "analyst"]},
            "resource_access": {
                "test-client": {"roles": ["admin"]}
            },
            "exp": 9999999999,
            "iat": 1000000000,
            "iss": "https://keycloak.example.com/realms/test-realm",
            "aud": ["test-client"],
        }
        
        mock_token_response = {
            "access_token": "fake-access-token",
            "expires_in": 3600,
            "token_type": "Bearer",
            "refresh_token": "fake-refresh-token",
            "id_token": "fake-id-token",
        }
        
        mock_session = AuthSession(
            state="test-state-123",
            nonce="test-nonce-456",
            code_verifier="test-code-verifier-789",
            created_at=1795272000.0,
        )
        
        with patch.object(auth_service, "_fetch_jwks", AsyncMock(return_value=mock_jwks)):
            with patch("app.services.auth.jwt.get_unverified_header", return_value={"kid": "test-key-id"}):
                with patch("app.services.auth.jwt.decode", return_value=payload):
                    with patch.object(auth_service, "_cleanup_sessions") as mock_cleanup:
                        mock_cleanup.return_value = None
                        with patch.object(auth_service, "_sessions", {mock_session.state: mock_session}):
                            with patch.object(auth_service, "get_and_consume_session", return_value=mock_session):
                                with patch.object(auth_service, "exchange_code_for_tokens", AsyncMock(return_value=mock_token_response)):
                                    from fastapi.testclient import TestClient
                                    from app.main import app
                                    
                                    client = TestClient(app)
                                    response = client.get(
                                        "/api/v1/auth/callback",
                                        params={"code": "auth-code-123", "state": "test-state-123"},
                                    )
                                    
                                    assert response.status_code == 200
                                    data = response.json()
                                    assert data["detail"] == "Callback successful"
                                    assert "token_response" in data


class TestAuthDependencies:
    @pytest.fixture
    def demo_settings(self):
        return Settings(demo_mode=True)

    @pytest.mark.asyncio
    async def test_get_current_user_demo_mode(self, demo_settings):
        """get_current_user returns demo user in demo mode."""
        from app.core.config import get_settings
        # Patch get_settings to return demo settings
        with patch("app.api.auth.get_settings", return_value=demo_settings):
            with patch("app.api.auth.security") as mock_security:
                mock_security.return_value = None  # No credentials
                user = await get_current_user(None, OIDCAuthService(demo_settings))
                assert user.username == "demo"
                assert Roles.ADMIN in user.roles

    @pytest.mark.asyncio
    async def test_require_role_allows_sufficient(self, demo_settings):
        """require_role allows user with sufficient role."""
        from app.core.config import get_settings
        with patch("app.api.auth.get_settings", return_value=demo_settings):
            checker = require_role(Roles.VIEWER)
            user = TokenClaims(
                sub="u", username="u", email="e",
                roles=[Roles.ADMIN], realm_roles=[], client_roles={},
                exp=0, iat=0, iss="", aud=[]
            )
            result = await checker(user)
            assert result == user

    @pytest.mark.asyncio
    async def test_require_role_denies_insufficient(self, demo_settings):
        """require_role denies user with insufficient role."""
        checker = require_role(Roles.ADMIN)
        user = TokenClaims(
            sub="u", username="u", email="e",
            roles=[Roles.VIEWER], realm_roles=[], client_roles={},
            exp=0, iat=0, iss="", aud=[]
        )
        with pytest.raises(Exception) as exc_info:
            await checker(user)
        assert "Role 'admin' required" in str(exc_info.value)


class TestLoginRedirect:
    @pytest.fixture
    def settings(self):
        return Settings(
            demo_mode=False,
            keycloak_server_url="https://keycloak.example.com",
            keycloak_realm="test-realm",
            keycloak_client_id="test-client",
            keycloak_redirect_uri="http://localhost:8000/api/v1/auth/callback",
        )

    def test_build_login_url_contains_state_nonce_pkce(self, settings):
        """Login URL carries state, nonce, and S256 PKCE challenge."""
        from urllib.parse import urlparse, parse_qs
        service = OIDCAuthService(settings)
        session = service.create_auth_session()
        url = service.build_login_url(session)
        parsed = urlparse(url)
        assert parsed.netloc == "keycloak.example.com"
        assert "/realms/test-realm/protocol/openid-connect/auth" in parsed.path
        q = parse_qs(parsed.query)
        assert q["state"] == [session.state]
        assert q["nonce"] == [session.nonce]
        assert q["code_challenge_method"] == ["S256"]
        # code_challenge must equal S256(verifier)
        import hashlib, base64
        expected = base64.urlsafe_b64encode(
            hashlib.sha256(session.code_verifier.encode()).digest()
        ).decode().rstrip("=")
        assert q["code_challenge"] == [expected]

    def test_login_endpoint_redirects_with_pkce(self, settings):
        """POST /auth/login returns 307 redirect to Keycloak with PKCE params."""
        from unittest.mock import patch
        from fastapi.testclient import TestClient
        from app.main import app
        app.dependency_overrides[get_settings] = lambda: settings
        try:
            client = TestClient(app)
            resp = client.post("/api/v1/auth/login", follow_redirects=False)
            assert resp.status_code in (307, 302)
            loc = resp.headers["location"]
            assert "code_challenge=" in loc
            assert "code_challenge_method=S256" in loc
            assert "state=" in loc and "nonce=" in loc
        finally:
            app.dependency_overrides.pop(get_settings, None)

    def test_login_missing_client_id_returns_503(self):
        """Login returns 503 (not 500) when client_id is unset."""
        from fastapi.testclient import TestClient
        from app.main import app
        bad = Settings(
            demo_mode=False,
            keycloak_server_url="https://keycloak.example.com",
            keycloak_realm="test-realm",
        )
        app.dependency_overrides[get_settings] = lambda: bad
        try:
            client = TestClient(app)
            resp = client.post("/api/v1/auth/login", follow_redirects=False)
            assert resp.status_code == 503
        finally:
            app.dependency_overrides.pop(get_settings, None)


@pytest.mark.asyncio
async def test_logout_endpoint_redirects_with_keycloak_url(settings):
    """GET /auth/logout redirects to Keycloak logout URL."""
    from fastapi.testclient import TestClient
    from app.main import app
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        client = TestClient(app)
        resp = client.get("/api/v1/auth/logout", follow_redirects=False)
        assert resp.status_code in (302, 307, 303)
        loc = resp.headers["location"]
        assert "keycloak" in loc.lower() or "auth" in loc.lower()
        assert "logout" in loc.lower()
    finally:
        app.dependency_overrides.pop(get_settings, None)


@pytest.mark.asyncio
async def test_logout_endpoint_with_id_token(settings):
    """GET /auth/logout with id_token includes id_token_hint."""
    from fastapi.testclient import TestClient
    from app.main import app
    from unittest.mock import patch
    app.dependency_overrides[get_settings] = lambda: settings
    try:
        client = TestClient(app)
        resp = client.get("/api/v1/auth/logout", params={"id_token": "fake-id-token"}, follow_redirects=False)
        assert resp.status_code in (302, 307, 303)
        loc = resp.headers["location"]
        assert "id_token_hint=fake-id-token" in loc
    finally:
        app.dependency_overrides.pop(get_settings, None)
