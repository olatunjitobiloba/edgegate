"""Security controls: JWT verification, rate limiting, SSRF guardrails, Fernet BYOK encryption."""

from __future__ import annotations

import base64
import hashlib
import hmac
import ipaddress
import json
import os
import re
import socket
import time
from collections import defaultdict, deque
from threading import Lock
from typing import Any
from urllib.parse import urlparse
from uuid import UUID

from cryptography.fernet import Fernet, InvalidToken
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

bearer_scheme = HTTPBearer(auto_error=False)
_rate_limit_lock = Lock()
_request_timestamps: dict[str, deque[float]] = defaultdict(deque)

INJECTION_PATTERN = re.compile(
    r"(ignore\s+(?:all\s+|any\s+|previous\s+)+instructions|disregard\s+prior|"
    r"(?:^|\s)(?:system|developer)\s*:|<\s*/?\s*system\s*>|<\|im_start\|>)",
    re.IGNORECASE,
)

SECRET_SCRUB_PATTERN = re.compile(
    r"(sk-[A-Za-z0-9_\-]{10,}|Bearer\s+[A-Za-z0-9\-._~+/]+=*|ghp_[A-Za-z0-9]{10,})",
    re.IGNORECASE,
)


def scrub_secrets(text: str) -> str:
    """Scrub API keys and bearer tokens from structured logs."""
    return SECRET_SCRUB_PATTERN.sub("[REDACTED_SECRET]", text)


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment + padding)


def verify_supabase_jwt(token: str, secret: str) -> UUID:
    """Verify HS256 Supabase JWT signature and expiration, returning the authenticated UUID sub claim."""
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Invalid token format")

    header_b64, payload_b64, sig_b64 = parts
    try:
        header = json.loads(_b64url_decode(header_b64))
        claims = json.loads(_b64url_decode(payload_b64))
        signature = _b64url_decode(sig_b64)
    except Exception as exc:
        raise ValueError("Malformed token encoding") from exc

    if not isinstance(header, dict) or not isinstance(claims, dict):
        raise ValueError("Invalid token JSON structure")

    if header.get("alg") != "HS256":
        raise ValueError("Unsupported JWT algorithm")

    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
    expected_sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    if not hmac.compare_digest(signature, expected_sig):
        raise ValueError("Invalid token signature")

    exp = claims.get("exp")
    if isinstance(exp, bool) or not isinstance(exp, (int, float)) or exp <= time.time():
        raise ValueError("Token expired")

    sub = claims.get("sub")
    if not isinstance(sub, str):
        raise ValueError("Missing subject claim")

    return UUID(sub)


def get_current_user_id(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> UUID:
    """Authenticate caller using verified Supabase JWT; fail closed if server secret is absent."""
    jwt_secret = os.getenv("SUPABASE_JWT_SECRET", "").strip()
    if not jwt_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication verifier is not configured.",
        )

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid Authorization Bearer token.",
        )

    try:
        return verify_supabase_jwt(credentials.credentials, jwt_secret)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
        ) from exc


def rate_limit_dependency(bucket_name: str, max_requests: int, window_seconds: int = 60):
    """Build a per-tenant sliding-window rate limiter dependency."""

    def _enforce(user_id: UUID = Depends(get_current_user_id)) -> UUID:
        now = time.monotonic()
        key = f"{bucket_name}:{user_id}"
        with _rate_limit_lock:
            bucket = _request_timestamps[key]
            while bucket and now - bucket[0] >= window_seconds:
                bucket.popleft()
            if len(bucket) >= max_requests:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail=f"Rate limit exceeded for {bucket_name} ({max_requests}/{window_seconds}s).",
                )
            bucket.append(now)
        return user_id

    return _enforce


def enforce_public_rate_limit(bucket_name: str = "public", max_requests: int = 120, window_seconds: int = 60) -> None:
    """Enforce rate limiting for unauthenticated public preset endpoints."""
    now = time.monotonic()
    with _rate_limit_lock:
        bucket = _request_timestamps[bucket_name]
        while bucket and now - bucket[0] >= window_seconds:
            bucket.popleft()
        if len(bucket) >= max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Public endpoint rate limit exceeded. Retry shortly.",
            )
        bucket.append(now)


def _is_blocked_ip(ip_str: str) -> bool:
    """Return True if IP is private, loopback, link-local, multicast, or cloud metadata."""
    try:
        ip_obj = ipaddress.ip_address(ip_str)
    except ValueError:
        return True

    if (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    ):
        return True

    # Explicit cloud metadata IPv4/IPv6 checks
    if str(ip_obj) in {"169.254.169.254", "fd00:ec2::254"}:
        return True
    return False


def validate_provider_url_ssrf(base_url: str, resolve_dns: bool = True) -> str:
    """Validate custom provider base_url against SSRF (blocks RFC1918, loopback, link-local, metadata)."""
    parsed = urlparse(base_url.strip())
    if parsed.scheme not in ("http", "https"):
        raise ValueError("Provider base_url must use http or https scheme.")
    if not parsed.hostname:
        raise ValueError("Provider base_url must include a valid hostname.")

    hostname = parsed.hostname.lower()
    if hostname in {"localhost", "metadata.google.internal", "169.254.169.254"} or hostname.endswith(".local"):
        raise ValueError(f"Blocked internal/metadata hostname: {hostname}")

    # Direct IP literal check
    try:
        ipaddress.ip_address(hostname)
        if _is_blocked_ip(hostname):
            raise ValueError(f"Blocked private or reserved IP address: {hostname}")
        return base_url.strip().rstrip("/")
    except ValueError as exc:
        if "Blocked" in str(exc):
            raise

    if resolve_dns:
        try:
            addr_info = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80))
        except socket.gaierror as exc:
            raise ValueError(f"Unable to resolve provider hostname: {hostname}") from exc

        for entry in addr_info:
            resolved_ip = entry[4][0]
            if _is_blocked_ip(resolved_ip):
                raise ValueError(f"Hostname {hostname} resolved to blocked IP range ({resolved_ip}).")

    return base_url.strip().rstrip("/")


def _get_fernet() -> Fernet:
    raw_key = os.getenv("FERNET_SECRET_KEY", "").strip()
    if raw_key:
        return Fernet(raw_key.encode("utf-8"))
    # Derive deterministic 32-byte Fernet key from SUPABASE_JWT_SECRET in local/dev if FERNET_SECRET_KEY is unset
    seed = os.getenv("SUPABASE_JWT_SECRET", "edgegate-local-dev-fernet-seed").encode("utf-8")
    digest = hashlib.sha256(seed).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_api_key(plaintext_key: str) -> bytes:
    """Encrypt a BYOK API key using Fernet."""
    return _get_fernet().encrypt(plaintext_key.encode("utf-8"))


def decrypt_api_key(ciphertext: bytes) -> str:
    """Decrypt a Fernet-encrypted BYOK API key."""
    try:
        return _get_fernet().decrypt(ciphertext).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Failed to decrypt provider API key.") from exc


def sanitize_untrusted_text(raw_text: str) -> tuple[str, bool]:
    """Neutralize prompt-injection directive markers in untrusted user text."""
    had_marker = bool(INJECTION_PATTERN.search(raw_text))
    cleaned = INJECTION_PATTERN.sub("[redacted-directive]", raw_text) if had_marker else raw_text
    return cleaned.strip(), had_marker
