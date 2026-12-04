import base64
import hashlib
import hmac
import json
import os
import time
from datetime import datetime, timezone
from typing import Dict, Any

CMS_ADMIN_USER = os.getenv("CMS_ADMIN_USER", "admin")
CMS_ADMIN_PASSWORD = os.getenv("CMS_ADMIN_PASSWORD", "admin-2026")
CMS_SECRET_KEY = os.getenv(
    "CMS_SECRET_KEY", "dev-cms-hmac-secret-key-change-in-production-2026"
)
CMS_TOKEN_TTL_SECONDS = int(os.getenv("CMS_TOKEN_TTL_SECONDS", "14400"))  # 4 horas


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


class AuthService:
    def authenticate_user(self, username: str, password: str) -> bool:
        user_ok = hmac.compare_digest(username.strip(), CMS_ADMIN_USER)
        pass_ok = hmac.compare_digest(password, CMS_ADMIN_PASSWORD)
        return user_ok and pass_ok

    def create_access_token(
        self, subject: str, ttl_seconds: int = CMS_TOKEN_TTL_SECONDS
    ) -> Dict[str, Any]:
        now = int(time.time())
        exp = now + ttl_seconds
        header = {"alg": "HS256", "typ": "JWT"}
        payload = {"sub": subject, "iat": now, "exp": exp}

        header_b64 = _b64url_encode(
            json.dumps(header, separators=(",", ":")).encode("utf-8")
        )
        payload_b64 = _b64url_encode(
            json.dumps(payload, separators=(",", ":")).encode("utf-8")
        )
        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        signature = hmac.new(
            CMS_SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256
        ).digest()
        token = f"{header_b64}.{payload_b64}.{_b64url_encode(signature)}"

        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": ttl_seconds,
            "expires_at": datetime.fromtimestamp(exp, tz=timezone.utc),
            "username": subject,
        }

    def verify_access_token(self, token: str) -> Dict[str, Any]:
        parts = token.split(".")
        if len(parts) != 3:
            raise ValueError("Token con formato inválido")

        header_b64, payload_b64, sig_b64 = parts
        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        expected_sig = hmac.new(
            CMS_SECRET_KEY.encode("utf-8"), signing_input, hashlib.sha256
        ).digest()

        try:
            provided_sig = _b64url_decode(sig_b64)
            payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        except Exception as exc:
            raise ValueError("Token malformado") from exc

        if not hmac.compare_digest(expected_sig, provided_sig):
            raise ValueError("Firma del token inválida")

        exp = payload.get("exp")
        if not isinstance(exp, (int, float)) or time.time() >= exp:
            raise PermissionError("Token expirado. Inicia sesión nuevamente.")

        return payload


auth_service = AuthService()
