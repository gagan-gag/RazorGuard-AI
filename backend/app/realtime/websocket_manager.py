"""
RazorGuard AI — WebSocket Connection Manager
Thread-safe multi-client WebSocket manager with heartbeat and safe broadcast.

Design:
- Each client is identified by a server-assigned UUID (connection_id).
- An asyncio.Lock serialises read/write access to the connection registry.
- Broadcast failures are silently cleaned up — one bad client never blocks others.
- Heartbeat task fires every 30 s and auto-cleans stale connections.
- Nothing in a broadcast payload may contain secrets or sensitive payment data.
"""
import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Dict, Set

from fastapi import WebSocket

from app.realtime.event_schema import WSMessage, WSEventType

logger = logging.getLogger(__name__)

HEARTBEAT_INTERVAL_SECONDS = 30


class ConnectionManager:
    """
    Manages multiple concurrent WebSocket connections.

    Thread-safety notes:
    - All mutations of _connections are guarded by _lock (asyncio.Lock).
    - Broadcast takes a snapshot of connections before iterating so the lock
      is not held during I/O, avoiding deadlocks.
    - The heartbeat task is a module-level coroutine that starts on first
      connection and keeps running until the process exits.
    """

    def __init__(self) -> None:
        self._connections: Dict[str, WebSocket] = {}
        self._lock: asyncio.Lock = asyncio.Lock()
        self._heartbeat_task: asyncio.Task | None = None

    # ── Connection lifecycle ──────────────────────────────────────────────────

    async def connect(self, websocket: WebSocket, connection_id: str) -> None:
        """Accept a new WebSocket connection and register it."""
        await websocket.accept()
        async with self._lock:
            self._connections[connection_id] = websocket
        logger.info(
            f"[WS] Connected: {connection_id} "
            f"(total clients: {len(self._connections)})"
        )
        self._ensure_heartbeat()

    async def disconnect(self, connection_id: str) -> None:
        """Remove a connection from the registry (safe to call repeatedly)."""
        async with self._lock:
            self._connections.pop(connection_id, None)
        logger.info(
            f"[WS] Disconnected: {connection_id} "
            f"(remaining clients: {len(self._connections)})"
        )

    # ── Messaging ─────────────────────────────────────────────────────────────

    async def broadcast(self, message: WSMessage) -> int:
        """
        Broadcast a WSMessage to all connected clients.

        Failed sends are silently removed from the registry — a disconnected
        or stale client does not raise an exception for the caller.

        Returns the number of clients successfully reached.
        """
        payload: str = message.model_dump_json()
        disconnected: Set[str] = set()
        sent_count: int = 0

        # Take a snapshot so the lock is not held during I/O
        async with self._lock:
            snapshot = dict(self._connections)

        for conn_id, ws in snapshot.items():
            try:
                await ws.send_text(payload)
                sent_count += 1
            except Exception as exc:
                logger.warning(
                    f"[WS] Broadcast failed for {conn_id}: "
                    f"{type(exc).__name__}: {exc}. Removing client."
                )
                disconnected.add(conn_id)

        if disconnected:
            async with self._lock:
                for conn_id in disconnected:
                    self._connections.pop(conn_id, None)

        return sent_count

    async def send_to(self, connection_id: str, message: WSMessage) -> bool:
        """
        Send a message to one specific client.
        Returns True on success, False if the client is not connected or send fails.
        """
        async with self._lock:
            ws = self._connections.get(connection_id)
        if ws is None:
            return False
        try:
            await ws.send_text(message.model_dump_json())
            return True
        except Exception as exc:
            logger.warning(
                f"[WS] Direct send failed for {connection_id}: {exc}"
            )
            await self.disconnect(connection_id)
            return False

    # ── Status ────────────────────────────────────────────────────────────────

    @property
    def connection_count(self) -> int:
        return len(self._connections)

    # ── Heartbeat ─────────────────────────────────────────────────────────────

    def _ensure_heartbeat(self) -> None:
        """Start the heartbeat coroutine if it is not already running."""
        if self._heartbeat_task is None or self._heartbeat_task.done():
            try:
                loop = asyncio.get_running_loop()
                self._heartbeat_task = loop.create_task(self._heartbeat_loop())
            except RuntimeError:
                # No running event loop (e.g. sync context) — skip; will start on connect
                pass

    async def _heartbeat_loop(self) -> None:
        """Periodically ping all clients to detect and clean stale connections."""
        while True:
            await asyncio.sleep(HEARTBEAT_INTERVAL_SECONDS)
            if not self._connections:
                continue
            heartbeat = WSMessage(
                event_type=WSEventType.HEARTBEAT,
                data={
                    "connected_clients": self.connection_count,
                    "server_time": datetime.now(timezone.utc).isoformat(),
                },
            )
            reached = await self.broadcast(heartbeat)
            logger.debug(
                f"[WS] Heartbeat → {reached}/{self.connection_count} clients"
            )

    # ── Convenience broadcasts ─────────────────────────────────────────────────

    async def broadcast_system_status(self, status_data: dict) -> None:
        await self.broadcast(
            WSMessage(event_type=WSEventType.SYSTEM_STATUS, data=status_data)
        )


# Module-level singleton shared across the entire application lifecycle
manager = ConnectionManager()
