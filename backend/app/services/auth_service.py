"""
Authentication Service - User registration, login, token management
"""

from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.db.models import User, Tenant, UserRole
from app.core.security import get_password_hash, verify_password, create_access_token, create_refresh_token
from app.schemas import UserCreate, UserLogin
from datetime import timedelta
from app.core.config import settings


class AuthService:
    """Service for authentication and authorization"""
    
    @staticmethod
    def register_user(db: Session, user_data: UserCreate) -> User:
        """Register a new user"""
        # Check if user already exists
        existing_user = db.execute(
            select(User).where(User.email == user_data.email)
        ).scalar_one_or_none()
        
        if existing_user:
            raise ValueError("Email already registered")
        
        # Create new user
        hashed_password = get_password_hash(user_data.password)
        db_user = User(
            email=user_data.email,
            hashed_password=hashed_password,
            full_name=user_data.full_name,
            phone=user_data.phone,
            role=user_data.role,
            tenant_id=user_data.tenant_id,
        )
        
        db.add(db_user)
        db.commit()
        db.refresh(db_user)
        
        return db_user
    
    @staticmethod
    def authenticate_user(db: Session, login_data: UserLogin) -> Optional[User]:
        """Authenticate user with email and password"""
        user = db.execute(
            select(User).where(User.email == login_data.email)
        ).scalar_one_or_none()
        
        if not user:
            return None
        
        if not verify_password(login_data.password, user.hashed_password):
            return None
        
        if not user.is_active:
            return None
        
        return user
    
    @staticmethod
    def create_tokens(user: User) -> dict:
        """Create access and refresh tokens for user"""
        token_data = {
            "user_id": user.id,
            "email": user.email,
            "role": user.role.value,
            "tenant_id": user.tenant_id,
        }
        
        access_token = create_access_token(token_data)
        refresh_token = create_refresh_token(token_data)
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
        }
    
    @staticmethod
    def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
        """Get user by ID"""
        return db.get(User, user_id)
    
    @staticmethod
    def get_user_by_email(db: Session, email: str) -> Optional[User]:
        """Get user by email"""
        return db.execute(
            select(User).where(User.email == email)
        ).scalar_one_or_none()
    
    @staticmethod
    def update_user(db: Session, user_id: int, update_data: dict) -> Optional[User]:
        """Update user information"""
        user = db.get(User, user_id)
        
        if not user:
            return None
        
        for key, value in update_data.items():
            if hasattr(user, key) and value is not None:
                setattr(user, key, value)
        
        db.commit()
        db.refresh(user)
        
        return user
    
    @staticmethod
    def create_super_admin(db: Session) -> User:
        """Create initial super admin user"""
        # Check if super admin exists
        existing = db.execute(
            select(User).where(User.role == UserRole.SUPER_ADMIN)
        ).scalar_one_or_none()
        
        if existing:
            return existing
        
        # Create default tenant if not exists
        tenant = db.execute(
            select(Tenant).where(Tenant.slug == "platform")
        ).scalar_one_or_none()
        
        if not tenant:
            tenant = Tenant(
                name="RestoFlow Platform",
                slug="platform",
                email="admin@restoflow.com",
                country="Pakistan",
            )
            db.add(tenant)
            db.commit()
            db.refresh(tenant)
        
        # Create super admin
        hashed_password = get_password_hash("admin123")
        super_admin = User(
            email="admin@restoflow.com",
            hashed_password=hashed_password,
            full_name="Platform Administrator",
            role=UserRole.SUPER_ADMIN,
            tenant_id=tenant.id,
            is_verified=True,
        )
        
        db.add(super_admin)
        db.commit()
        db.refresh(super_admin)
        
        return super_admin
