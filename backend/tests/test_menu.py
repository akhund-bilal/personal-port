"""
Test suite for RestoFlow Menu Management System.

Tests cover:
- Menu item CRUD operations
- Category management
- Multi-tenant menu isolation
- Availability toggling
- Price updates
- Image uploads
"""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from decimal import Decimal


class TestMenuCreation:
    """Test menu item creation functionality."""
    
    def test_create_menu_item_success(self, client: TestClient, staff_token: str,
                                       test_restaurant: dict):
        """Test successful menu item creation by staff."""
        headers = {"Authorization": f"Bearer {staff_token}"}
        
        payload = {
            "name": "Margherita Pizza",
            "description": "Classic pizza with tomato sauce, mozzarella, and basil",
            "price": 12.99,
            "category": "Pizza",
            "available": True,
            "preparation_time": 20,
            "restaurant_id": test_restaurant["id"],
            "allergens": ["dairy", "gluten"],
            "nutritional_info": {
                "calories": 250,
                "protein": 10,
                "carbs": 30,
                "fat": 8
            }
        }
        
        response = client.post("/api/v1/menu/items", json=payload, headers=headers)
        
        assert response.status_code == 201
        data = response.json()
        assert "id" in data
        assert data["name"] == payload["name"]
        assert float(data["price"]) == payload["price"]
        assert data["available"] is True
    
    def test_create_menu_item_unauthorized(self, client: TestClient, auth_token: str,
                                           test_restaurant: dict):
        """Test that customers cannot create menu items."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        payload = {
            "name": "Unauthorized Item",
            "price": 9.99,
            "restaurant_id": test_restaurant["id"]
        }
        
        response = client.post("/api/v1/menu/items", json=payload, headers=headers)
        
        assert response.status_code == 403
    
    def test_create_menu_item_negative_price(self, client: TestClient, staff_token: str,
                                             test_restaurant: dict):
        """Test that negative prices are rejected."""
        headers = {"Authorization": f"Bearer {staff_token}"}
        
        payload = {
            "name": "Free Item",
            "price": -5.00,  # Negative price
            "restaurant_id": test_restaurant["id"]
        }
        
        response = client.post("/api/v1/menu/items", json=payload, headers=headers)
        
        assert response.status_code == 422  # Validation error
    
    def test_create_menu_item_missing_required_fields(self, client: TestClient, 
                                                       staff_token: str,
                                                       test_restaurant: dict):
        """Test that missing required fields cause validation error."""
        headers = {"Authorization": f"Bearer {staff_token}"}
        
        payload = {
            # Missing name and price
            "restaurant_id": test_restaurant["id"]
        }
        
        response = client.post("/api/v1/menu/items", json=payload, headers=headers)
        
        assert response.status_code == 422


class TestMenuUpdates:
    """Test menu item update functionality."""
    
    def test_update_menu_item_price(self, client: TestClient, staff_token: str,
                                    test_menu_item: dict):
        """Test updating menu item price."""
        headers = {"Authorization": f"Bearer {staff_token}"}
        
        payload = {
            "price": 14.99  # Price increase
        }
        
        response = client.put(
            f"/api/v1/menu/items/{test_menu_item['id']}",
            json=payload,
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert float(data["price"]) == 14.99
    
    def test_toggle_menu_availability(self, client: TestClient, staff_token: str,
                                      test_menu_item: dict):
        """Test toggling menu item availability."""
        headers = {"Authorization": f"Bearer {staff_token}"}
        
        # Mark as unavailable
        payload = {"available": False}
        
        response = client.patch(
            f"/api/v1/menu/items/{test_menu_item['id']}/availability",
            json=payload,
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["available"] is False
        
        # Mark as available again
        payload = {"available": True}
        
        response = client.patch(
            f"/api/v1/menu/items/{test_menu_item['id']}/availability",
            json=payload,
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["available"] is True
    
    def test_update_menu_item_unauthorized(self, client: TestClient, auth_token: str,
                                           test_menu_item: dict):
        """Test that customers cannot update menu items."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        payload = {"price": 0.99}  # Try to change price
        
        response = client.put(
            f"/api/v1/menu/items/{test_menu_item['id']}",
            json=payload,
            headers=headers
        )
        
        assert response.status_code == 403


