import hashlib, hmac, secrets
from .config import settings

def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)
    return salt.hex() + "$" + digest.hex()

def verify_password(password, stored):
    try:
        salt, expected = stored.split("$", 1)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), 310_000)
        return hmac.compare_digest(actual.hex(), expected)
    except (ValueError, TypeError):
        return False

def digest_token(token):
    return hashlib.sha256(token.encode()).hexdigest()

def new_session_token():
    return "sk_session_" + secrets.token_urlsafe(36)

def new_api_key():
    return "sk_live_" + secrets.token_urlsafe(32)

def session_ttl_seconds():
    return settings.access_token_ttl_hours * 3600
