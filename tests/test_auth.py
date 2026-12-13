"""Offline unit tests for macOS Chromium v10 cookie decryption."""

from __future__ import annotations

import hashlib
import sqlite3
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from doudian_agent.auth import (
    AES_CBC_IV,
    AuthError,
    _unix_to_chrome_utc,
    decrypt_cookies_from_db,
    decrypt_v10_value,
    derive_aes_key,
    format_cookie_header,
)


def _encrypt_v10(plaintext: bytes, key: bytes) -> bytes:
    pad_len = 16 - (len(plaintext) % 16)
    padded = plaintext + bytes([pad_len]) * pad_len
    enc = Cipher(algorithms.AES(key), modes.CBC(AES_CBC_IV)).encryptor()
    return b"v10" + enc.update(padded) + enc.finalize()


def test_decrypt_v10_classic_payload() -> None:
    key = derive_aes_key("test-safe-storage-secret")
    blob = _encrypt_v10(b"session-abc-123", key)
    assert decrypt_v10_value(blob, key, host_key=".jinritemai.com") == "session-abc-123"


def test_decrypt_v10_chromium_v24_host_hash_prefix() -> None:
    key = derive_aes_key("test-safe-storage-secret")
    host = ".jinritemai.com"
    prefix = hashlib.sha256(host.encode("utf-8")).digest()
    blob = _encrypt_v10(prefix + b"new-chrome-cookie-value", key)
    assert decrypt_v10_value(blob, key, host_key=host) == "new-chrome-cookie-value"


def test_decrypt_v10_rejects_wrong_key_and_invalid_blobs() -> None:
    right_key = derive_aes_key("right-secret")
    wrong_key = derive_aes_key("wrong-secret")
    blob = _encrypt_v10(b"sensitive-session-token", right_key)
    assert decrypt_v10_value(blob, wrong_key) is None
    assert decrypt_v10_value(b"", right_key) is None
    assert decrypt_v10_value(b"v11abcdef", right_key) is None
    assert decrypt_v10_value(b"v10short", right_key) is None


def test_decrypt_cookies_from_db_filters_host_and_cleans_up(tmp_path: Path) -> None:
    key = derive_aes_key("my-keychain-pw")
    db_path = tmp_path / "Cookies"
    con = sqlite3.connect(str(db_path))
    con.execute(
        "CREATE TABLE cookies (host_key TEXT, name TEXT, value TEXT, encrypted_value BLOB)"
    )
    con.executemany(
        "INSERT INTO cookies VALUES (?, ?, ?, ?)",
        [
            (".jinritemai.com", "sessionid", "", _encrypt_v10(b"tok_12345", key)),
            ("fxg.jinritemai.com", "plain_ck", "hello", b""),
            (".example.com", "other", "", _encrypt_v10(b"ignored", key)),
        ],
    )
    con.commit()
    con.close()

    cookies = decrypt_cookies_from_db(db_path, key, host_like="%jinritemai%")
    assert cookies == {"sessionid": "tok_12345", "plain_ck": "hello"}
    assert format_cookie_header(cookies) in (
        "sessionid=tok_12345; plain_ck=hello",
        "plain_ck=hello; sessionid=tok_12345",
    )


def test_decrypt_cookies_filters_expired_and_prefers_latest_access(tmp_path: Path) -> None:
    key = derive_aes_key("my-keychain-pw")
    now = 1_750_000_000.0
    expired_ts = _unix_to_chrome_utc(now - 3600)
    future_ts = _unix_to_chrome_utc(now + 3600)

    db_path = tmp_path / "Cookies"
    con = sqlite3.connect(str(db_path))
    con.execute(
        "CREATE TABLE cookies ("
        "host_key TEXT, name TEXT, value TEXT, encrypted_value BLOB, "
        "expires_utc INTEGER, last_access_utc INTEGER)"
    )
    con.executemany(
        "INSERT INTO cookies VALUES (?, ?, ?, ?, ?, ?)",
        [
            # Newer access should win over older access with same name
            (".jinritemai.com", "sessionid", "", _encrypt_v10(b"newest_tok", key), future_ts, 200),
            ("fxg.jinritemai.com", "sessionid", "", _encrypt_v10(b"older_tok", key), future_ts, 100),
            # Session cookie (expires_utc=0) should be kept
            (".jinritemai.com", "sess_only", "", _encrypt_v10(b"keep_me", key), 0, 150),
            # Expired cookie should be excluded
            (".jinritemai.com", "stale_ck", "", _encrypt_v10(b"drop_me", key), expired_ts, 300),
        ],
    )
    con.commit()
    con.close()

    cookies = decrypt_cookies_from_db(db_path, key, host_like="%jinritemai%", now=now)
    assert cookies == {"sessionid": "newest_tok", "sess_only": "keep_me"}


def test_decrypt_cookies_from_missing_db_raises(tmp_path: Path) -> None:
    key = derive_aes_key("secret")
    with pytest.raises(AuthError):
        decrypt_cookies_from_db(tmp_path / "DoesNotExist", key)
