import hashlib
import hmac

from app.core.config import get_settings


def hash_device_token(raw_token: str) -> str:
    """
    Genera un hash irreversible del identificador de dispositivo para llevar
    reputación y evitar votos duplicados sin almacenar datos personales.
    """
    settings = get_settings()
    return hmac.new(
        settings.secret_key.encode("utf-8"),
        raw_token.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
