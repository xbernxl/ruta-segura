import math
from datetime import datetime, timedelta, timezone


def haversine_distance_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Calcula la distancia en metros entre dos coordenadas WGS84."""
    earth_radius_m = 6371000.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)

    a = (
        math.sin(d_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(earth_radius_m * c, 2)


def compute_initial_trust_score(
    user_reputation: float,
    gps_distance_m: float | None,
) -> float:
    """
    Calcula el puntaje de confianza inicial (0.10 a 1.00):
    - Usuarios con mejor reputación arrancan con mayor peso.
    - Reportar estando físicamente cerca (<= 100m) aumenta confianza.
    """
    base = 0.45 + min(max(user_reputation - 1.0, -0.25), 0.30)

    if gps_distance_m is None:
        gps_bonus = -0.10
    elif gps_distance_m <= 100:
        gps_bonus = 0.20
    elif gps_distance_m <= 250:
        gps_bonus = 0.05
    else:
        gps_bonus = -0.15

    return round(min(max(base + gps_bonus, 0.10), 0.95), 2)


def recalculate_trust_score(
    current_score: float,
    confirmations_yes: int,
    confirmations_no: int,
    created_at: datetime,
    expires_at: datetime,
) -> tuple[float, bool]:
    """
    Recalcula confianza tras votos Sí/No y decaimiento temporal.
    Retorna (nuevo_puntaje, sigue_activo).
    """
    now = datetime.now(timezone.utc)
    if now >= expires_at:
        return 0.0, False

    total_seconds = max((expires_at - created_at).total_seconds(), 1.0)
    elapsed_ratio = min(max((now - created_at).total_seconds() / total_seconds, 0.0), 1.0)

    vote_delta = (confirmations_yes * 0.12) - (confirmations_no * 0.18)
    time_decay = elapsed_ratio * 0.25
    score = round(min(max(current_score + vote_delta - time_decay, 0.0), 1.0), 2)

    # Si acumula suficientes votos negativos o confianza demasiado baja, se desactiva
    still_active = score >= 0.20 and not (confirmations_no >= 3 and confirmations_no > confirmations_yes)
    return score, still_active


def extend_expiration(current_expires_at: datetime, extra_minutes: int = 20) -> datetime:
    """Extiende moderadamente el vencimiento cuando otro usuario confirma el riesgo."""
    now = datetime.now(timezone.utc)
    max_cap = now + timedelta(hours=2)
    proposed = current_expires_at + timedelta(minutes=extra_minutes)
    return min(proposed, max_cap)