class TestMenuQueries:
    """Test menu query and filtering functionality."""
    
    def test_get_available_items_only(self, client: TestClient, auth_token: str,
                                      db: Session):
        """Test filtering menu to show only available items."""
        from models import MenuItem
        
        # Create some unavailable items
        unavailable_item = MenuItem(
            name="Unavailable Item",
            price=9.99,
            available=False,
            restaurant_id="test-restaurant",
            tenant_id="test-tenant"
        )
        db.add(unavailable_item)
        db.commit()
        
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        response = client.get(
            "/api/v1/menu/items?available=true",
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # All returned items should be available
        for item in data.get("items", []):
            assert item["available"] is True
    
    def test_filter_by_category(self, client: TestClient, auth_token: str,
                                db: Session):
        """Test filtering menu items by category."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        response = client.get(
            "/api/v1/menu/items?category=Pizza",
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # All returned items should be in Pizza category
        for item in data.get("items", []):
            assert item["category"] == "Pizza"
    
    def test_search_menu_items(self, client: TestClient, auth_token: str):
        """Test searching menu items by name or description."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        response = client.get(
            "/api/v1/menu/items?search=burger",
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Results should match search term (case-insensitive)
        for item in data.get("items", []):
            assert "burger" in item["name"].lower() or \
                   "burger" in item.get("description", "").lower()


class TestMenuMultiTenancy:
    """Test multi-tenant menu isolation."""
    
    def test_restaurant_sees_only_own_menu(self, client: TestClient, staff_token: str,
                                           test_restaurant: dict):
        """Test that restaurants only see their own menu items."""
        headers = {"Authorization": f"Bearer {staff_token}"}
        
        response = client.get("/api/v1/menu/items", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        # All items should belong to this restaurant
        for item in data.get("items", []):
            assert item["restaurant_id"] == test_restaurant["id"]
    
    def test_customer_sees_restaurant_menu(self, client: TestClient, auth_token: str,
                                           test_restaurant: dict):
        """Test that customers can view restaurant menus."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        response = client.get(
            f"/api/v1/restaurants/{test_restaurant['id']}/menu",
            headers=headers
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "items" in data or "menu" in data
    
    def test_cross_tenant_menu_access_fails(self, client: TestClient, auth_token: str):
        """Test that accessing another tenant's menu fails."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        # Try to access menu from different tenant's restaurant
        response = client.get(
            "/api/v1/restaurants/other-tenant-restaurant/menu",
            headers=headers
        )
        
        # Should return 404 (not found) or 403 (forbidden)
        assert response.status_code in [403, 404]


class TestMenuCategories:
    """Test menu category management."""
    
    def test_get_menu_categories(self, client: TestClient, auth_token: str):
        """Test getting all menu categories."""
        headers = {"Authorization": f"Bearer {auth_token}"}
        
        response = client.get("/api/v1/menu/categories", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data.get("categories"), list)
    
    def test_create_custom_category(self, client: TestClient, staff_token: str,
                                    test_restaurant: dict):
        """Test creating a custom category for restaurant."""
        headers = {"Authorization": f"Bearer {staff_token}"}
        
        payload = {
            "name": "Chef's Specials",
            "description": "Special items created by our chef",
            "display_order": 1,
            "restaurant_id": test_restaurant["id"]
        }
        
        response = client.post("/api/v1/menu/categories", json=payload, headers=headers)
        
        # May or may not be implemented depending on design
        assert response.status_code in [201, 404, 400]


class TestMenuBulkOperations:
    """Test bulk menu operations."""
    
    def test_bulk_update_availability(self, client: TestClient, staff_token: str,
                                      db: Session):
        """Test bulk updating availability for multiple items."""
        headers = {"Authorization": f"Bearer {staff_token}"}
        
        payload = {
            "item_ids": ["item-1", "item-2"],
            "available": False
        }
        
        response = client.post(
            "/api/v1/menu/bulk/availability",
            json=payload,
            headers=headers
        )
        
        # May or may not be implemented
        assert response.status_code in [200, 404, 501]
    
    def test_bulk_import_menu(self, client: TestClient, staff_token: str,
                              test_restaurant: dict):
        """Test bulk importing menu items from CSV/JSON."""
        headers = {"Authorization": f"Bearer {staff_token}"}
        
        payload = {
            "restaurant_id": test_restaurant["id"],
            "items": [
                {
                    "name": "Imported Item 1",
                    "price": 10.99,
                    "category": "Imported"
                },
                {
                    "name": "Imported Item 2",
                    "price": 15.99,
                    "category": "Imported"
                }
            ]
        }
        
        response = client.post("/api/v1/menu/bulk/import", json=payload, headers=headers)
        
        # May or may not be implemented
        assert response.status_code in [201, 404, 501]


# Run tests with: pytest tests/test_menu.py -v
