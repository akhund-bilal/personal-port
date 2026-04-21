"""
API v1 Router - Combines all endpoint routers
"""

from fastapi import APIRouter
from app.api.v1.endpoints import auth, orders, menus

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(auth.router)
api_router.include_router(orders.router)
api_router.include_router(menus.router)
