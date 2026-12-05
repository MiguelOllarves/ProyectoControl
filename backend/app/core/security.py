from __future__ import annotations

import base64
import hashlib
import hmac
import os
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt

from app.core.config import get_settings
from app.core.constants import ROLE_PERMISSIONS


def hash_password(password: str) -> str:
    """Hash seguro usando scrypt de la librería estándar (OWASP, sin dependencias nativas rotas)."""
    salt = os.urandom(16)
    derived = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt${base64.b64encode(salt).decode()}${base64.b64encode(derived).decode()}"


def verify_password(password: str, stored_hash: str | None) -> bool:
    if not stored_hash or not stored_hash.startswith("scrypt$"):
        return False
    try:
        _, salt_b64, key_b64 = stored_hash.split("$", 2)
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(key_b64)
        candidate = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
        return hmac.compare_digest(candidate, expected)
    except Exception:
        return False


def create_access_token(
    user_id: str,
    email: str,
    role: str,
    dependencia_id: str | None,
    direccion_id: str | None = None,
) -> tuple[str, int]:
    settings = get_settings()
    expire_seconds = settings.JWT_EXPIRE_MINUTES * 60
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": user_id,
        "email": email,
        "role": role,
        "dependencia_id": dependencia_id,
        "direccion_id": direccion_id,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(seconds=expire_seconds)).timestamp()),
        "iss": "parte-numerico-api",
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, expire_seconds


def decode_access_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    # Si AUTH_PROVIDER=supabase, verifica con SUPABASE_JWT_SECRET y audience="authenticated"
    if settings.AUTH_PROVIDER == "supabase" and settings.SUPABASE_JWT_SECRET:
        try:
            return jwt.decode(
                token,
                settings.SUPABASE_JWT_SECRET,
                algorithms=["HS256"],
                audience="authenticated",
            )
        except jwt.PyJWTError:
            pass
    return jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[settings.JWT_ALGORITHM],
    )


def get_permissions_for_role(role: str, custom_permissions: list[str] | None = None) -> list[str]:
    base = set(ROLE_PERMISSIONS.get(role, set()))
    if custom_permissions:
        base.update(str(p) for p in custom_permissions if p)
    return sorted(base)


def has_permission(role: str, permission: str, custom_permissions: list[str] | None = None) -> bool:
    if permission in ROLE_PERMISSIONS.get(role, set()):
        return True
    if custom_permissions and permission in custom_permissions:
        return True
    return False


def strip_accents(value: str) -> str:
    nfkd = unicodedata.normalize("NFKD", value)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def normalize_person_name(name: str) -> str:
    clean = strip_accents(re.sub(r"\s+", " ", name.strip()).upper())
    return " ".join(sorted(w for w in clean.split(" ") if w))
