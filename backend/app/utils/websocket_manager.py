"""
WebSocket Manager for real-time updates
Handles order updates, notifications, and live tracking
"""

from typing import Dict, List, Optional
from fastapi import WebSocket
import json
import asyncio


class ConnectionManager:
    """Manages WebSocket connections for real-time communication"""
    
    def __init__(self):
        # Store active connections by tenant_id and user_id
        self.active_connections: Dict[int, Dict[int, WebSocket]] = {}
        # Store connections by room (e.g., kitchen, admin)
        self.rooms: Dict[str, List[WebSocket]] = {}
    
    async def connect(
        self, 
        websocket: WebSocket, 
        tenant_id: int, 
        user_id: int,
        room: Optional[str] = None
    ):
        """Accept and register a new WebSocket connection"""
        await websocket.accept()
        
        # Register connection
        if tenant_id not in self.active_connections:
            self.active_connections[tenant_id] = {}
        
        self.active_connections[tenant_id][user_id] = websocket
        
        # Add to room if specified
        if room:
            if room not in self.rooms:
                self.rooms[room] = []
            self.rooms[room].append(websocket)
    
    def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection"""
        # Find and remove from active connections
        for tenant_id, users in self.active_connections.items():
            for user_id, ws in list(users.items()):
                if ws == websocket:
                    del users[user_id]
        
        # Remove from rooms
        for room, connections in self.rooms.items():
            if websocket in connections:
                connections.remove(websocket)
    
    async def send_personal_message(self, message: dict, websocket: WebSocket):
        """Send a message to a specific connection"""
        try:
            await websocket.send_json(message)
        except Exception as e:
            print(f"Error sending message: {e}")
            self.disconnect(websocket)
    
    async def broadcast_to_tenant(self, message: dict, tenant_id: int):
        """Broadcast a message to all users in a tenant"""
        if tenant_id in self.active_connections:
            for websocket in self.active_connections[tenant_id].values():
                try:
                    await websocket.send_json(message)
                except Exception:
                    self.disconnect(websocket)
    
    async def broadcast_to_room(self, message: dict, room: str):
        """Broadcast a message to all users in a room"""
        if room in self.rooms:
            disconnected = []
            for websocket in self.rooms[room]:
                try:
                    await websocket.send_json(message)
                except Exception:
                    disconnected.append(websocket)
            
            # Clean up disconnected clients
            for ws in disconnected:
                self.disconnect(ws)
    
    async def send_order_update(
        self, 
        tenant_id: int, 
        order_id: int, 
        status: str,
        order_data: Optional[dict] = None
    ):
        """Send order status update to relevant users"""
        message = {
            "type": "order_update",
            "order_id": order_id,
            "status": status,
            "data": order_data or {}
        }
        
        # Send to all tenant users
        await self.broadcast_to_tenant(message, tenant_id)
        
        # Also send to kitchen room if exists
        kitchen_room = f"kitchen_{tenant_id}"
        await self.broadcast_to_room(message, kitchen_room)
    
    async def send_notification(
        self,
        tenant_id: int,
        user_id: int,
        title: str,
        message: str,
        notification_type: str = "system",
        data: Optional[dict] = None
    ):
        """Send notification to specific user"""
        payload = {
            "type": "notification",
            "title": title,
            "message": message,
            "notification_type": notification_type,
            "data": data or {}
        }
        
        # Try to send to specific user
        if tenant_id in self.active_connections:
            if user_id in self.active_connections[tenant_id]:
                await self.send_personal_message(
                    payload, 
                    self.active_connections[tenant_id][user_id]
                )


# Global connection manager instance
manager = ConnectionManager()
