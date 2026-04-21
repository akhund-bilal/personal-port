"""
FastAPI Application - Main entry point
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from app.core.config import settings
from app.db.database import engine, Base, get_db
from app.api.v1.router import api_router
from app.utils.websocket_manager import manager
from app.dependencies import get_current_user
from app.db.models import User
from app.services.auth_service import AuthService

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler - startup and shutdown events"""
    # Startup
    logger.info("Starting RestoFlow API...")
    
    # Create database tables
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables created")
    
    # Create super admin user
    from sqlalchemy.orm import Session
    db = SessionLocal()
    try:
        AuthService.create_super_admin(db)
        logger.info("Super admin user created (admin@restoflow.com / admin123)")
    except Exception as e:
        logger.error(f"Error creating super admin: {e}")
    finally:
        db.close()
    
    yield
    
    # Shutdown
    logger.info("Shutting down RestoFlow API...")


# Import SessionLocal for startup
from app.db.database import SessionLocal

# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
## RestoFlow API

Multi-tenant Restaurant SaaS Platform API

### Features

* **Authentication** - JWT-based auth with role-based access control
* **Order Management** - Complete order lifecycle from placement to delivery
* **Menu Management** - CRUD operations for menus and menu items
* **Real-time Updates** - WebSocket support for live order tracking
* **Multi-tenancy** - Logical isolation between restaurants

### Roles

* **Super Admin** - Platform administrator
* **Tenant Admin** - Restaurant owner/manager
* **Staff** - Restaurant staff
* **Kitchen Staff** - Kitchen operators
* **Rider** - Delivery personnel
* **Waiter** - Wait staff
* **Customer** - End customers

    """,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API router
app.include_router(api_router, prefix=settings.API_PREFIX)


@app.get("/")
async def root():
    """Root endpoint - API health check"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


@app.websocket("/ws/{tenant_id}/{user_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    tenant_id: int,
    user_id: int,
    room: str = None
):
    """
    WebSocket endpoint for real-time updates.
    
    Connect to receive live order updates and notifications.
    Room parameter can be used to join specific rooms (e.g., 'kitchen').
    """
    await manager.connect(websocket, tenant_id, user_id, room)
    
    try:
        while True:
            # Keep connection alive and handle incoming messages
            data = await websocket.receive_text()
            
            # Echo back for ping/pong
            await websocket.send_json({
                "type": "pong",
                "data": data
            })
    
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        logger.info(f"WebSocket disconnected: tenant={tenant_id}, user={user_id}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
