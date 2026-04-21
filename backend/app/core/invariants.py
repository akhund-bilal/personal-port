"""
Runtime Invariants Layer for RestoFlow

This module defines non-negotiable business rules that must ALWAYS be true.
These act as runtime truth anchors, complementing test-time checks.

Usage:
    from app.core.invariants import validate_order_invariants
    
    @validate_order_invariants
    def create_order(...):
        ...
"""

from typing import Any, Dict, Optional
from functools import wraps
import logging
from uuid import UUID

logger = logging.getLogger(__name__)


class InvariantViolationError(Exception):
    """Raised when a business invariant is violated."""
    pass


class OrderInvariants:
    """Invariants that must hold for all orders."""
    
    @staticmethod
    def validate(order_data: Dict[str, Any]) -> bool:
        """
        Validate order invariants.
        
        Rules:
        1. total_amount must be >= 0
        2. tenant_id must not be None
        3. status must be valid
        4. items must exist and be non-empty
        5. customer_id must not be None
        """
        errors = []
        
        # Rule 1: Total amount must be non-negative
        if 'total_amount' in order_data:
            if order_data['total_amount'] < 0:
                errors.append(f"Order total_amount cannot be negative: {order_data['total_amount']}")
        
        # Rule 2: Tenant ID is mandatory (multi-tenancy)
        if 'tenant_id' not in order_data or order_data['tenant_id'] is None:
            errors.append("Order must have a tenant_id")
        elif not isinstance(order_data['tenant_id'], (str, UUID)):
            errors.append(f"Invalid tenant_id type: {type(order_data['tenant_id'])}")
        
        # Rule 3: Status must be valid
        valid_statuses = ['pending', 'accepted', 'rejected', 'preparing', 
                         'ready', 'picked_up', 'delivered', 'cancelled']
        if 'status' in order_data:
            if order_data['status'] not in valid_statuses:
                errors.append(f"Invalid order status: {order_data['status']}")
        
        # Rule 4: Items must exist and be non-empty
        if 'items' not in order_data or not order_data['items']:
            errors.append("Order must have at least one item")
        elif not isinstance(order_data['items'], list):
            errors.append("Order items must be a list")
        else:
            for idx, item in enumerate(order_data['items']):
                if not isinstance(item, dict):
                    errors.append(f"Item {idx} must be a dictionary")
                elif 'menu_item_id' not in item or 'quantity' not in item:
                    errors.append(f"Item {idx} missing required fields")
                elif item.get('quantity', 0) <= 0:
                    errors.append(f"Item {idx} quantity must be positive")
        
        # Rule 5: Customer ID is mandatory
        if 'customer_id' not in order_data or order_data['customer_id'] is None:
            errors.append("Order must have a customer_id")
        
        # Rule 6: Delivery address required for delivery orders
        if order_data.get('order_type') == 'delivery':
            if not order_data.get('delivery_address'):
                errors.append("Delivery orders require a delivery_address")
        
        if errors:
            logger.error(f"Invariant violations: {errors}")
            raise InvariantViolationError("; ".join(errors))
        
        return True


class UserInvariants:
    """Invariants that must hold for all users."""
    
    @staticmethod
    def validate(user_data: Dict[str, Any]) -> bool:
        """
        Validate user invariants.
        
        Rules:
        1. email must be present and valid format
        2. role must be valid
        3. tenant_id must not be None (except for superadmin)
        4. password_hash must not be empty
        """
        errors = []
        
        # Rule 1: Email validation
        if 'email' not in user_data or not user_data['email']:
            errors.append("User must have an email")
        elif '@' not in user_data['email'] or '.' not in user_data['email']:
            errors.append(f"Invalid email format: {user_data['email']}")
        
        # Rule 2: Valid role
        valid_roles = ['superadmin', 'admin', 'staff', 'kitchen', 'rider', 'waiter', 'customer']
        if 'role' in user_data:
            if user_data['role'] not in valid_roles:
                errors.append(f"Invalid user role: {user_data['role']}")
        
        # Rule 3: Tenant ID (superadmin exempt)
        if user_data.get('role') != 'superadmin':
            if 'tenant_id' not in user_data or user_data['tenant_id'] is None:
                errors.append("Non-superadmin users must have a tenant_id")
        
        # Rule 4: Password hash required
        if 'password_hash' in user_data and not user_data['password_hash']:
            errors.append("Password hash cannot be empty")
        
        if errors:
            logger.error(f"User invariant violations: {errors}")
            raise InvariantViolationError("; ".join(errors))
        
        return True


class MenuItemInvariants:
    """Invariants that must hold for menu items."""
    
    @staticmethod
    def validate(item_data: Dict[str, Any]) -> bool:
        """
        Validate menu item invariants.
        
        Rules:
        1. name must be present
        2. price must be >= 0
        3. tenant_id must not be None
        4. category must be present
        """
        errors = []
        
        # Rule 1: Name required
        if 'name' not in user_data or not user_data['name']:
            errors.append("Menu item must have a name")
        
        # Rule 2: Price non-negative
        if 'price' in item_data:
            if item_data['price'] < 0:
                errors.append(f"Menu item price cannot be negative: {item_data['price']}")
        
        # Rule 3: Tenant ID required
        if 'tenant_id' not in item_data or item_data['tenant_id'] is None:
            errors.append("Menu item must have a tenant_id")
        
        # Rule 4: Category required
        if 'category' not in item_data or not item_data['category']:
            errors.append("Menu item must have a category")
        
        if errors:
            logger.error(f"Menu item invariant violations: {errors}")
            raise InvariantViolationError("; ".join(errors))
        
        return True


def validate_order_invariants(func):
    """Decorator to validate order invariants before/after function execution."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        # Validate input if order_data is passed
        if 'order_data' in kwargs:
            OrderInvariants.validate(kwargs['order_data'])
        
        result = func(*args, **kwargs)
        
        # Validate output if it's a dict with order data
        if isinstance(result, dict):
            OrderInvariants.validate(result)
        
        return result
    return wrapper


def validate_user_invariants(func):
    """Decorator to validate user invariants."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        if 'user_data' in kwargs:
            UserInvariants.validate(kwargs['user_data'])
        
        result = func(*args, **kwargs)
        
        if isinstance(result, dict):
            UserInvariants.validate(result)
        
        return result
    return wrapper


def validate_menu_item_invariants(func):
    """Decorator to validate menu item invariants."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        if 'item_data' in kwargs:
            MenuItemInvariants.validate(kwargs['item_data'])
        
        result = func(*args, **kwargs)
        
        if isinstance(result, dict):
            MenuItemInvariants.validate(result)
        
        return result
    return wrapper


def assert_tenant_isolation(entity_data: Dict[str, Any], context_tenant_id: str) -> None:
    """
    Assert that entity belongs to the expected tenant.
    This is a critical multi-tenancy check.
    """
    if 'tenant_id' not in entity_data:
        raise InvariantViolationError("Entity missing tenant_id - potential data leak!")
    
    if str(entity_data['tenant_id']) != str(context_tenant_id):
        raise InvariantViolationError(
            f"Tenant isolation violation: entity tenant {entity_data['tenant_id']} "
            f"!= context tenant {context_tenant_id}"
        )


def assert_non_negative(value: float, field_name: str) -> None:
    """Assert that a monetary value is non-negative."""
    if value < 0:
        raise InvariantViolationError(f"{field_name} cannot be negative: {value}")


def assert_required_field(value: Any, field_name: str) -> None:
    """Assert that a required field is present and non-empty."""
    if value is None or value == "":
        raise InvariantViolationError(f"{field_name} is required")
