"""
Tests for Runtime Invariants Layer

These tests verify that business invariants are properly enforced.
"""

import pytest
from app.core.invariants import (
    OrderInvariants,
    UserInvariants,
    MenuItemInvariants,
    InvariantViolationError,
    assert_tenant_isolation,
    assert_non_negative,
    assert_required_field
)


class TestOrderInvariants:
    """Test order validation rules."""
    
    def test_valid_order(self):
        """Valid order should pass validation."""
        order_data = {
            "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
            "customer_id": "cust_123",
            "total_amount": 25.50,
            "status": "pending",
            "items": [
                {"menu_item_id": 1, "quantity": 2}
            ]
        }
        assert OrderInvariants.validate(order_data) is True
    
    def test_negative_total_amount(self):
        """Negative total amount should fail."""
        order_data = {
            "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
            "customer_id": "cust_123",
            "total_amount": -10.00,
            "status": "pending",
            "items": [{"menu_item_id": 1, "quantity": 1}]
        }
        with pytest.raises(InvariantViolationError) as exc_info:
            OrderInvariants.validate(order_data)
        assert "negative" in str(exc_info.value).lower()
    
    def test_missing_tenant_id(self):
        """Missing tenant_id should fail."""
        order_data = {
            "customer_id": "cust_123",
            "total_amount": 10.00,
            "items": [{"menu_item_id": 1, "quantity": 1}]
        }
        with pytest.raises(InvariantViolationError) as exc_info:
            OrderInvariants.validate(order_data)
        assert "tenant_id" in str(exc_info.value)
    
    def test_empty_items(self):
        """Empty items list should fail."""
        order_data = {
            "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
            "customer_id": "cust_123",
            "total_amount": 10.00,
            "items": []
        }
        with pytest.raises(InvariantViolationError) as exc_info:
            OrderInvariants.validate(order_data)
        assert "at least one item" in str(exc_info.value).lower()
    
    def test_invalid_status(self):
        """Invalid status should fail."""
        order_data = {
            "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
            "customer_id": "cust_123",
            "total_amount": 10.00,
            "status": "invalid_status",
            "items": [{"menu_item_id": 1, "quantity": 1}]
        }
        with pytest.raises(InvariantViolationError) as exc_info:
            OrderInvariants.validate(order_data)
        assert "Invalid order status" in str(exc_info.value)
    
    def test_delivery_without_address(self):
        """Delivery order without address should fail."""
        order_data = {
            "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
            "customer_id": "cust_123",
            "total_amount": 10.00,
            "order_type": "delivery",
            "items": [{"menu_item_id": 1, "quantity": 1}]
        }
        with pytest.raises(InvariantViolationError) as exc_info:
            OrderInvariants.validate(order_data)
        assert "delivery_address" in str(exc_info.value)


class TestUserInvariants:
    """Test user validation rules."""
    
    def test_valid_user(self):
        """Valid user should pass validation."""
        user_data = {
            "email": "user@example.com",
            "role": "customer",
            "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
            "password_hash": "hashed_value"
        }
        assert UserInvariants.validate(user_data) is True
    
    def test_superadmin_no_tenant(self):
        """Superadmin can exist without tenant_id."""
        user_data = {
            "email": "admin@example.com",
            "role": "superadmin",
            "password_hash": "hashed_value"
        }
        assert UserInvariants.validate(user_data) is True
    
    def test_invalid_email(self):
        """Invalid email should fail."""
        user_data = {
            "email": "invalid-email",
            "role": "customer",
            "tenant_id": "550e8400-e29b-41d4-a716-446655440000"
        }
        with pytest.raises(InvariantViolationError) as exc_info:
            UserInvariants.validate(user_data)
        assert "email" in str(exc_info.value).lower()
    
    def test_invalid_role(self):
        """Invalid role should fail."""
        user_data = {
            "email": "user@example.com",
            "role": "invalid_role",
            "tenant_id": "550e8400-e29b-41d4-a716-446655440000"
        }
        with pytest.raises(InvariantViolationError) as exc_info:
            UserInvariants.validate(user_data)
        assert "Invalid user role" in str(exc_info.value)


class TestMenuItemInvariants:
    """Test menu item validation rules."""
    
    def test_valid_menu_item(self):
        """Valid menu item should pass."""
        item_data = {
            "name": "Burger",
            "price": 9.99,
            "category": "Main Course",
            "tenant_id": "550e8400-e29b-41d4-a716-446655440000"
        }
        assert MenuItemInvariants.validate(item_data) is True
    
    def test_negative_price(self):
        """Negative price should fail."""
        item_data = {
            "name": "Burger",
            "price": -5.00,
            "category": "Main Course",
            "tenant_id": "550e8400-e29b-41d4-a716-446655440000"
        }
        with pytest.raises(InvariantViolationError) as exc_info:
            MenuItemInvariants.validate(item_data)
        assert "negative" in str(exc_info.value).lower()
    
    def test_missing_name(self):
        """Missing name should fail."""
        item_data = {
            "price": 9.99,
            "category": "Main Course",
            "tenant_id": "550e8400-e29b-41d4-a716-446655440000"
        }
        with pytest.raises(InvariantViolationError) as exc_info:
            MenuItemInvariants.validate(item_data)
        assert "name" in str(exc_info.value).lower()


class TestTenantIsolation:
    """Test tenant isolation assertions."""
    
    def test_tenant_match(self):
        """Matching tenant IDs should pass."""
        entity = {"tenant_id": "tenant_123"}
        assert_tenant_isolation(entity, "tenant_123")  # Should not raise
    
    def test_tenant_mismatch(self):
        """Mismatched tenant IDs should fail."""
        entity = {"tenant_id": "tenant_123"}
        with pytest.raises(InvariantViolationError) as exc_info:
            assert_tenant_isolation(entity, "tenant_456")
        assert "Tenant isolation violation" in str(exc_info.value)
    
    def test_missing_tenant_id(self):
        """Missing tenant_id should fail."""
        entity = {"id": 123}
        with pytest.raises(InvariantViolationError) as exc_info:
            assert_tenant_isolation(entity, "tenant_123")
        assert "missing tenant_id" in str(exc_info.value).lower()


class TestHelperFunctions:
    """Test helper assertion functions."""
    
    def test_non_negative_pass(self):
        """Non-negative value should pass."""
        assert_non_negative(10.00, "amount")  # Should not raise
    
    def test_non_negative_fail(self):
        """Negative value should fail."""
        with pytest.raises(InvariantViolationError) as exc_info:
            assert_non_negative(-5.00, "amount")
        assert "amount" in str(exc_info.value)
        assert "negative" in str(exc_info.value).lower()
    
    def test_required_field_pass(self):
        """Present value should pass."""
        assert_required_field("value", "field_name")  # Should not raise
    
    def test_required_field_none(self):
        """None value should fail."""
        with pytest.raises(InvariantViolationError) as exc_info:
            assert_required_field(None, "field_name")
        assert "required" in str(exc_info.value).lower()
    
    def test_required_field_empty(self):
        """Empty string should fail."""
        with pytest.raises(InvariantViolationError) as exc_info:
            assert_required_field("", "field_name")
        assert "required" in str(exc_info.value).lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
