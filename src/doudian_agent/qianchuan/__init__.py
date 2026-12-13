"""Qianchuan (`qianchuan.jinritemai.com`) direct HTTP API, product pre-audit, and cache replay."""

from __future__ import annotations

from .api import list_uni_promotion_summary, parse_probe_verdict, probe_endpoint, sweep_catalog
from .cache_replay import (
    extract_signed_urls,
    extract_signed_urls_from_bytes,
    find_cache_dirs,
    find_fresh_cache_files,
    run_cache_replay,
)
from .product import (
    check_text,
    get_ad_detail,
    get_doudian_product_counts,
    get_products,
    list_doudian_products,
    pre_audit_product,
    product_detail_body,
    scan_products,
)

__all__ = [
    "check_text",
    "extract_signed_urls",
    "extract_signed_urls_from_bytes",
    "find_cache_dirs",
    "find_fresh_cache_files",
    "get_ad_detail",
    "get_doudian_product_counts",
    "get_products",
    "list_doudian_products",
    "list_uni_promotion_summary",
    "parse_probe_verdict",
    "pre_audit_product",
    "probe_endpoint",
    "product_detail_body",
    "run_cache_replay",
    "scan_products",
    "sweep_catalog",
]
