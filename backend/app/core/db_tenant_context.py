"""
Database Session Manager with Tenant Context

Integrates PostgreSQL RLS with FastAPI by setting tenant context
on every database session. This ensures RLS policies are enforced.
"""

from functools import wraps
from typing import Optional, Callable
from contextlib import contextmanager
import logging
from uuid import UUID

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

logger = logging.getLogger(__name__)


class TenantContextManager:
    """
    Manages PostgreSQL tenant context for RLS enforcement.
    
    Usage:
        with tenant_context(session, tenant_id, role):
            # All queries in this block respect RLS
            orders = session.query(Order).all()
    """
    
    def __init__(self, db_url: str):
        self.db_url = db_url
        self.engine = create_engine(
            db_url,
            poolclass=StaticPool,  # Important for session-level settings
            echo=False
        )
        
        # Register event listener to set tenant on every connection
        @event.listens_for(self.engine, "connect")
        def set_tenant_on_connect(dbapi_connection, connection_record):
            """Set default tenant context on new connections."""
            cursor = dbapi_connection.cursor()
            try:
                # Set empty tenant by default (will be overridden)
                cursor.execute("SET app.tenant_id TO ''")
                cursor.execute("SET app.user_role TO 'customer'")
            except Exception as e:
                logger.warning(f"Could not set tenant context on connect: {e}")
            finally:
                cursor.close()
        
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine
        )
    
    def get_session(self) -> Session:
        """Get a new database session."""
        return self.SessionLocal()
    
    @contextmanager
    def tenant_context(self, session: Session, tenant_id: str | UUID, role: str = 'customer'):
        """
        Context manager to set tenant context for a session.
        
        Args:
            session: SQLAlchemy session
            tenant_id: Tenant UUID
            role: User role (superadmin, admin, staff, etc.)
        
        Usage:
            with db_manager.tenant_context(session, tenant_id, 'admin'):
                # All queries here respect RLS
                orders = session.query(Order).all()
        """
        tenant_str = str(tenant_id)
        
        try:
            # Set tenant context for this session
            session.execute(text(f"SET LOCAL app.tenant_id TO '{tenant_str}'"))
            session.execute(text(f"SET LOCAL app.user_role TO '{role}'"))
            
            # Verify context is set
            result = session.execute(text("SELECT current_setting('app.tenant_id')"))
            current_tenant = result.scalar()
            
            if current_tenant != tenant_str:
                raise ValueError(f"Failed to set tenant context: expected {tenant_str}, got {current_tenant}")
            
            logger.debug(f"Tenant context set: {tenant_str} ({role})")
            
            yield session
            
        except Exception as e:
            logger.error(f"Error in tenant context: {e}")
            session.rollback()
            raise
        finally:
            # Reset context (LOCAL settings auto-reset on transaction end)
            pass
    
    def verify_tenant_isolation(self, session: Session) -> bool:
        """
        Verify that RLS is working correctly.
        Returns True if tenant context is properly set.
        """
        try:
            result = session.execute(text("SELECT verify_tenant_isolation()"))
            return result.scalar() is True
        except Exception as e:
            logger.error(f"Tenant isolation verification failed: {e}")
            return False


# Global instance (initialized in app startup)
_db_context: Optional[TenantContextManager] = None


def init_db_context(db_url: str) -> TenantContextManager:
    """Initialize the database context manager."""
    global _db_context
    _db_context = TenantContextManager(db_url)
    logger.info(f"Database context manager initialized with RLS support")
    return _db_context


def get_db_context() -> TenantContextManager:
    """Get the database context manager."""
    if _db_context is None:
        raise RuntimeError("Database context not initialized. Call init_db_context first.")
    return _db_context


def tenant_aware_query(func: Callable):
    """
    Decorator to make a function automatically tenant-aware.
    
    Expects function to have 'tenant_id' and optionally 'role' parameters.
    Sets tenant context before executing the function.
    
    Usage:
        @tenant_aware_query
        def get_orders(tenant_id, role='customer'):
            # Automatically runs with tenant context
            ...
    """
    @wraps(func)
    def wrapper(*args, **kwargs):
        tenant_id = kwargs.get('tenant_id') or kwargs.get('tenant_id', args[0] if args else None)
        role = kwargs.get('role', 'customer')
        
        if not tenant_id:
            raise ValueError("tenant_id is required for tenant-aware queries")
        
        db_ctx = get_db_context()
        session = db_ctx.get_session()
        
        try:
            with db_ctx.tenant_context(session, tenant_id, role):
                # Inject session into kwargs
                kwargs['db_session'] = session
                return func(*args, **kwargs)
        finally:
            session.close()
    
    return wrapper


# Dependency for FastAPI
def get_db_session() -> Session:
    """
    FastAPI dependency to get database session.
    Use with Depends() in route handlers.
    """
    db_ctx = get_db_context()
    session = db_ctx.get_session()
    try:
        yield session
    finally:
        session.close()


# Middleware to set tenant context from JWT/token
class TenantContextMiddleware:
    """
    FastAPI middleware to extract tenant from JWT and set DB context.
    
    Add to your app:
        app.add_middleware(TenantContextMiddleware)
    """
    
    def __init__(self, app):
        self.app = app
    
    async def __call__(self, scope, receive, send):
        # Extract tenant from request (JWT, header, etc.)
        # This is a simplified example - integrate with your auth system
        
        if scope["type"] == "http":
            # Get tenant from headers (set by auth middleware)
            headers = dict(scope.get("headers", []))
            tenant_id = headers.get(b"x-tenant-id", b"").decode()
            user_role = headers.get(b"x-user-role", b"customer").decode()
            
            if tenant_id:
                # Store in request state for route handlers
                scope["state"]["tenant_id"] = tenant_id
                scope["state"]["user_role"] = user_role
        
        await self.app(scope, receive, send)
