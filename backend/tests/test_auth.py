"""
Test suite for RestoFlow Authentication Service.

Tests cover:
- User registration
- Login/logout
- JWT token validation
- Password reset
- Role-based access control
- Multi-tenancy enforcement
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session


class TestAuthRegistration:
    """Test user registration functionality."""
    
    def test_register_customer_success(self, client: TestClient):
        """Test successful customer registration."""
        payload = {
            "email": "newcustomer@example.com",
            "password": "SecurePass123!",
            "first_name": "John",
            "last_name": "Doe",
            "role": "customer",
            "phone": "+1234567890"
        }
        
        response = client.post("/api/v1/auth/register", json=payload)
        
        assert response.status_code == 201
        data = response.json()
        assert "access_token" in data
        assert data["user"]["email"] == payload["email"]
        assert data["user"]["role"] == "customer"
    
    def test_register_duplicate_email(self, client: TestClient, test_user: dict):
        """Test registration with existing email fails."""
        payload = {
            "email": test_user["email"],  # Use existing email
            "password": "AnotherPass123!",
            "first_name": "Jane",
            "last_name": "Smith",
            "role": "customer"
        }
        
        response = client.post("/api/v1/auth/register", json=payload)
        
        assert response.status_code == 400
        assert "already registered" in response.json()["detail"].lower()
    
    def test_register_weak_password(self, client: TestClient):
        """Test registration with weak password fails."""
        payload = {
            "email": "weakpass@example.com",
            "password": "123",  # Too weak
            "first_name": "Test",
            "last_name": "User",
            "role": "customer"
        }
        
        response = client.post("/api/v1/auth/register", json=payload)
        
        assert response.status_code == 422  # Validation error
    
    def test_register_invalid_email(self, client: TestClient):
        """Test registration with invalid email format."""
        payload = {
            "email": "invalid-email",
            "password": "SecurePass123!",
            "first_name": "Test",
            "last_name": "User",
            "role": "customer"
        }
        
        response = client.post("/api/v1/auth/register", json=payload)
        
        assert response.status_code == 422  # Validation error
    
    def test_register_unauthorized_role(self, client: TestClient, auth_token: str):
        """Test that customers cannot register as admin."""
        payload = {
            "email": "fakeadmin@example.com",
            "password": "SecurePass123!",
            "first_name": "Fake",
            "last_name": "Admin",
            "role": "admin"  # Trying to register as admin
        }
        
        response = client.post("/api/v1/auth/register", json=payload)
        
        # Should either reject admin role or default to customer
        assert response.status_code in [201, 400]
        if response.status_code == 201:
            data = response.json()
            assert data["user"]["role"] != "admin"  # Should not be admin


class TestAuthLogin:
    """Test user login functionality."""
    
    def test_login_success(self, client: TestClient, test_user: dict):
        """Test successful login."""
        payload = {
            "email": test_user["email"],
            "password": test_user["password"]
        }
        
        response = client.post("/api/v1/auth/login", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
    
    def test_login_wrong_password(self, client: TestClient, test_user: dict):
        """Test login with wrong password."""
        payload = {
            "email": test_user["email"],
            "password": "WrongPassword123!"
        }
        
        response = client.post("/api/v1/auth/login", json=payload)
        
        assert response.status_code == 401
        assert "invalid credentials" in response.json()["detail"].lower()
    
    def test_login_nonexistent_user(self, client: TestClient):
        """Test login with non-existent user."""
        payload = {
            "email": "nonexistent@example.com",
            "password": "SomePassword123!"
        }
        
        response = client.post("/api/v1/auth/login", json=payload)
        
        assert response.status_code == 401
    
    def test_login_inactive_user(self, client: TestClient, db: Session):
        """Test login with inactive/suspended user."""
        # Create inactive user
        from models import User
        user = User(
            email="inactive@example.com",
            password_hash="hashed_password",
            is_active=False,
            tenant_id="test-tenant"
        )
        db.add(user)
        db.commit()
        
        payload = {
            "email": "inactive@example.com",
            "password": "SomePassword123!"
        }
        
        response = client.post("/api/v1/auth/login", json=payload)
        
        assert response.status_code == 403
        assert "inactive" in response.json()["detail"].lower()


class TestAuthToken:
    """Test JWT token functionality."""
    
    def test_token_contains_claims(self, client: TestClient, test_user: dict):
        """Test that JWT token contains required claims."""
        import jwt
        from jose import jwt as jose_jwt
        
        # Login to get token
        payload = {
            "email": test_user["email"],
            "password": test_user["password"]
        }
        response = client.post("/api/v1/auth/login", json=payload)
        token = response.json()["access_token"]
        
        # Decode token (you'll need to adjust based on your JWT library)
        try:
            decoded = jose_jwt.decode(token, options={"verify_signature": False})
            
            assert "sub" in decoded  # Subject (user ID)
            assert "exp" in decoded  # Expiration
            assert "role" in decoded  # User role
            assert "tenant_id" in decoded  # Multi-tenancy
            
        except Exception as e:
            pytest.fail(f"Failed to decode token: {str(e)}")
    
    def test_access_protected_endpoint_with_valid_token(
        self, client: TestClient, auth_token: str
    ):
        """Test accessing protected endpoint with valid token."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        response = client.get("/api/v1/users/me", headers=headers)
        
        assert response.status_code == 200
    
    def test_access_protected_endpoint_without_token(self, client: TestClient):
        """Test accessing protected endpoint without token."""
        response = client.get("/api/v1/users/me")
        
        assert response.status_code == 401
    
    def test_access_protected_endpoint_with_invalid_token(self, client: TestClient):
        """Test accessing protected endpoint with invalid token."""
        headers = {"Authorization": "Bearer invalid_token_here"}
        
        response = client.get("/api/v1/users/me", headers=headers)
        
        assert response.status_code == 401
    
    def test_tenant_isolation_via_token(
        self, client: TestClient, test_user: dict, auth_token: str
    ):
        """Test that users can only access their tenant's data."""
        headers = {"Authorization": f"Bearer auth_token}"}
        
        # Try to access another tenant's data (should fail)
        response = client.get(
            "/api/v1/restaurants/other-tenant-restaurant-id",
            headers=headers
        )
        
        # Should return 403 or 404 (not found in this tenant)
        assert response.status_code in [403, 404]


