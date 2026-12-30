"""PIN hashing. Keeps PINs out of plain text. A short PIN is still weak against offline
guessing, so this does not replace keeping Hearth on the home network."""
import hashlib
import hmac
import secrets

_PREFIX = "scrypt"
_PARAMS = dict(n=2**14, r=8, p=1)


def hash_pin(pin: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(pin.encode(), salt=salt, **_PARAMS)
    return f"{_PREFIX}${salt.hex()}${digest.hex()}"


def check_pin(pin: str, stored: str | None) -> bool:
    if not stored or not stored.startswith(f"{_PREFIX}$"):
        return False
    _, salt_hex, digest_hex = stored.split("$")
    candidate = hashlib.scrypt(pin.encode(), salt=bytes.fromhex(salt_hex), **_PARAMS)
    return hmac.compare_digest(candidate, bytes.fromhex(digest_hex))
