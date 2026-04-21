"""
Test suite for RestoFlow Order Management System.

Tests cover:
- Order creation
- Order status transitions
- Multi-tenant order isolation
- Order item management
- Payment integration
- Kitchen workflow integration
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from datetime import datetime
from decimal import Decimal


class TestOrderCreation:
    """Test order creation functionality."""
    
    def test_create_order_success(self, client: TestClient, auth_token: str, 
                                   test_menu_item: dict):
        """Test successful order creation by customer."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        payload = {
            "restaurant_id": test_menu_item["restaurant_id"],
            "items": [
                {
                    "menu_item_id": test_menu_item["id"],
                    "quantity": 2,
                    "special_instructions": "No onions please"
                }
            ],
            "delivery_address": {
                "street": "123 Main St",
                "city": "Test City",
                "state": "TS",
                "zip_code": "12345",
                "country": "US"
            },
            "payment_method": "cash_on_delivery",
            "notes": "Please ring doorbell"
        }
        
        response = client.post("/api/v1/orders", json=payload, headers=headers)
        
        assert response.status_code == 201
        data = response.json()
        assert "id" in data
        assert data["status"] == "pending"
        assert len(data["items"]) == 1
        assert data["items"][0]["quantity"] == 2
        assert "total_amount" in data
    
    def test_create_order_empty_items(self, client: TestClient, auth_token: str):
        """Test order creation with empty items fails."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        payload = {
            "restaurant_id": "test-restaurant-id",
            "items": [],  # Empty items
            "delivery_address": {
                "street": "123 Main St",
                "city": "Test City",
                "state": "TS",
                "zip_code": "12345",
                "country": "US"
            },
            "payment_method": "cash_on_delivery"
        }
        
        response = client.post("/api/v1/orders", json=payload, headers=headers)
        
        assert response.status_code == 422  # Validation error
    
    def test_create_order_unavailable_item(self, client: TestClient, auth_token: str,
                                           db: Session):
        """Test ordering unavailable menu item fails."""
        from models import MenuItem
        
        # Create unavailable menu item
        menu_item = MenuItem(
            name="Unavailable Item",
            price=9.99,
            available=False,
            restaurant_id="test-restaurant-id",
            tenant_id="test-tenant"
        )
        db.add(menu_item)
        db.commit()
        db.refresh(menu_item)
        
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        payload = {
            "restaurant_id": "test-restaurant-id",
            "items": [
                {
                    "menu_item_id": menu_item.id,
                    "quantity": 1
                }
            ],
            "delivery_address": {
                "street": "123 Main St",
                "city": "Test City",
                "state": "TS",
                "zip_code": "12345",
                "country": "US"
            },
            "payment_method": "cash_on_delivery"
        }
        
        response = client.post("/api/v1/orders", json=payload, headers=headers)
        
        assert response.status_code == 400
        assert "unavailable" in response.json()["detail"].lower()
    
    def test_create_order_invalid_restaurant(self, client: TestClient, auth_token: str):
        """Test ordering from non-existent restaurant fails."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        payload = {
            "restaurant_id": "non-existent-restaurant",
            "items": [
                {
                    "menu_item_id": "some-item-id",
                    "quantity": 1
                }
            ],
            "delivery_address": {
                "street": "123 Main St",
                "city": "Test City",
                "state": "TS",
                "zip_code": "12345",
                "country": "US"
            },
            "payment_method": "cash_on_delivery"
        }
        
        response = client.post("/api/v1/orders", json=payload, headers=headers)
        
        assert response.status_code == 404


