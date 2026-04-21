"""
Common test fixtures for RestoFlow backend tests.

Provides:
- Database session management
- Test client configuration
- User/Restaurant/Order fixtures
- Authentication tokens
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator
from datetime import datetime, timedelta
import secrets

# Import your app and models (adjust paths as needed)
# from main import app
# from database import Base, get_db
# from models import User, Restaurant, Order, MenuItem, Payment


@pytest.fixture(scope="session")
def test_engine():
    """Create a test database engine using SQLite for speed."""
    engine = create_engine(
        "sqlite:///./test_restoflow.db",
        connect_args={"check_same_thread": False}
    )
    
    # Create all tables
    # Base.metadata.create_all(bind=engine)
    
    yield engine
    
    # Cleanup - drop all tables
    # Base.metadata.drop_all(bind=engine)
    
    # Remove test database file
    import os
    try:
        os.remove("./test_restoflow.db")
    except FileNotFoundError:
        pass


@pytest.fixture(scope="function")
def db(test_engine) -> Generator[Session, None, None]:
    """Create a fresh database session for each test with rollback."""
    TestingSessionLocal = sessionmaker(
        autocommit=False, autoflush=False, bind=test_engine
    )
    
    session = TestingSessionLocal()
    
    try:
        yield session
    finally:
        session.rollback()
        session.close()


@pytest.fixture(scope="function")
def client(db: Session) -> Generator[TestClient, None, None]:
    """Create a test client with overridden database dependency."""
    
    def override_get_db():
        """Override the database dependency to use test session."""
        try:
            yield db
        finally:
            pass
    
    # Override the dependency in FastAPI app
    # from main import app
    # app.dependency_overrides[get_db] = override_get_db
    
    # Create test client
    # with TestClient(app) as test_client:
    #     yield test_client
    
    # Placeholder - replace with actual app import
    yield TestClient(app=None)  # Will fail until app is properly imported
    
    # Remove overrides
    # app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def test_tenant() -> dict:
    """Create a test tenant fixture."""
    return {
        "id": f"tenant-{secrets.token_hex(8)}",
        "name": "Test Tenant",
        "subdomain": "test-tenant",
        "status": "active",
        "created_at": datetime.utcnow()
    }


@pytest.fixture(scope="function")
def test_user(db: Session, test_tenant: dict) -> dict:
    """Create a test customer user."""
    from models import User
    from passlib.context import CryptContext
    
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    
    user_data = {
        "email": f"test_{secrets.token_hex(4)}@example.com",
        "password": "TestPassword123!",
        "first_name": "Test",
        "last_name": "Customer",
        "role": "customer",
        "phone": "+1234567890",
        "is_active": True,
        "tenant_id": test_tenant["id"]
    }
    
    # Create user in database
    user = User(
        email=user_data["email"],
        password_hash=pwd_context.hash(user_data["password"]),
        first_name=user_data["first_name"],
        last_name=user_data["last_name"],
        role=user_data["role"],
        phone=user_data["phone"],
        is_active=user_data["is_active"],
        tenant_id=user_data["tenant_id"]
    )
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # Return user data with ID
    user_data["id"] = user.id
    return user_data


@pytest.fixture(scope="function")
def test_admin_user(db: Session, test_tenant: dict) -> dict:
    """Create a test admin user."""
    from models import User
    from passlib.context import CryptContext
    
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    
    user_data = {
        "email": f"admin_{secrets.token_hex(4)}@example.com",
        "password": "AdminPassword123!",
        "first_name": "Admin",
        "last_name": "User",
        "role": "admin",
        "phone": "+1234567890",
        "is_active": True,
        "tenant_id": test_tenant["id"]
    }
    
    user = User(
        email=user_data["email"],
        password_hash=pwd_context.hash(user_data["password"]),
        first_name=user_data["first_name"],
        last_name=user_data["last_name"],
        role=user_data["role"],
        phone=user_data["phone"],
        is_active=user_data["is_active"],
        tenant_id=user_data["tenant_id"]
    )
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    user_data["id"] = user.id
    return user_data


@pytest.fixture(scope="function")
def test_staff_user(db: Session, test_tenant: dict) -> dict:
    """Create a test staff/kitchen user."""
    from models import User
    from passlib.context import CryptContext
    
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    
    user_data = {
        "email": f"staff_{secrets.token_hex(4)}@example.com",
        "password": "StaffPassword123!",
        "first_name": "Kitchen",
        "last_name": "Staff",
        "role": "staff",
        "phone": "+1234567890",
        "is_active": True,
        "tenant_id": test_tenant["id"]
    }
    
    user = User(
        email=user_data["email"],
        password_hash=pwd_context.hash(user_data["password"]),
        first_name=user_data["first_name"],
        last_name=user_data["last_name"],
        role=user_data["role"],
        phone=user_data["phone"],
        is_active=user_data["is_active"],
        tenant_id=user_data["tenant_id"]
    )
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    user_data["id"] = user.id
    return user_data


@pytest.fixture(scope="function")
def test_rider_user(db: Session, test_tenant: dict) -> dict:
    """Create a test rider/delivery user."""
    from models import User
    from passlib.context import CryptContext
    
    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    
    user_data = {
        "email": f"rider_{secrets.token_hex(4)}@example.com",
        "password": "RiderPassword123!",
        "first_name": "Delivery",
        "last_name": "Rider",
        "role": "rider",
        "phone": "+1234567890",
        "is_active": True,
        "tenant_id": test_tenant["id"]
    }
    
    user = User(
        email=user_data["email"],
        password_hash=pwd_context.hash(user_data["password"]),
        first_name=user_data["first_name"],
        last_name=user_data["last_name"],
        role=user_data["role"],
        phone=user_data["phone"],
        is_active=user_data["is_active"],
        tenant_id=user_data["tenant_id"]
    )
    
    db.add(user)
    db.commit()
    db.refresh(user)
    
    user_data["id"] = user.id
    return user_data


@pytest.fixture(scope="function")
def test_restaurant(db: Session, test_user: dict) -> dict:
    """Create a test restaurant."""
    from models import Restaurant
    
    restaurant_data = {
        "name": "Test Restaurant",
        "description": "A test restaurant for unit tests",
        "cuisine_type": "International",
        "address": {
            "street": "123 Test Street",
            "city": "Test City",
            "state": "TS",
            "zip_code": "12345",
            "country": "US"
        },
        "phone": "+1234567890",
        "email": "restaurant@test.com",
        "status": "active",
        "tenant_id": test_user["tenant_id"],
        "owner_id": test_user["id"]
    }
    
    restaurant = Restaurant(**restaurant_data)
    db.add(restaurant)
    db.commit()
    db.refresh(restaurant)
    
    restaurant_data["id"] = restaurant.id
    return restaurant_data


@pytest.fixture(scope="function")
def test_menu_item(db: Session, test_restaurant: dict) -> dict:
    """Create a test menu item."""
    from models import MenuItem
    
    menu_item_data = {
        "name": "Test Burger",
        "description": "A delicious test burger",
        "price": 9.99,
        "category": "Main Course",
        "available": True,
        "preparation_time": 15,  # minutes
        "restaurant_id": test_restaurant["id"],
        "tenant_id": test_restaurant["tenant_id"]
    }
    
    menu_item = MenuItem(**menu_item_data)
    db.add(menu_item)
    db.commit()
    db.refresh(menu_item)
    
    menu_item_data["id"] = menu_item.id
    return menu_item_data


@pytest.fixture(scope="function")
def test_order(db: Session, test_user: dict, test_restaurant: dict) -> dict:
    """Create a test order with items."""
    from models import Order, OrderItem, MenuItem
    from decimal import Decimal
    
    # Create order
    order_data = {
        "customer_id": test_user["id"],
        "restaurant_id": test_restaurant["id"],
        "status": "pending",
        "payment_method": "cash_on_delivery",
        "payment_status": "pending",
        "total_amount": Decimal("19.98"),
        "delivery_address": {
            "street": "123 Customer St",
            "city": "Test City",
            "state": "TS",
            "zip_code": "12345",
            "country": "US"
        },
        "notes": "Test order notes",
        "tenant_id": test_user["tenant_id"]
    }
    
    order = Order(**order_data)
    db.add(order)
    db.commit()
    db.refresh(order)
    
    # Create menu item for order
    menu_item = MenuItem(
        name="Test Item",
        price=Decimal("9.99"),
        restaurant_id=test_restaurant["id"],
        tenant_id=test_user["tenant_id"]
    )
    db.add(menu_item)
    db.commit()
    db.refresh(menu_item)
    
    # Create order items
    order_item = OrderItem(
        order_id=order.id,
        menu_item_id=menu_item.id,
        quantity=2,
        unit_price=Decimal("9.99"),
        total_price=Decimal("19.98"),
        special_instructions="Test instructions"
    )
    db.add(order_item)
    db.commit()
    
    order_data["id"] = order.id
    order_data["items"] = [{
        "id": order_item.id,
        "menu_item_id": menu_item.id,
        "quantity": 2,
        "unit_price": float(menu_item.price),
        "total_price": float(order_item.total_price)
    }]
    
    return order_data


@pytest.fixture(scope="function")
def auth_token(client: TestClient, test_user: dict) -> str:
    """Get authentication token for test customer user."""
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": test_user["email"],
            "password": test_user["password"]
        }
    )
    
    if response.status_code == 200:
        return response.json()["access_token"]
    else:
        # If login endpoint not implemented, return placeholder
        # This will cause tests to fail until auth is implemented
        return "test_token_placeholder"


@pytest.fixture(scope="function")
def admin_token(client: TestClient, test_admin_user: dict) -> str:
    """Get authentication token for test admin user."""
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": test_admin_user["email"],
            "password": test_admin_user["password"]
        }
    )
    
    if response.status_code == 200:
        return response.json()["access_token"]
    return "admin_token_placeholder"


@pytest.fixture(scope="function")
def staff_token(client: TestClient, test_staff_user: dict) -> str:
    """Get authentication token for test staff user."""
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": test_staff_user["email"],
            "password": test_staff_user["password"]
        }
    )
    
    if response.status_code == 200:
        return response.json()["access_token"]
    return "staff_token_placeholder"


@pytest.fixture(scope="function")
def rider_token(client: TestClient, test_rider_user: dict) -> str:
    """Get authentication token for test rider user."""
    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": test_rider_user["email"],
            "password": test_rider_user["password"]
        }
    )
    
    if response.status_code == 200:
        return response.json()["access_token"]
    return "rider_token_placeholder"


@pytest.fixture(scope="function")
def other_tenant_order_id(db: Session) -> str:
    """Create an order in a different tenant for isolation testing."""
    from models import Order, User
    
    # Create separate tenant
    other_tenant_id = "other-tenant-id"
    
    # Create user in other tenant
    other_user = User(
        email="other@example.com",
        password_hash="hashed",
        role="customer",
        is_active=True,
        tenant_id=other_tenant_id
    )
    db.add(other_user)
    db.commit()
    db.refresh(other_user)
    
    # Create order in other tenant
    other_order = Order(
        customer_id=other_user.id,
        restaurant_id="other-restaurant",
        status="pending",
        payment_method="cash_on_delivery",
        payment_status="pending",
        total_amount=Decimal("10.00"),
        tenant_id=other_tenant_id
    )
    db.add(other_order)
    db.commit()
    
    return other_order.id
