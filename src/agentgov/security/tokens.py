import hashlib
import secrets

API_KEY_PREFIX = "ag_"
API_KEY_DISPLAY_PREFIX_LENGTH = 10


def generate_api_key() -> str:
    """Return a new high-entropy project API key (shown to the caller once)."""
    return f"{API_KEY_PREFIX}{secrets.token_urlsafe(32)}"


def api_key_prefix(raw_key: str) -> str:
    """Return a short display prefix that is safe to store and show in lists."""
    return raw_key[:API_KEY_DISPLAY_PREFIX_LENGTH]


def hash_api_key(raw_key: str) -> str:
    """Hash a high-entropy API key for at-rest storage and lookup."""
    return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
