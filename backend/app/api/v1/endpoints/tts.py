from collections import OrderedDict

import edge_tts
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

router = APIRouter(prefix="/tts", tags=["Voice Alerts TTS"])

ALLOWED_VOICES = {
    "es-CO-SalomeNeural",
    "es-CO-GonzaloNeural",
    "es-MX-DaliaNeural",
    "es-ES-ElviraNeural",
}

# Caché LRU en memoria para evitar regenerar frases repetidas
_AUDIO_CACHE: OrderedDict[tuple[str, str], bytes] = OrderedDict()
_MAX_CACHE_ITEMS = 128


@router.get("/speak")
async def synthesize_speech(
    text: str = Query(..., min_length=2, max_length=240),
    voice: str = Query(default="es-CO-SalomeNeural"),
) -> Response:
    """
    Genera audio MP3 con voz neuronal natural (Microsoft Neural TTS vía edge-tts)
    para alertas habladas estilo Waze / Google Assistant.
    """
    selected_voice = voice if voice in ALLOWED_VOICES else "es-CO-SalomeNeural"
    clean_text = " ".join(text.strip().split())
    cache_key = (selected_voice, clean_text)

    if cache_key in _AUDIO_CACHE:
        _AUDIO_CACHE.move_to_end(cache_key)
        return Response(content=_AUDIO_CACHE[cache_key], media_type="audio/mpeg")

    try:
        communicate = edge_tts.Communicate(
            text=clean_text,
            voice=selected_voice,
            rate="+4%",
        )
        chunks: list[bytes] = []
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                chunks.append(chunk["data"])

        audio_bytes = b"".join(chunks)
        if not audio_bytes:
            raise RuntimeError("No se recibió audio del motor TTS.")

        _AUDIO_CACHE[cache_key] = audio_bytes
        if len(_AUDIO_CACHE) > _MAX_CACHE_ITEMS:
            _AUDIO_CACHE.popitem(last=False)

        return Response(content=audio_bytes, media_type="audio/mpeg")
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"No se pudo sintetizar la voz neuronal: {exc}",
        ) from exc
