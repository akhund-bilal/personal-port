"""
Menu Management API Endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.db.database import get_db
from app.schemas import (
    MenuCreate, MenuResponse, MenuUpdate,
    MenuItemCreate, MenuItemResponse, MenuItemUpdate
)
from app.dependencies import get_current_user, get_tenant_id_from_user, get_current_tenant_admin
from app.db.models import User, UserRole, Menu, MenuItem

router = APIRouter(prefix="/menus", tags=["Menus"])


@router.post("/", response_model=MenuResponse, status_code=status.HTTP_201_CREATED)
def create_menu(
    menu_data: MenuCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_tenant_admin)
):
    """
    Create a new menu.
    
    Requires tenant admin or super admin role.
    """
    # Verify tenant access
    if current_user.role != UserRole.SUPER_ADMIN and menu_data.tenant_id != current_user.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    db_menu = Menu(**menu_data.model_dump())
    db.add(db_menu)
    db.commit()
    db.refresh(db_menu)
    
    return db_menu


@router.get("/", response_model=List[MenuResponse])
def list_menus(
    db: Session = Depends(get_db),
    tenant_id: int = Depends(get_tenant_id_from_user),
    include_inactive: bool = False
):
    """
    List all menus for the tenant.
    
    - **include_inactive**: Include inactive menus (default: false)
    """
    query = db.query(Menu).filter(Menu.tenant_id == tenant_id)
    
    if not include_inactive:
        query = query.filter(Menu.is_active == True)
    
    return query.all()


@router.get("/{menu_id}", response_model=MenuResponse)
def get_menu(
    menu_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get menu by ID with items"""
    menu = db.get(Menu, menu_id)
    
    if not menu:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Menu not found"
        )
    
    # Check tenant access
    if current_user.role != UserRole.SUPER_ADMIN and menu.tenant_id != current_user.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    return menu


@router.patch("/{menu_id}", response_model=MenuResponse)
def update_menu(
    menu_id: int,
    menu_data: MenuUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_tenant_admin)
):
    """Update menu"""
    menu = db.get(Menu, menu_id)
    
    if not menu:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Menu not found"
        )
    
    # Check tenant access
    if current_user.role != UserRole.SUPER_ADMIN and menu.tenant_id != current_user.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    update_data = menu_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(menu, key, value)
    
    db.commit()
    db.refresh(menu)
    
    return menu


@router.delete("/{menu_id}")
def delete_menu(
    menu_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_tenant_admin)
):
    """Delete a menu"""
    menu = db.get(Menu, menu_id)
    
    if not menu:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Menu not found"
        )
    
    # Check tenant access
    if current_user.role != UserRole.SUPER_ADMIN and menu.tenant_id != current_user.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    db.delete(menu)
    db.commit()
    
    return {"message": "Menu deleted successfully"}


# ============== Menu Items ==============

@router.post("/{menu_id}/items", response_model=MenuItemResponse, status_code=status.HTTP_201_CREATED)
def create_menu_item(
    menu_id: int,
    item_data: MenuItemCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_tenant_admin)
):
    """
    Add a new item to a menu.
    
    Requires tenant admin or super admin role.
    """
    menu = db.get(Menu, menu_id)
    
    if not menu:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Menu not found"
        )
    
    # Check tenant access
    if current_user.role != UserRole.SUPER_ADMIN and menu.tenant_id != current_user.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    db_item = MenuItem(**item_data.model_dump())
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    
    return db_item


@router.get("/{menu_id}/items", response_model=List[MenuItemResponse])
def list_menu_items(
    menu_id: int,
    db: Session = Depends(get_db),
    available_only: bool = False
):
    """
    List all items in a menu.
    
    - **available_only**: Show only available items (default: false)
    """
    query = db.query(MenuItem).filter(MenuItem.menu_id == menu_id)
    
    if available_only:
        query = query.filter(MenuItem.is_available == True)
    
    return query.all()


@router.patch("/items/{item_id}", response_model=MenuItemResponse)
def update_menu_item(
    item_id: int,
    item_data: MenuItemUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_tenant_admin)
):
    """Update a menu item"""
    item = db.get(MenuItem, item_id)
    
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Menu item not found"
        )
    
    # Get menu to check tenant access
    menu = db.get(Menu, item.menu_id)
    if current_user.role != UserRole.SUPER_ADMIN and menu.tenant_id != current_user.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    update_data = item_data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(item, key, value)
    
    db.commit()
    db.refresh(item)
    
    return item


@router.delete("/items/{item_id}")
def delete_menu_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_tenant_admin)
):
    """Delete a menu item"""
    item = db.get(MenuItem, item_id)
    
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Menu item not found"
        )
    
    # Get menu to check tenant access
    menu = db.get(Menu, item.menu_id)
    if current_user.role != UserRole.SUPER_ADMIN and menu.tenant_id != current_user.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    db.delete(item)
    db.commit()
    
    return {"message": "Menu item deleted successfully"}
