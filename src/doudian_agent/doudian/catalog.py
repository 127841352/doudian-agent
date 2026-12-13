"""Catalog helpers, endpoint categorization, filename slugging, and JSON key extraction."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

# Core high-value business endpoints included in `--core` mode.
CORE_ENDPOINTS: list[str] = [
    "/product/tproduct/aggsProductCount?tab=onSale",
    "/product/tproduct/list?page=0&pageSize=50&draft_status=0",
    "/api/order/tabcnt",
    "/api/order/searchlist?order=desc&order_by=create_time&page=0&pageSize=50&source=shop_order_view_upgrade&tab=all",
    "/api/order/searchlist?order=desc&order_by=create_time&page=0&pageSize=50&source=shop_order_view_upgrade&tab=received",
    "/api/order/searchlist?order=desc&order_by=create_time&page=0&pageSize=50&source=shop_order_view_upgrade&tab=on_delivery",
    "/shopuser/aftersale/counts",
    "/shopuser/tshopuser/getAfterSaleList",
    "/byteshop/logininfo",
]

# Ordered keyword regex rules for grouping endpoints by business domain.
CATEGORIES: list[tuple[str, str]] = [
    ("商品", r"/product/|/tproduct/"),
    ("订单", r"/api/order/|/order/"),
    ("售后", r"aftersale|afterSale|refund"),
    ("物流", r"logistics|freight|delivery|ewaybill|parcel"),
    ("流量罗盘", r"compass"),
    ("营销", r"marketing|coupon|campaign|promo"),
    ("资金", r"fund|bill|settle|invoice|deposit"),
    ("店铺", r"shopuser|byteshop|shop_|grs|qualification"),
    ("客服", r"im|helpdesk|support|service"),
    ("用户", r"mvip|member|consumer"),
    ("治理", r"govern|violation|appeal|risk"),
]

_SEMANTIC_QUERY_KEYS = ("tab", "page", "pageSize", "status", "type")


def categorize(path: str) -> str:
    """Assign a Chinese business category name based on endpoint path keywords."""
    for name, pattern in CATEGORIES:
        if re.search(pattern, path, re.IGNORECASE):
            return name
    return "其他"


def slug(path: str) -> str:
    """Convert an endpoint path (and key query params) into a safe filename stem."""
    base = path.split("?", 1)[0]
    stem = re.sub(r"[^A-Za-z0-9]+", "_", base).strip("_") or "root"
    query = path.split("?", 1)[1] if "?" in path else ""
    if query:
        kept: list[str] = []
        for kv in query.split("&"):
            key = kv.split("=", 1)[0]
            if key in _SEMANTIC_QUERY_KEYS:
                kept.append(re.sub(r"[^A-Za-z0-9]+", "", kv))
        if kept:
            stem += "_" + "_".join(kept)
    return stem[-80:]


def top_keys(body: str, limit: int = 6) -> list[str]:
    """Extract top-level response data field names from a JSON response string."""
    try:
        payload = json.loads(body)
    except Exception:
        return []
    data = payload.get("data", payload) if isinstance(payload, dict) else payload
    if isinstance(data, dict):
        return [str(k) for k in list(data.keys())[:limit]]
    if isinstance(data, list) and data:
        first = data[0]
        if isinstance(first, dict):
            return [str(k) for k in list(first.keys())[:limit]]
        return [f"array[{len(data)}]"]
    return []


def load_catalog(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def save_catalog(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
