import json
from typing import Dict, List, Any
from fastapi import WebSocket
import logging

logger = logging.getLogger("uvicorn")

class ConnectionManager:
    def __init__(self):
        # Maps employee_id (int) to a list of active WebSockets
        # (An employee might have multiple tabs/devices open)
        self.active_connections: Dict[int, List[WebSocket]] = {}

    async def connect(self, employee_id: int, websocket: WebSocket):
        await websocket.accept()
        if employee_id not in self.active_connections:
            self.active_connections[employee_id] = []
        self.active_connections[employee_id].append(websocket)
        logger.info(f"Employee {employee_id} connected via WebSocket. Total connections for employee: {len(self.active_connections[employee_id])}")

    def disconnect(self, employee_id: int, websocket: WebSocket):
        if employee_id in self.active_connections:
            if websocket in self.active_connections[employee_id]:
                self.active_connections[employee_id].remove(websocket)
            if len(self.active_connections[employee_id]) == 0:
                del self.active_connections[employee_id]
        logger.info(f"Employee {employee_id} disconnected from WebSocket.")

    async def send_personal_message(self, employee_id: int, message: dict):
        """Send a JSON message to a specific employee"""
        if employee_id in self.active_connections:
            # We convert the dict to JSON string
            json_message = json.dumps(message)
            # Find connections that are active. If an error occurs, it usually means the connection dropped
            dead_sockets = []
            for connection in self.active_connections[employee_id]:
                try:
                    await connection.send_text(json_message)
                except Exception as e:
                    logger.warning(f"Failed to send to a websocket for employee {employee_id}: {e}")
                    dead_sockets.append(connection)
            
            # Clean up dead sockets
            for dead in dead_sockets:
                self.disconnect(employee_id, dead)

    async def send_multiple_messages(self, employee_ids: List[int], message: dict):
        """Send a JSON message to a specific list of employees"""
        for emp_id in employee_ids:
            await self.send_personal_message(emp_id, message)

    async def broadcast(self, message: dict):
        """Send a JSON message to all connected clients"""
        json_message = json.dumps(message)
        for employee_id in list(self.active_connections.keys()):
            dead_sockets = []
            for connection in self.active_connections[employee_id]:
                try:
                    await connection.send_text(json_message)
                except Exception as e:
                    dead_sockets.append(connection)
            
            # Clean up dead sockets
            for dead in dead_sockets:
                self.disconnect(employee_id, dead)

# Global instance
manager = ConnectionManager()
