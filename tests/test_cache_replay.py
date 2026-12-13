"""Unit tests for Electron HTTP cache URL extraction and mtime filtering."""

from __future__ import annotations

import os
from pathlib import Path

from doudian_agent.qianchuan.cache_replay import (
    extract_signed_urls,
    extract_signed_urls_from_bytes,
    find_cache_dirs,
    find_fresh_cache_files,
)


def test_extract_signed_urls_from_bytes_filters_and_deduplicates() -> None:
    blob = (
        b"\x00\x01garbage'"
        b"https://qianchuan.jinritemai.com/ad/api/creation/v1/product/list-products?a_bogus=xyz&msToken=123'"
        b"\x00morebinary"
        b"https://qianchuan.jinritemai.com/static/app.js"
        b"\x00"
        b"https://qianchuan.jinritemai.com/copilot/api/v1/agw/whiteList?ts=1"
        b"\x00"
        b"https://qianchuan.jinritemai.com/ad/api/creation/v1/product/list-products?a_bogus=xyz&msToken=123"
    )
    urls = extract_signed_urls_from_bytes(blob)
    assert urls == [
        "https://qianchuan.jinritemai.com/ad/api/creation/v1/product/list-products?a_bogus=xyz&msToken=123",
        "https://qianchuan.jinritemai.com/copilot/api/v1/agw/whiteList?ts=1",
    ]

    filtered = extract_signed_urls_from_bytes(blob, keywords=["product"])
    assert len(filtered) == 1
    assert "list-products" in filtered[0]


def test_find_fresh_cache_files_and_extract(tmp_path: Path) -> None:
    cache_dir = tmp_path / "Partitions" / "p1" / "Cache" / "Cache_Data"
    cache_dir.mkdir(parents=True)

    fresh = cache_dir / "abc_0"
    stale = cache_dir / "def_0"
    ignored = cache_dir / "ghi_1"

    fresh.write_bytes(b"https://qianchuan.jinritemai.com/ad/api/v1/account/user/info?msToken=ok\x00")
    stale.write_bytes(b"https://qianchuan.jinritemai.com/ad/api/v1/old?msToken=old\x00")
    ignored.write_bytes(b"https://qianchuan.jinritemai.com/ad/api/v1/ignored\x00")

    now = 1_700_000_000.0
    os.utime(fresh, (now - 60, now - 60))       # 1 minute ago
    os.utime(stale, (now - 900, now - 900))     # 15 minutes ago
    os.utime(ignored, (now - 30, now - 30))

    assert find_cache_dirs(tmp_path) == [cache_dir]
    found = find_fresh_cache_files(tmp_path, minutes=5.0, now=now)
    assert found == [fresh]

    urls = extract_signed_urls(found)
    assert urls == ["https://qianchuan.jinritemai.com/ad/api/v1/account/user/info?msToken=ok"]
