"""
backend/ws_manager.py – Gestor de conexiones WebSocket.
Mantiene el pool de clientes conectados y emite eventos en tiempo real.
"""
import json
import logging
from datetime import datetime
from fastapi import WebSocket

logger = logging.getLogger("ws_manager")


class ConnectionManager:
    """
    Gestiona todas las conexiones WebSocket activas.
    Broadcast thread-safe para múltiples clientes simultáneos.
    """

    def __init__(self):
        # {user_id: [WebSocket, ...]}  – un usuario puede tener varias pestañas
        self._connections: dict[int, list[WebSocket]] = {}

    async def connect(self, ws: WebSocket, user_id: int) -> None:
        await ws.accept()
        self._connections.setdefault(user_id, []).append(ws)
        total = sum(len(v) for v in self._connections.values())
        logger.info(f"WS connect  user={user_id}  total_connections={total}")

    def disconnect(self, ws: WebSocket, user_id: int) -> None:
        conns = self._connections.get(user_id, [])
        if ws in conns:
            conns.remove(ws)
        if not conns:
            self._connections.pop(user_id, None)
        total = sum(len(v) for v in self._connections.values())
        logger.info(f"WS disconnect user={user_id}  total_connections={total}")

    async def broadcast(self, event: str, data: dict) -> None:
        """Envía el evento a TODOS los clientes conectados."""
        message = json.dumps({
            "event": event,
            "data":  data,
            "ts":    datetime.utcnow().isoformat(),
        }, ensure_ascii=False)

        dead: list[tuple[int, WebSocket]] = []
        for user_id, sockets in list(self._connections.items()):
            for ws in sockets:
                try:
                    await ws.send_text(message)
                except Exception:
                    dead.append((user_id, ws))

        # Limpiar conexiones muertas
        for uid, ws in dead:
            self.disconnect(ws, uid)

    async def send_to_user(self, user_id: int, event: str, data: dict) -> None:
        """Envía evento solo al usuario específico."""
        message = json.dumps({"event": event, "data": data,
                              "ts": datetime.utcnow().isoformat()})
        for ws in list(self._connections.get(user_id, [])):
            try:
                await ws.send_text(message)
            except Exception:
                self.disconnect(ws, user_id)

    @property
    def total_connections(self) -> int:
        return sum(len(v) for v in self._connections.values())


# Instancia singleton compartida por todos los routers
manager = ConnectionManager()
