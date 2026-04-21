"""
Orders API Endpoints - Complete order management
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.db.database import get_db
from app.schemas import (
    OrderCreate, OrderResponse, OrderUpdate, 
    OrderStatusEnum, DeliveryCreate, DeliveryResponse
)
from app.services.order_service import OrderService
from app.dependencies import get_current_user, get_tenant_id_from_user
from app.db.models import User, UserRole, Order, OrderStatus

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("/", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
def create_order(
    order_data: OrderCreate,
    db: Session = Depends(get_db),
    tenant_id: int = Depends(get_tenant_id_from_user),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new order.
    
    - **items**: List of order items with menu_item_id and quantity
    - **order_type**: delivery, pickup, or dine_in
    - **total_amount**: Final amount including taxes and fees
    - **delivery_address**: Required for delivery orders
    """
    # Set customer_id if not provided and user is customer
    if not order_data.customer_id and current_user.role == UserRole.CUSTOMER:
        order_data.customer_id = current_user.id
    
    try:
        order = OrderService.create_order(db, order_data, tenant_id)
        return order
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/", response_model=List[OrderResponse])
def list_orders(
    db: Session = Depends(get_db),
    tenant_id: int = Depends(get_tenant_id_from_user),
    status_filter: Optional[OrderStatusEnum] = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user)
):
    """
    List orders for the tenant.
    
    - **status**: Filter by order status (optional)
    - **limit**: Number of results (max 100)
    - **offset**: Pagination offset
    """
    # Convert enum to model enum if provided
    model_status = None
    if status_filter:
        model_status = OrderStatus(status_filter.value)
    
    orders = OrderService.get_orders_by_tenant(
        db=db,
        tenant_id=tenant_id,
        status=model_status,
        limit=limit,
        offset=offset
    )
    
    return orders


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get details of a specific order.
    """
    order = OrderService.get_order(db, order_id)
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    # Check tenant access
    if current_user.role != UserRole.SUPER_ADMIN and order.tenant_id != current_user.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    return order


@router.patch("/{order_id}/status", response_model=OrderResponse)
def update_order_status(
    order_id: int,
    new_status: OrderStatusEnum,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Update order status.
    
    Status transitions follow a state machine:
    PENDING → ACCEPTED/REJECTED/CANCELLED
    ACCEPTED → PREPARING
    PREPARING → READY
    READY → ASSIGNED_TO_RIDER
    ASSIGNED_TO_RIDER → PICKED_UP
    PICKED_UP → IN_TRANSIT
    IN_TRANSIT → DELIVERED
    """
    order = OrderService.get_order(db, order_id)
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    # Check tenant access
    if current_user.role != UserRole.SUPER_ADMIN and order.tenant_id != current_user.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    try:
        updated_order = OrderService.update_order_status(
            db=db,
            order_id=order_id,
            new_status=OrderStatus(new_status.value),
            user_id=current_user.id
        )
        return updated_order
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{order_id}/assign-rider", response_model=DeliveryResponse)
def assign_rider(
    order_id: int,
    rider_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Assign a rider to an order for delivery.
    
    Order must be in READY status.
    Rider must exist and have RIDER role.
    """
    # Verify order exists and belongs to tenant
    order = OrderService.get_order(db, order_id)
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    # Verify rider exists
    rider = db.get(User, rider_id)
    if not rider or rider.role != UserRole.RIDER:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid rider"
        )
    
    try:
        delivery = OrderService.assign_rider_to_order(db, order_id, rider_id)
        return delivery
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/statistics/summary")
def get_order_statistics(
    db: Session = Depends(get_db),
    tenant_id: int = Depends(get_tenant_id_from_user),
    current_user: User = Depends(get_current_user)
):
    """
    Get order statistics for analytics dashboard.
    
    Returns total orders, revenue, pending orders, etc.
    """
    stats = OrderService.get_order_statistics(db, tenant_id)
    return stats


@router.delete("/{order_id}")
def cancel_order(
    order_id: int,
    reason: str = Query(..., description="Cancellation reason"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Cancel an order.
    
    Only PENDING or ACCEPTED orders can be cancelled.
    """
    order = OrderService.get_order(db, order_id)
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    # Check tenant access
    if current_user.role != UserRole.SUPER_ADMIN and order.tenant_id != current_user.tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    try:
        OrderService.cancel_order(db, order_id, reason)
        return {"message": "Order cancelled successfully"}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