class TestAuthRoles:
    """Test role-based access control."""
    
    def test_admin_can_access_admin_endpoints(
        self, client: TestClient, admin_token: str
    ):
        """Test that admin role can access admin endpoints."""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = client.get("/api/v1/admin/dashboard", headers=headers)
        
        assert response.status_code == 200
    
    def test_customer_cannot_access_admin_endpoints(
        self, client: TestClient, auth_token: str
    ):
        """Test that customer role cannot access admin endpoints."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        response = client.get("/api/v1/admin/dashboard", headers=headers)
        
        assert response.status_code == 403
    
    def test_staff_can_access_kitchen_endpoint(
        self, client: TestClient, staff_token: str
    ):
        """Test that staff role can access kitchen endpoints."""
        headers = {"Authorization": f"Bearer {staff_token}"}
        
        response = client.get("/api/v1/kitchen/orders", headers=headers)
        
        assert response.status_code == 200
    
    def test_rider_can_access_delivery_endpoint(
        self, client: TestClient, rider_token: str
    ):
        """Test that rider role can access delivery endpoints."""
        headers = {"Authorization": f"Bearer {rider_token}"}
        
        response = client.get("/api/v1/deliveries/assigned", headers=headers)
        
        assert response.status_code == 200


class TestAuthPasswordReset:
    """Test password reset functionality."""
    
    def test_request_password_reset(self, client: TestClient, test_user: dict):
        """Test requesting password reset email."""
        payload = {"email": test_user["email"]}
        
        response = client.post("/api/v1/auth/password-reset/request", json=payload)
        
        # Should always return 200 to prevent email enumeration
        assert response.status_code == 200
    
    def test_reset_password_with_valid_token(
        self, client: TestClient, test_user: dict, db: Session
    ):
        """Test resetting password with valid reset token."""
        # Generate reset token (implementation depends on your system)
        from models import PasswordResetToken
        import secrets
        
        reset_token = secrets.token_urlsafe(32)
        reset_entry = PasswordResetToken(
            user_id=test_user.get("id"),
            token=reset_token,
            expires_at=datetime.utcnow() + timedelta(hours=1)
        )
        db.add(reset_entry)
        db.commit()
        
        # Use reset token
        payload = {
            "token": reset_token,
            "new_password": "NewSecurePass123!"
        }
        
        response = client.post("/api/v1/auth/password-reset/confirm", json=payload)
        
        assert response.status_code == 200
        
        # Verify new password works
        login_response = client.post("/api/v1/auth/login", json={
            "email": test_user["email"],
            "password": "NewSecurePass123!"
        })
        assert login_response.status_code == 200
    
    def test_reset_password_with_expired_token(
        self, client: TestClient, test_user: dict, db: Session
    ):
        """Test that expired reset tokens are rejected."""
        from models import PasswordResetToken
        from datetime import datetime, timedelta
        
        reset_token = "expired_token"
        reset_entry = PasswordResetToken(
            user_id=test_user.get("id"),
            token=reset_token,
            expires_at=datetime.utcnow() - timedelta(hours=1)  # Expired
        )
        db.add(reset_entry)
        db.commit()
        
        payload = {
            "token": reset_token,
            "new_password": "NewSecurePass123!"
        }
        
        response = client.post("/api/v1/auth/password-reset/confirm", json=payload)
        
        assert response.status_code == 400
        assert "expired" in response.json()["detail"].lower()


# Run tests with: pytest tests/test_auth.py -v
