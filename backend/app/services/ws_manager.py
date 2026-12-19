from dataclasses import dataclass
from fastapi import WebSocket

from app.services.trust_score import haversine_distance_m


@dataclass
class ClientSubscription:
    websocket: WebSocket
    lat: float | None = None
    lng: float | None = None
    radius_m: float = 3000.0
    transport_mode: str = "todos"


class AlertsWebSocketManager:
    """
    Administra conexiones WebSocket activas y distribuye alertas en vivo solo
    a clientes cercanos al incidente.
    """

    def __init__(self) -> None:
        self._clients: dict[WebSocket, ClientSubscription] = {}

    async def connect(
        self,
        websocket: WebSocket,
        lat: float | None = None,
        lng: float | None = None,
        radius_m: float = 3000.0,
        transport_mode: str = "todos",
    ) -> None:
        await websocket.accept()
        self._clients[websocket] = ClientSubscription(
            websocket=websocket,
            lat=lat,
            lng=lng,
            radius_m=radius_m,
            transport_mode=transport_mode,
        )

    def disconnect(self, websocket: WebSocket) -> None:
        self._clients.pop(websocket, None)

    def update_location(
        self,
        websocket: WebSocket,
        lat: float,
        lng: float,
        radius_m: float | None = None,
        transport_mode: str | None = None,
    ) -> None:
        sub = self._clients.get(websocket)
        if not sub:
            return
        sub.lat = lat
        sub.lng = lng
        if radius_m is not None:
            sub.radius_m = radius_m
        if transport_mode is not None:
            sub.transport_mode = transport_mode

    async def broadcast_report_event(self, event_name: str, report_payload: dict) -> None:
        disconnected: list[WebSocket] = []
        r_lat = report_payload.get("lat")
        r_lng = report_payload.get("lng")
        r_mode = report_payload.get("transport_mode", "todos")

        for ws, sub in list(self._clients.items()):
            # Filtro por modo de transporte
            if (
                sub.transport_mode != "todos"
                and r_mode != "todos"
                and sub.transport_mode != r_mode
            ):
                continue

            # Filtro por proximidad si el cliente compartió su ubicación
            if (
                sub.lat is not None
                and sub.lng is not None
                and r_lat is not None
                and r_lng is not None
            ):
                dist = haversine_distance_m(sub.lat, sub.lng, r_lat, r_lng)
                if dist > sub.radius_m:
                    continue

            try:
                await ws.send_json({"event": event_name, "payload": report_payload})
            except Exception:
                disconnected.append(ws)

        for ws in disconnected:
            self.disconnect(ws)


ws_manager = AlertsWebSocketManager()