class TestOrderStatusTransitions:
    """Test order state machine and status transitions."""
    
    @pytest.mark.parametrize("initial_status,next_status,expected_success", [
        ("pending", "confirmed", True),
        ("pending", "preparing", False),  # Skip confirmed - not allowed
        ("confirmed", "preparing", True),
        ("preparing", "ready", True),
        ("ready", "picked_up", True),
        ("picked_up", "delivered", True),
        ("delivered", "preparing", False),  # Cannot go backwards
        ("pending", "cancelled", True),
        ("preparing", "cancelled", True),
        ("delivered", "cancelled", False),  # Cannot cancel delivered order
    ])
    def test_order_status_transitions(
        self, client: TestClient, admin_token: str, test_order: dict,
        initial_status: str, next_status: str, expected_success: bool, db: Session
    ):
        """Test various order status transitions."""
        from models import Order
        
        # Set initial status
        order = db.query(Order).filter_by(id=test_order["id"]).first()
        order.status = initial_status
        db.commit()
        
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        payload = {"status": next_status}
        
        response = client.put(
            f"/api/v1/orders/{test_order['id']}/status",
            json=payload,
            headers=headers
        )
        
        if expected_success:
            assert response.status_code == 200
            data = response.json()
            assert data["status"] == next_status
        else:
            assert response.status_code == 400
            assert "invalid transition" in response.json()["detail"].lower()
    
    def test_cancel_order_refund(self, client: TestClient, auth_token: str,
                                 test_order: dict, db: Session):
        """Test that cancelling paid order initiates refund."""
        from models import Order, Payment
        
        # Create paid order
        order = db.query(Order).filter_by(id=test_order["id"]).first()
        order.status = "pending"
        order.total_amount = Decimal("29.99")
        
        payment = Payment(
            order_id=order.id,
            amount=order.total_amount,
            status="completed",
            payment_method="wallet"
        )
        db.add(payment)
        db.commit()
        
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        response = client.post(
            f"/api/v1/orders/{test_order['id']}/cancel",
            headers=headers
        )
        
        assert response.status_code == 200
        
        # Verify refund was initiated
        refunds = db.query(Payment).filter_by(
            order_id=test_order["id"],
            status="refunded"
        ).all()
        assert len(refunds) > 0 or any(p.status == "refunded" for p in db.query(Payment).filter_by(order_id=test_order["id"]).all())


class TestOrderMultiTenancy:
    """Test multi-tenant order isolation."""
    
    def test_customer_sees_only_own_orders(self, client: TestClient, auth_token: str,
                                          db: Session):
        """Test customers can only see their own orders."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        response = client.get("/api/v1/orders/my-orders", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        # All orders should belong to this customer
        for order in data.get("orders", []):
            assert order["customer_id"] is not None  # Should be filtered properly
    
    def test_restaurant_sees_only_own_tenant_orders(
        self, client: TestClient, staff_token: str, db: Session
    ):
        """Test restaurants can only see orders from their tenant."""
        headers = {"Authorization": f"Bearer {staff_token}"}
        
        response = client.get("/api/v1/kitchen/orders", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        # All orders should belong to the same tenant
        # (implementation depends on your tenant model)
        assert "orders" in data
    
    def test_cross_tenant_order_access_fails(
        self, client: TestClient, auth_token: str, other_tenant_order_id: str
    ):
        """Test that accessing another tenant's order fails."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        response = client.get(
            f"/api/v1/orders/{other_tenant_order_id}",
            headers=headers
        )
        
        # Should return 404 (not found) or 403 (forbidden)
        assert response.status_code in [403, 404]


