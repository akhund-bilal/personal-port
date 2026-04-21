"""
Pydantic Schemas for API request/response validation
"""

from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


# ============== Enums ==============

class UserRoleEnum(str, Enum):
    SUPER_ADMIN = "super_admin"
    TENANT_ADMIN = "tenant_admin"
    STAFF = "staff"
    KITCHEN_STAFF = "kitchen_staff"
    RIDER = "rider"
    WAITER = "waiter"
    CUSTOMER = "customer"


class OrderStatusEnum(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    PREPARING = "preparing"
    READY = "ready"
    ASSIGNED_TO_RIDER = "assigned_to_rider"
    PICKED_UP = "picked_up"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class PaymentStatusEnum(str, Enum):
    PENDING = "pending"
    PAID = "paid"
    FAILED = "failed"
    REFUNDED = "refunded"


class PaymentMethodEnum(str, Enum):
    CASH = "cash"
    CARD = "card"
    WALLET = "wallet"
    JAZZCASH = "jazzcash"
    EASYPAISA = "easypaisa"
    STRIPE = "stripe"


class MenuItemCategoryEnum(str, Enum):
    APPETIZER = "appetizer"
    MAIN_COURSE = "main_course"
    DESSERT = "dessert"
    BEVERAGE = "beverage"
    SIDE = "side"


# ============== Shared Schemas ==============

class BaseSchema(BaseModel):
    """Base schema with common configuration"""
    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    """JWT Token response"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """Decoded token data"""
    user_id: Optional[int] = None
    email: Optional[str] = None
    role: Optional[str] = None
    tenant_id: Optional[int] = None


# ============== Tenant Schemas ==============

class TenantCreate(BaseSchema):
    name: str
    slug: str
    email: EmailStr
    phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    country: str = "Pakistan"
    logo_url: Optional[str] = None


class TenantUpdate(BaseSchema):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    logo_url: Optional[str] = None
    is_active: Optional[bool] = None


class TenantResponse(BaseSchema):
    id: int
    name: str
    slug: str
    email: str
    phone: Optional[str]
    address: Optional[str]
    city: Optional[str]
    country: str
    logo_url: Optional[str]
    is_active: bool
    subscription_plan: str
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============== User Schemas ==============

class UserCreate(BaseSchema):
    email: EmailStr
    password: str = Field(..., min_length=6)
    full_name: str
    phone: Optional[str] = None
    role: UserRoleEnum = UserRoleEnum.CUSTOMER
    tenant_id: Optional[int] = None


class UserLogin(BaseSchema):
    email: EmailStr
    password: str


class UserUpdate(BaseSchema):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    is_active: Optional[bool] = None


class UserResponse(BaseSchema):
    id: int
    email: str
    full_name: str
    phone: Optional[str]
    role: UserRoleEnum
    is_active: bool
    is_verified: bool
    avatar_url: Optional[str]
    tenant_id: Optional[int]
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============== Menu Schemas ==============

class MenuCreate(BaseSchema):
    name: str
    description: Optional[str] = None
    tenant_id: int


class MenuUpdate(BaseSchema):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class MenuResponse(BaseSchema):
    id: int
    name: str
    description: Optional[str]
    tenant_id: int
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============== MenuItem Schemas ==============

class MenuItemCreate(BaseSchema):
    menu_id: int
    name: str
    description: Optional[str] = None
    category: MenuItemCategoryEnum = MenuItemCategoryEnum.MAIN_COURSE
    price: float = Field(..., gt=0)
    image_url: Optional[str] = None
    is_available: bool = True
    is_featured: bool = False
    preparation_time_minutes: int = 15
    customizations: Optional[Dict[str, Any]] = None


class MenuItemUpdate(BaseSchema):
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[MenuItemCategoryEnum] = None
    price: Optional[float] = Field(None, gt=0)
    image_url: Optional[str] = None
    is_available: Optional[bool] = None
    is_featured: Optional[bool] = None
    preparation_time_minutes: Optional[int] = None
    customizations: Optional[Dict[str, Any]] = None


class MenuItemResponse(BaseSchema):
    id: int
    menu_id: int
    name: str
    description: Optional[str]
    category: MenuItemCategoryEnum
    price: float
    image_url: Optional[str]
    is_available: bool
    is_featured: bool
    preparation_time_minutes: int
    customizations: Optional[Dict[str, Any]]
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============== Table Schemas ==============

class TableCreate(BaseSchema):
    tenant_id: int
    table_number: str
    capacity: int = 4
    location: Optional[str] = None


class TableUpdate(BaseSchema):
    table_number: Optional[str] = None
    capacity: Optional[int] = None
    location: Optional[str] = None
    is_active: Optional[bool] = None


class TableResponse(BaseSchema):
    id: int
    tenant_id: int
    table_number: str
    capacity: int
    location: Optional[str]
    is_active: bool
    qr_code: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============== Order Schemas ==============

class OrderItemCreate(BaseSchema):
    menu_item_id: int
    quantity: int = Field(..., ge=1)
    customizations: Optional[Dict[str, Any]] = None
    special_notes: Optional[str] = None


class OrderCreate(BaseSchema):
    customer_id: Optional[int] = None
    waiter_id: Optional[int] = None
    table_id: Optional[int] = None
    order_type: str = "delivery"
    items: List[OrderItemCreate]
    subtotal: float
    tax_amount: float = 0.0
    delivery_fee: float = 0.0
    discount_amount: float = 0.0
    total_amount: float
    special_instructions: Optional[str] = None
    delivery_address: Optional[str] = None
    delivery_latitude: Optional[float] = None
    delivery_longitude: Optional[float] = None


class OrderUpdate(BaseSchema):
    status: Optional[OrderStatusEnum] = None
    special_instructions: Optional[str] = None


class OrderItemResponse(BaseSchema):
    id: int
    order_id: int
    menu_item_id: int
    quantity: int
    unit_price: float
    customizations: Optional[Dict[str, Any]]
    special_notes: Optional[str]
    status: OrderStatusEnum
    created_at: datetime
    
    class Config:
        from_attributes = True


class OrderResponse(BaseSchema):
    id: int
    tenant_id: int
    customer_id: Optional[int]
    waiter_id: Optional[int]
    table_id: Optional[int]
    order_number: str
    status: OrderStatusEnum
    order_type: str
    subtotal: float
    tax_amount: float
    delivery_fee: float
    discount_amount: float
    total_amount: float
    special_instructions: Optional[str]
    delivery_address: Optional[str]
    delivery_latitude: Optional[float]
    delivery_longitude: Optional[float]
    estimated_preparation_time: Optional[int]
    estimated_delivery_time: Optional[datetime]
    actual_delivery_time: Optional[datetime]
    customer_signature: Optional[str]
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]
    items: List[OrderItemResponse] = []
    
    class Config:
        from_attributes = True


# ============== Payment Schemas ==============

class PaymentCreate(BaseSchema):
    order_id: int
    amount: float
    payment_method: PaymentMethodEnum


class PaymentUpdate(BaseSchema):
    payment_status: Optional[PaymentStatusEnum] = None
    transaction_id: Optional[str] = None


class PaymentResponse(BaseSchema):
    id: int
    order_id: int
    amount: float
    payment_method: PaymentMethodEnum
    payment_status: PaymentStatusEnum
    transaction_id: Optional[str]
    paid_at: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============== Delivery Schemas ==============

class DeliveryCreate(BaseSchema):
    order_id: int
    rider_id: int


class DeliveryUpdate(BaseSchema):
    status: Optional[str] = None
    rider_location_lat: Optional[float] = None
    rider_location_lng: Optional[float] = None


class DeliveryResponse(BaseSchema):
    id: int
    order_id: int
    rider_id: int
    status: str
    picked_up_at: Optional[datetime]
    delivered_at: Optional[datetime]
    rider_location_lat: Optional[float]
    rider_location_lng: Optional[float]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# ============== Notification Schemas ==============

class NotificationCreate(BaseSchema):
    tenant_id: int
    user_id: int
    title: str
    message: str
    type: Optional[str] = "system"
    data: Optional[Dict[str, Any]] = None


class NotificationResponse(BaseSchema):
    id: int
    tenant_id: int
    user_id: int
    title: str
    message: str
    type: str
    is_read: bool
    data: Optional[Dict[str, Any]]
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============== Analytics Schemas ==============

class AnalyticsResponse(BaseSchema):
    id: int
    tenant_id: int
    date: datetime
    total_orders: int
    total_revenue: float
    total_customers: int
    average_order_value: float
    peak_hour: Optional[int]
    cancelled_orders: int
    created_at: datetime
    
    class Config:
        from_attributes = True


class AnalyticsSummary(BaseSchema):
    total_orders: int
    total_revenue: float
    total_customers: int
    average_order_value: float
    today_orders: int
    today_revenue: float
    pending_orders: int
    completed_orders: int
