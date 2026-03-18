"""
WebSocket endpoints for real-time weather data updates.
"""

import asyncio
import json
import logging
from typing import List, Dict, Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse

from ..db import AsyncSessionLocal


logger = logging.getLogger(__name__)
router = APIRouter()


class ConnectionManager:
    """Manages WebSocket connections for real-time updates."""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self._lock = asyncio.Lock()
    
    async def connect(self, websocket: WebSocket):
        """Accept and store a WebSocket connection."""
        await websocket.accept()
        async with self._lock:
            self.active_connections.append(websocket)
        logger.info(f"WebSocket connected. Total connections: {len(self.active_connections)}")
    
    async def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection."""
        async with self._lock:
            if websocket in self.active_connections:
                self.active_connections.remove(websocket)
        logger.info(f"WebSocket disconnected. Total connections: {len(self.active_connections)}")
    
    async def send_personal_message(self, websocket: WebSocket, message: Dict[str, Any]):
        """Send a message to a specific WebSocket."""
        try:
            await websocket.send_text(json.dumps(message))
        except Exception as e:
            logger.error(f"Error sending personal message: {e}")
    
    async def broadcast(self, message: Dict[str, Any]):
        """Broadcast a message to all connected WebSockets."""
        if not self.active_connections:
            return
        
        disconnected = []
        async with self._lock:
            # Create a copy to avoid modification during iteration
            connections = self.active_connections.copy()
            
            for connection in connections:
                try:
                    await connection.send_text(json.dumps(message))
                except Exception as e:
                    logger.error(f"Error broadcasting to connection: {e}")
                    disconnected.append(connection)
            
            # Remove disconnected connections
            for connection in disconnected:
                if connection in self.active_connections:
                    self.active_connections.remove(connection)
        
        logger.info(f"Broadcasted message to {len(connections)} connections")
    
    async def get_stats_snapshot(self) -> Dict[str, Any]:
        """Get current stats snapshot to send to new connections."""
        try:
            from pipeline.models import WeatherRecord, PipelineRun
            from sqlalchemy import select, desc, func
            
            async with AsyncSessionLocal() as session:
                # Get latest weather per city
                latest_result = await session.execute(
                    select(
                        WeatherRecord.city,
                        WeatherRecord.temperature,
                        WeatherRecord.humidity,
                        WeatherRecord.wind_speed,
                        WeatherRecord.recorded_at
                    )
                    .distinct(WeatherRecord.city)
                    .order_by(WeatherRecord.city, desc(WeatherRecord.recorded_at))
                )
                
                latest_weather = []
                for row in latest_result:
                    latest_weather.append({
                        "city": row.city,
                        "temperature": row.temperature,
                        "humidity": row.humidity,
                        "wind_speed": row.wind_speed,
                        "recorded_at": row.recorded_at.isoformat() if row.recorded_at else None,
                    })
                
                # Get last pipeline run
                run_result = await session.execute(
                    select(PipelineRun)
                    .order_by(desc(PipelineRun.started_at))
                    .limit(1)
                )
                run = run_result.scalar_one_or_none()
                
                last_pipeline_run = None
                if run:
                    last_pipeline_run = {
                        "status": run.status,
                        "started_at": run.started_at.isoformat(),
                        "duration_seconds": (
                            (run.finished_at - run.started_at).total_seconds()
                            if run.finished_at else None
                        ),
                        "rows_loaded": run.rows_loaded,
                        "rows_failed": run.rows_failed,
                    }
                
                return {
                    "type": "stats_update",
                    "latest_weather": latest_weather,
                    "last_pipeline_run": last_pipeline_run,
                    "connected_clients": len(self.active_connections),
                }
                
        except Exception as e:
            logger.error(f"Error getting stats snapshot: {e}")
            return {
                "type": "error",
                "message": str(e),
            }


# Global connection manager
manager = ConnectionManager()


@router.websocket("/ws/live")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time updates.
    """
    await manager.connect(websocket)
    
    # Send initial stats snapshot
    initial_stats = await manager.get_stats_snapshot()
    await manager.send_personal_message(websocket, initial_stats)
    
    # Start ping task
    ping_task = asyncio.create_task(ping_client(websocket))
    
    try:
        while True:
            # Wait for messages (though we don't expect any from client)
            await websocket.receive_text()
            
    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        # Cancel ping task
        ping_task.cancel()
        try:
            await ping_task
        except asyncio.CancelledError:
            pass
        
        await manager.disconnect(websocket)


async def ping_client(websocket: WebSocket):
    """
    Send ping messages every 30 seconds to keep connection alive.
    """
    try:
        while True:
            await asyncio.sleep(30)
            try:
                await websocket.send_text(json.dumps({"type": "ping"}))
            except Exception:
                # Connection likely closed
                break
    except asyncio.CancelledError:
        # Task was cancelled (normal shutdown)
        pass
    except Exception as e:
        logger.error(f"Ping task error: {e}")


async def notify_pipeline_complete(run_info: Dict[str, Any]):
    """
    Notify all connected clients when a pipeline run completes.
    """
    message = {
        "type": "pipeline_completed",
        "run_info": run_info,
    }
    await manager.broadcast(message)


async def notify_stats_update():
    """
    Broadcast updated stats to all connected clients.
    """
    stats = await manager.get_stats_snapshot()
    await manager.broadcast(stats)


@router.get("/ws/test")
async def websocket_test_page():
    """
    Simple WebSocket test page.
    """
    html_content = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>WebSocket Test</title>
        <meta charset="utf-8">
    </head>
    <body>
        <h1>Weather Pipeline WebSocket Test</h1>
        <div id="messages"></div>
        <script>
            const ws = new WebSocket('ws://localhost:8000/api/v1/ws/live');
            
            ws.onmessage = function(event) {
                const data = JSON.parse(event.data);
                const messages = document.getElementById('messages');
                
                const messageDiv = document.createElement('div');
                messageDiv.style.margin = '10px 0';
                messageDiv.style.padding = '10px';
                messageDiv.style.border = '1px solid #ccc';
                messageDiv.style.borderRadius = '5px';
                messageDiv.style.backgroundColor = '#f9f9f9';
                
                if (data.type === 'ping') {
                    messageDiv.innerHTML = '<strong>Ping received</strong>';
                } else {
                    messageDiv.innerHTML = '<pre>' + JSON.stringify(data, null, 2) + '</pre>';
                }
                
                messages.appendChild(messageDiv);
                messages.scrollTop = messages.scrollHeight;
            };
            
            ws.onopen = function(event) {
                console.log('WebSocket connected');
            };
            
            ws.onclose = function(event) {
                console.log('WebSocket disconnected');
            };
            
            ws.onerror = function(error) {
                console.error('WebSocket error:', error);
            };
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)
