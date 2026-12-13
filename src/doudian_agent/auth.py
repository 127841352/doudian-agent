"""macOS Doudian Workbench (Electron) Cookie decryption utilities.

Single source of truth for reading the macOS Keychain Safe Storage secret and
decrypting Chromium/Electron `v10` AES-128-CBC encrypted cookies without
leaving temporary copies of the SQLite Cookies database on disk.
"""

from __future__ import annotations

import contextlib
import hashlib
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from .config import Settings, get_settings

PBKDF2_SALT = b"saltysalt"
PBKDF2_ITERATIONS = 1003
AES_KEY_LENGTH = 16
AES_CBC_IV = b" " * 16
# Seconds between Windows/Chromium epoch (1601-01-01) and Unix epoch (1970-01-01).
_CHROME_EPOCH_OFFSET = 11_644_473_600


class AuthError(RuntimeError):
    """Raised when local Workbench cookies cannot be read, decrypted, or validated."""


def derive_aes_key(password: str) -> bytes:
    """Derive Chromium macOS Safe Storage AES-128 key from Keychain password."""
    return hashlib.pbkdf2_hmac(
        "sha1",
        password.encode("utf-8"),
        PBKDF2_SALT,
        PBKDF2_ITERATIONS,
        AES_KEY_LENGTH,
    )


def decrypt_v10_value(encrypted_value: bytes, key: bytes, *, host_key: str = "") -> str | None:
    """Decrypt a single Chromium macOS `v10` encrypted_value blob.

    Strictly validates PKCS#7 padding (rejecting corrupted blobs or wrong keys)
    and strips the 32-byte `sha256(host_key)` prefix introduced in Chromium DB v24+.
    """
    if not encrypted_value or not encrypted_value.startswith(b"v10"):
        return None
    ciphertext = encrypted_value[3:]
    if not ciphertext or len(ciphertext) % 16 != 0:
        return None

    decryptor = Cipher(algorithms.AES(key), modes.CBC(AES_CBC_IV)).decryptor()
    raw = decryptor.update(ciphertext) + decryptor.finalize()
    if not raw:
        return None

    pad = raw[-1]
    if not (1 <= pad <= 16) or raw[-pad:] != bytes([pad]) * pad:
        return None
    raw = raw[:-pad]

    # Chromium DB version >= 24 prepends a 32-byte SHA-256 hash of host_key.
    if host_key and len(raw) >= 32:
        host_digest = hashlib.sha256(host_key.encode("utf-8")).digest()
        if raw[:32] == host_digest:
            raw = raw[32:]

    try:
        value = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    return value if value.isprintable() else None


def read_keychain_password(service_name: str, *, timeout: int = 30) -> str:
    """Fetch the Safe Storage password from macOS Keychain via `security` CLI."""
    if sys.platform != "darwin":
        raise AuthError("当前仅支持在 macOS 上从抖店工作台客户端读取 Keychain 登录态。")

    try:
        proc = subprocess.run(
            ["security", "find-generic-password", "-s", service_name, "-w"],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError as exc:
        raise AuthError("未找到 macOS `security` 命令，无法读取 Keychain。") from exc
    except subprocess.TimeoutExpired as exc:
        raise AuthError("读取 macOS Keychain 超时（可能正在等待系统授权弹窗）。") from exc

    password = proc.stdout.strip()
    if proc.returncode != 0 or not password:
        detail = proc.stderr.strip() or f"exit code {proc.returncode}"
        raise AuthError(
            f"无法读取 Keychain 项 `{service_name}`（{detail}）。"
            "请确认已安装并登录抖店工作台客户端，且允许终端访问钥匙串。"
        )
    return password


def _unix_to_chrome_utc(unix_ts: float) -> int:
    return int((unix_ts + _CHROME_EPOCH_OFFSET) * 1_000_000)


def decrypt_cookies_from_db(
    cookies_db: Path,
    key: bytes,
    *,
    host_like: str = "%jinritemai%",
    now: float | None = None,
) -> dict[str, str]:
    """Copy a Chromium Cookies SQLite DB to an auto-cleaned temp dir and decrypt valid rows.

    When Chromium timestamp columns (`expires_utc`, `last_access_utc`) exist,
    expired cookies are excluded and rows are ordered oldest-to-newest so the
    most recently accessed cookie wins on duplicate names.
    """
    if not cookies_db.is_file():
        raise AuthError(f"未找到客户端 Cookies 数据库: {cookies_db}")

    with tempfile.TemporaryDirectory(prefix="dd_ck_") as tmp_dir:
        tmp_db = Path(tmp_dir) / "Cookies"
        shutil.copy2(cookies_db, tmp_db)

        for suffix in ("-wal", "-shm"):
            sidecar = cookies_db.with_name(cookies_db.name + suffix)
            if sidecar.is_file():
                shutil.copy2(sidecar, tmp_db.with_name(tmp_db.name + suffix))

        with contextlib.closing(sqlite3.connect(str(tmp_db))) as con:
            columns = {row[1] for row in con.execute("PRAGMA table_info(cookies)").fetchall()}
            has_expires = "expires_utc" in columns
            has_last_access = "last_access_utc" in columns

            sql = "SELECT host_key, name, value, encrypted_value FROM cookies WHERE host_key LIKE ?"
            params: list[object] = [host_like]
            if has_expires:
                now_chrome = _unix_to_chrome_utc(now if now is not None else time.time())
                sql += " AND (expires_utc = 0 OR expires_utc > ?)"
                params.append(now_chrome)
            if has_last_access:
                sql += " ORDER BY last_access_utc ASC"

            rows = con.execute(sql, params).fetchall()

    cookies: dict[str, str] = {}
    for host_key, name, plain_value, encrypted_value in rows:
        if plain_value:
            if plain_value.isprintable():
                cookies[name] = plain_value
            continue
        if isinstance(encrypted_value, memoryview):
            encrypted_value = encrypted_value.tobytes()
        if isinstance(encrypted_value, bytes):
            decrypted = decrypt_v10_value(encrypted_value, key, host_key=host_key or "")
            if decrypted is not None:
                cookies[name] = decrypted
    return cookies


def decrypt_workbench_cookies(
    settings: Settings | None = None,
    *,
    host_like: str = "%jinritemai%",
) -> dict[str, str]:
    """Decrypt `.jinritemai.com` session cookies from the local Doudian Workbench app."""
    cfg = settings or get_settings()
    password = read_keychain_password(cfg.keychain_service)
    key = derive_aes_key(password)
    cookies = decrypt_cookies_from_db(cfg.cookies_db, key, host_like=host_like)
    if not cookies:
        raise AuthError(
            "未能解密出任何有效的 jinritemai.com Cookie。请确认抖店工作台客户端已登录。"
        )
    return cookies


def format_cookie_header(cookies: dict[str, str]) -> str:
    """Format a cookie dict into an HTTP Cookie header string."""
    return "; ".join(f"{k}={v}" for k, v in cookies.items())