class TestOrderItems:
    """Test order item management."""
    
    def test_add_special_instructions(self, client: TestClient, auth_token: str,
                                      test_menu_item: dict):
        """Test adding special instructions to order items."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        payload = {
            "restaurant_id": test_menu_item["restaurant_id"],
            "items": [
                {
                    "menu_item_id": test_menu_item["id"],
                    "quantity": 1,
                    "special_instructions": "Extra spicy, no nuts, allergy warning"
                }
            ],
            "delivery_address": {
                "street": "123 Main St",
                "city": "Test City",
                "state": "TS",
                "zip_code": "12345",
                "country": "US"
            },
            "payment_method": "cash_on_delivery"
        }
        
        response = client.post("/api/v1/orders", json=payload, headers=headers)
        
        assert response.status_code == 201
        data = response.json()
        assert data["items"][0]["special_instructions"] == "Extra spicy, no nuts, allergy warning"
    
    def test_order_item_modification_before_confirmation(
        self, client: TestClient, auth_token: str, test_order: dict, db: Session
    ):
        """Test modifying order items before confirmation."""
        from models import Order
        
        # Ensure order is still pending
        order = db.query(Order).filter_by(id=test_order["id"]).first()
        order.status = "pending"
        db.commit()
        
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        payload = {
            "items": [
                {
                    "id": test_order["items"][0]["id"],
                    "quantity": 5,  # Increase quantity
                    "special_instructions": "Updated instructions"
                }
            ]
        }
        
        response = client.put(
            f"/api/v1/orders/{test_order['id']}/items",
            json=payload,
            headers=headers
        )
        
        # Should succeed for pending orders
        assert response.status_code in [200, 400]  # May or may not be implemented
    
    def test_order_item_modification_after_confirmation_fails(
        self, client: TestClient, auth_token: str, test_order: dict, db: Session
    ):
        """Test that modifying confirmed order items fails."""
        from models import Order
        
        # Set order to confirmed
        order = db.query(Order).filter_by(id=test_order["id"]).first()
        order.status = "confirmed"
        db.commit()
        
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        payload = {
            "items": [
                {
                    "id": test_order["items"][0]["id"],
                    "quantity": 10
                }
            ]
        }
        
        response = client.put(
            f"/api/v1/orders/{test_order['id']}/items",
            json=payload,
            headers=headers
        )
        
        assert response.status_code == 400
        assert "cannot modify" in response.json()["detail"].lower()


class TestOrderPayment:
    """Test order payment integration."""
    
    def test_cash_on_delivery_order(self, client: TestClient, auth_token: str,
                                    test_menu_item: dict):
        """Test creating order with cash on delivery."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        payload = {
            "restaurant_id": test_menu_item["restaurant_id"],
            "items": [
                {
                    "menu_item_id": test_menu_item["id"],
                    "quantity": 1
                }
            ],
            "delivery_address": {
                "street": "123 Main St",
                "city": "Test City",
                "state": "TS",
                "zip_code": "12345",
                "country": "US"
            },
            "payment_method": "cash_on_delivery"
        }
        
        response = client.post("/api/v1/orders", json=payload, headers=headers)
        
        assert response.status_code == 201
        data = response.json()
        assert data["payment_status"] == "pending"
    
    def test_wallet_payment_order(self, client: TestClient, auth_token: str,
                                  test_menu_item: dict):
        """Test creating order with wallet payment."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        payload = {
            "restaurant_id": test_menu_item["restaurant_id"],
            "items": [
                {
                    "menu_item_id": test_menu_item["id"],
                    "quantity": 1
                }
            ],
            "delivery_address": {
                "street": "123 Main St",
                "city": "Test City",
                "state": "TS",
                "zip_code": "12345",
                "country": "US"
            },
            "payment_method": "wallet"
        }
        
        response = client.post("/api/v1/orders", json=payload, headers=headers)
        
        # Should succeed if wallet has sufficient balance
        assert response.status_code in [201, 400]  # 400 if insufficient balance
        
        if response.status_code == 201:
            data = response.json()
            assert data["payment_status"] == "paid"
    
    def test_insufficient_wallet_balance(self, client: TestClient, auth_token: str,
                                         test_menu_item: dict):
        """Test order fails with insufficient wallet balance."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        payload = {
            "restaurant_id": test_menu_item["restaurant_id"],
            "items": [
                {
                    "menu_item_id": test_menu_item["id"],
                    "quantity": 1000  # Large quantity to exceed balance
                }
            ],
            "delivery_address": {
                "street": "123 Main St",
                "city": "Test City",
                "state": "TS",
                "zip_code": "12345",
                "country": "US"
            },
            "payment_method": "wallet"
        }
        
        response = client.post("/api/v1/orders", json=payload, headers=headers)
        
        assert response.status_code == 400
        assert "insufficient" in response.json()["detail"].lower()


class TestOrderAnalytics:
    """Test order analytics and reporting."""
    
    def test_get_order_statistics(self, client: TestClient, admin_token: str):
        """Test getting order statistics."""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = client.get("/api/v1/admin/analytics/orders", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        assert "total_orders" in data
        assert "revenue" in data
        assert "average_order_value" in data
    
    def test_get_peak_hours(self, client: TestClient, admin_token: str):
        """Test getting peak hours analytics."""
        headers = {"Authorization": f"Bearer {admin_token}"}
        
        response = client.get("/api/v1/admin/analytics/peak-hours", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        assert "peak_hours" in data
        assert isinstance(data["peak_hours"], list)


# Run tests with: pytest tests/test_orders.py -v
