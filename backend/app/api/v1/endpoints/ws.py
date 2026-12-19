from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.services.ws_manager import ws_manager

router = APIRouter(prefix="/ws", tags=["Realtime WebSockets"])


@router.websocket("/alerts")
async def alerts_websocket(
    websocket: WebSocket,
    lat: float | None = Query(default=None),
    lng: float | None = Query(default=None),
    radius_m: float = Query(default=3000.0),
    transport_mode: str = Query(default="todos"),
) -> None:
    await ws_manager.connect(
        websocket=websocket,
        lat=lat,
        lng=lng,
        radius_m=radius_m,
        transport_mode=transport_mode,
    )
    try:
        while True:
            # Permite que el frontend actualice su ubicación o filtro sin reconectar
            message = await websocket.receive_json()
            if message.get("type") == "update_location":
                ws_manager.update_location(
                    websocket=websocket,
                    lat=float(message["lat"]),
                    lng=float(message["lng"]),
                    radius_m=message.get("radius_m"),
                    transport_mode=message.get("transport_mode"),
                )
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
