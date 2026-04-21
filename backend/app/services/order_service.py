"""
Order Management Service - Complete order lifecycle management
"""

from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from datetime import datetime, timedelta
import random
import string
from app.db.models import (
    Order, OrderItem, OrderStatus, Payment, PaymentStatus, 
    PaymentMethod, Delivery, User, MenuItem, Notification
)
from app.schemas import OrderCreate, OrderUpdate


class OrderService:
    """Service for managing orders through their complete lifecycle"""
    
    @staticmethod
    def generate_order_number() -> str:
        """Generate unique order number"""
        timestamp = datetime.now().strftime("%Y%m%d")
        random_suffix = ''.join(random.choices(string.digits, k=6))
        return f"ORD-{timestamp}-{random_suffix}"
    
    @staticmethod
    def create_order(db: Session, order_data: OrderCreate, tenant_id: int) -> Order:
        """Create a new order with items"""
        # Create order
        db_order = Order(
            tenant_id=tenant_id,
            customer_id=order_data.customer_id,
            waiter_id=order_data.waiter_id,
            table_id=order_data.table_id,
            order_number=OrderService.generate_order_number(),
            order_type=order_data.order_type,
            subtotal=order_data.subtotal,
            tax_amount=order_data.tax_amount,
            delivery_fee=order_data.delivery_fee,
            discount_amount=order_data.discount_amount,
            total_amount=order_data.total_amount,
            special_instructions=order_data.special_instructions,
            delivery_address=order_data.delivery_address,
            delivery_latitude=order_data.delivery_latitude,
            delivery_longitude=order_data.delivery_longitude,
            status=OrderStatus.PENDING,
        )
        
        db.add(db_order)
        db.flush()  # Get order ID before committing
        
        # Create order items
        for item_data in order_data.items:
            menu_item = db.get(MenuItem, item_data.menu_item_id)
            if not menu_item:
                raise ValueError(f"Menu item {item_data.menu_item_id} not found")
            
            db_order_item = OrderItem(
                order_id=db_order.id,
                menu_item_id=item_data.menu_item_id,
                quantity=item_data.quantity,
                unit_price=menu_item.price,
                customizations=item_data.customizations,
                special_notes=item_data.special_notes,
                status=OrderStatus.PENDING,
            )
            db.add(db_order_item)
        
        db.commit()
        db.refresh(db_order)
        
        # Create notification for kitchen/admin
        OrderService._create_notification(
            db=db,
            tenant_id=tenant_id,
            user_id=None,  # Will be sent to all admins
            title="New Order Received",
            message=f"Order {db_order.order_number} has been placed",
            notification_type="order_update",
            data={"order_id": db_order.id, "order_number": db_order.order_number}
        )
        
        return db_order
    
    @staticmethod
    def get_order(db: Session, order_id: int) -> Optional[Order]:
        """Get order by ID with items"""
        order = db.get(Order, order_id)
        if order:
            # Load items
            order.items = db.execute(
                select(OrderItem).where(OrderItem.order_id == order_id)
            ).scalars().all()
        return order
    
    @staticmethod
    def get_orders_by_tenant(
        db: Session, 
        tenant_id: int, 
        status: Optional[OrderStatus] = None,
        limit: int = 50,
        offset: int = 0
    ) -> List[Order]:
        """Get orders filtered by tenant and optionally by status"""
        query = select(Order).where(Order.tenant_id == tenant_id)
        
        if status:
            query = query.where(Order.status == status)
        
        query = query.order_by(Order.created_at.desc()).limit(limit).offset(offset)
        
        orders = db.execute(query).scalars().all()
        
        # Load items for each order
        for order in orders:
            order.items = db.execute(
                select(OrderItem).where(OrderItem.order_id == order.id)
            ).scalars().all()
        
        return orders
    
    @staticmethod
    def update_order_status(
        db: Session, 
        order_id: int, 
        new_status: OrderStatus,
        user_id: Optional[int] = None
    ) -> Optional[Order]:
        """Update order status with state machine validation"""
        order = db.get(Order, order_id)
        if not order:
            return None
        
        # Validate state transitions
        valid_transitions = {
            OrderStatus.PENDING: [OrderStatus.ACCEPTED, OrderStatus.REJECTED, OrderStatus.CANCELLED],
            OrderStatus.ACCEPTED: [OrderStatus.PREPARING],
            OrderStatus.PREPARING: [OrderStatus.READY],
            OrderStatus.READY: [OrderStatus.ASSIGNED_TO_RIDER],
            OrderStatus.ASSIGNED_TO_RIDER: [OrderStatus.PICKED_UP],
            OrderStatus.PICKED_UP: [OrderStatus.IN_TRANSIT],
            OrderStatus.IN_TRANSIT: [OrderStatus.DELIVERED],
        }
        
        current_status = order.status
        if current_status in valid_transitions:
            if new_status not in valid_transitions[current_status]:
                raise ValueError(
                    f"Invalid status transition from {current_status.value} to {new_status.value}"
                )
        
        old_status = order.status
        order.status = new_status
        
        # Set timestamps based on status
        if new_status == OrderStatus.DELIVERED:
            order.completed_at = datetime.utcnow()
            order.actual_delivery_time = datetime.utcnow()
        elif new_status == OrderStatus.PREPARING:
            # Set estimated preparation time
            order.estimated_preparation_time = 15  # Default 15 minutes
            order.estimated_delivery_time = datetime.utcnow() + timedelta(minutes=15)
        
        db.commit()
        db.refresh(order)
        
        # Create notification
        status_messages = {
            OrderStatus.ACCEPTED: "Your order has been accepted",
            OrderStatus.REJECTED: "Your order has been rejected",
            OrderStatus.PREPARING: "Your order is being prepared",
            OrderStatus.READY: "Your order is ready for pickup",
            OrderStatus.ASSIGNED_TO_RIDER: "A rider has been assigned to your order",
            OrderStatus.PICKED_UP: "Your order has been picked up",
            OrderStatus.IN_TRANSIT: "Your order is on the way",
            OrderStatus.DELIVERED: "Your order has been delivered",
            OrderStatus.CANCELLED: "Your order has been cancelled",
        }
        
        if order.customer_id:
            OrderService._create_notification(
                db=db,
                tenant_id=order.tenant_id,
                user_id=order.customer_id,
                title="Order Status Update",
                message=status_messages.get(new_status, f"Order status updated to {new_status.value}"),
                notification_type="order_update",
                data={"order_id": order.id, "order_number": order.order_number}
            )
        
        return order
    
    @staticmethod
    def assign_rider_to_order(
        db: Session, 
        order_id: int, 
        rider_id: int
    ) -> Optional[Delivery]:
        """Assign a rider to an order for delivery"""
        order = db.get(Order, order_id)
        if not order:
            return None
        
        # Check if order is ready for rider assignment
        if order.status != OrderStatus.READY:
            raise ValueError("Order must be in READY status for rider assignment")
        
        # Check if delivery already exists
        existing_delivery = db.execute(
            select(Delivery).where(Delivery.order_id == order_id)
        ).scalar_one_or_none()
        
        if existing_delivery:
            raise ValueError("Order already has a delivery assigned")
        
        # Create delivery record
        delivery = Delivery(
            order_id=order_id,
            rider_id=rider_id,
            status="assigned",
        )
        
        db.add(delivery)
        
        # Update order status
        order.status = OrderStatus.ASSIGNED_TO_RIDER
        
        db.commit()
        db.refresh(delivery)
        
        # Notify rider
        OrderService._create_notification(
            db=db,
            tenant_id=order.tenant_id,
            user_id=rider_id,
            title="New Delivery Assignment",
            message=f"You have been assigned to deliver order {order.order_number}",
            notification_type="delivery_assignment",
            data={"order_id": order.id, "delivery_id": delivery.id}
        )
        
        return delivery
    
    @staticmethod
    def update_delivery_status(
        db: Session,
        delivery_id: int,
        status: str,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None
    ) -> Optional[Delivery]:
        """Update delivery status and location"""
        delivery = db.get(Delivery, delivery_id)
        if not delivery:
            return None
        
        delivery.status = status
        
        if latitude is not None:
            delivery.rider_location_lat = latitude
        if longitude is not None:
            delivery.rider_location_lng = longitude
        
        # Set timestamps based on status
        if status == "picked_up":
            delivery.picked_up_at = datetime.utcnow()
            # Update order status
            order = db.get(Order, delivery.order_id)
            if order:
                order.status = OrderStatus.PICKED_UP
        elif status == "delivered":
            delivery.delivered_at = datetime.utcnow()
            # Update order status
            order = db.get(Order, delivery.order_id)
            if order:
                order.status = OrderStatus.DELIVERED
                order.completed_at = datetime.utcnow()
        
        db.commit()
        db.refresh(delivery)
        
        return delivery
    
    @staticmethod
    def cancel_order(db: Session, order_id: int, reason: str = "") -> Optional[Order]:
        """Cancel an order"""
        order = db.get(Order, order_id)
        if not order:
            return None
        
        # Can only cancel pending or accepted orders
        if order.status not in [OrderStatus.PENDING, OrderStatus.ACCEPTED]:
            raise ValueError("Only PENDING or ACCEPTED orders can be cancelled")
        
        order.status = OrderStatus.CANCELLED
        
        db.commit()
        db.refresh(order)
        
        # Notify customer
        if order.customer_id:
            OrderService._create_notification(
                db=db,
                tenant_id=order.tenant_id,
                user_id=order.customer_id,
                title="Order Cancelled",
                message=f"Your order {order.order_number} has been cancelled",
                notification_type="order_update",
                data={"order_id": order.id, "reason": reason}
            )
        
        return order
    
    @staticmethod
    def _create_notification(
        db: Session,
        tenant_id: int,
        user_id: Optional[int],
        title: str,
        message: str,
        notification_type: str = "system",
        data: Optional[dict] = None
    ):
        """Create a notification record"""
        if user_id:
            notification = Notification(
                tenant_id=tenant_id,
                user_id=user_id,
                title=title,
                message=message,
                type=notification_type,
                data=data,
            )
            db.add(notification)
            db.commit()
    
    @staticmethod
    def get_order_statistics(db: Session, tenant_id: int) -> dict:
        """Get order statistics for a tenant"""
        today = datetime.utcnow().date()
        
        # Total orders
        total_orders = db.execute(
            select(func.count(Order.id)).where(Order.tenant_id == tenant_id)
        ).scalar() or 0
        
        # Today's orders
        today_orders = db.execute(
            select(func.count(Order.id)).where(
                Order.tenant_id == tenant_id,
                func.date(Order.created_at) == today
            )
        ).scalar() or 0
        
        # Pending orders
        pending_orders = db.execute(
            select(func.count(Order.id)).where(
                Order.tenant_id == tenant_id,
                Order.status == OrderStatus.PENDING
            )
        ).scalar() or 0
        
        # Total revenue
        total_revenue = db.execute(
            select(func.sum(Order.total_amount)).where(
                Order.tenant_id == tenant_id,
                Order.status == OrderStatus.DELIVERED
            )
        ).scalar() or 0.0
        
        # Today's revenue
        today_revenue = db.execute(
            select(func.sum(Order.total_amount)).where(
                Order.tenant_id == tenant_id,
                func.date(Order.created_at) == today,
                Order.status == OrderStatus.DELIVERED
            )
        ).scalar() or 0.0
        
        return {
            "total_orders": total_orders,
            "today_orders": today_orders,
            "pending_orders": pending_orders,
            "total_revenue": total_revenue,
            "today_revenue": today_revenue,
        }
