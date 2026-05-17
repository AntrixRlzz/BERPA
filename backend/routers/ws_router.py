"""
backend/routers/ws_router.py – Endpoint WebSocket con autenticación JWT via query param.
ws://server/ws?token=<JWT>
"""
import json
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from database import get_db
from auth import get_token_from_query
from ws_manager import manager
from models import User

router   = APIRouter()
logger   = logging.getLogger("ws_router")


@router.websocket("/ws")
async def websocket_endpoint(
    ws:    WebSocket,
    token: str = Query(..., description="JWT token del cliente"),
    db:    AsyncSession = Depends(get_db),
):
    """
    Cada cliente desktop se conecta aquí con su JWT.
    El servidor emite eventos cuando cambia el inventario.
    """
    # Autenticar
    try:
        user: User = await get_token_from_query(token, db)
    except Exception:
        await ws.close(code=4001, reason="Token inválido")
        return

    await manager.connect(ws, user.id)
    logger.info(f"WS conectado: {user.username} ({user.id})  "
                f"total={manager.total_connections}")

    # Enviar estado inicial al cliente recién conectado
    await manager.send_to_user(user.id, "connected", {
        "message":   f"Bienvenido {user.name}",
        "connected": manager.total_connections,
    })

    try:
        while True:
            # Escuchar mensajes del cliente (ping/pong o comandos futuros)
            raw = await ws.receive_text()
            try:
                data = json.loads(raw)
                if data.get("type") == "ping":
                    await ws.send_text(json.dumps({"type": "pong"}))
            except json.JSONDecodeError:
                pass

    except WebSocketDisconnect:
        manager.disconnect(ws, user.id)
        logger.info(f"WS desconectado: {user.username}  "
                    f"total={manager.total_connections}")
