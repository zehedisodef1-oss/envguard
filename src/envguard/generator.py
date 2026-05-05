"""Secret generation utilities."""

from __future__ import annotations

import secrets
import string


def generate_api_key(length: int = 40, prefix: str = "sk_") -> str:
    """Generate a random API key."""
    chars = string.ascii_letters + string.digits
    body = "".join(secrets.choice(chars) for _ in range(length))
    return f"{prefix}{body}"


def generate_jwt_secret(length: int = 64) -> str:
    """Generate a JWT secret (hex)."""
    return secrets.token_hex(length)


def generate_db_password(length: int = 24) -> str:
    """Generate a strong database password."""
    chars = string.ascii_letters + string.digits + "!@#$%^&*-_=+"
    return "".join(secrets.choice(chars) for _ in range(length))


def generate_generic_secret(length: int = 32) -> str:
    """Generate a generic secret (URL-safe base64)."""
    return secrets.token_urlsafe(length)


GENERATORS = {
    "api-key": ("API Key", generate_api_key),
    "jwt-secret": ("JWT Secret", generate_jwt_secret),
    "db-password": ("Database Password", generate_db_password),
    "secret": ("Generic Secret", generate_generic_secret),
}
