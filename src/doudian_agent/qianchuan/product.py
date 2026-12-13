"""Qianchuan product eligibility, ad detail, copy compliance, and pre-audit diagnostics."""

from __future__ import annotations

import time
import urllib.parse
from typing import Any

from ..client import FxgClient, QianchuanClient

PRODUCT_DETAIL_PATH = "/ad/api/creation/v1/product/get-product-detail"
AD_DETAIL_PATH = "/ad/api/creation/v1/ad/adDetail"
CHECK_TEXT_PATH = "/ad/api/creation/v1/material/check-text"
ASYNC_CHECK_PATH = "/ad/api/creation/v1/audit/async-check-product"


def _extract_dict_data(raw_json: Any) -> dict[str, Any]:
    if not isinstance(raw_json, dict):
        return {}
    data = raw_json.get("data")
    return data if isinstance(data, dict) else {}


def product_detail_body(ids: list[str]) -> dict[str, Any]:
    """Fixed payload template for `get-product-detail` (derived from page `preloadConfig`)."""
    return {
        "productIds": [str(x).strip() for x in ids if str(x).strip()],
        "scene": "",
        "bizScene": "create_update",
        "sceneSource": 1,
        "campaignTypeView": 1,
        "campaignScene": 0,
        "isAdlab": False,
        "adlabMode": 1,
        "getInfoByQueryScene": True,
        "needProductActivity": True,
        "needProductAggActivity": True,
        "needCosRatio": True,
    }


def get_products(
    qc_client: QianchuanClient,
    product_ids: list[str],
    *,
    batch_size: int = 50,
) -> dict[str, dict[str, Any]]:
    """Query Qianchuan delivery eligibility and status for one or more product IDs."""
    cleaned_ids = [str(x).strip() for x in product_ids if str(x).strip()]
    if not cleaned_ids:
        return {}
    merged: dict[str, dict[str, Any]] = {}
    for start in range(0, len(cleaned_ids), batch_size):
        chunk = cleaned_ids[start : start + batch_size]
        resp = qc_client.post(PRODUCT_DETAIL_PATH, product_detail_body(chunk))
        try:
            data = _extract_dict_data(resp.json())
        except Exception:
            continue
        infos = data.get("productInfos")
        if isinstance(infos, dict):
            merged.update(infos)
    return merged


def get_ad_detail(
    qc_client: QianchuanClient,
    ad_id: str,
    *,
    aavid: str | None = None,
    delivery_scene: int = 1,
) -> dict[str, Any]:
    """Fetch campaign/ad details and bound product infos."""
    resolved_aavid = qc_client.resolve_aavid(aavid)
    qs = urllib.parse.urlencode(
        {"adId": ad_id, "aavid": resolved_aavid, "deliveryScene": delivery_scene}
    )
    resp = qc_client.get(f"{AD_DETAIL_PATH}?{qs}")
    try:
        return _extract_dict_data(resp.json())
    except Exception:
        return {}


def check_text(
    qc_client: QianchuanClient,
    text: str,
    *,
    aavid: str | None = None,
) -> dict[str, Any]:
    """Check advertising copy for prohibited or warning terms."""
    resolved_aavid = qc_client.resolve_aavid(aavid)
    qs = urllib.parse.urlencode({"text": text, "aavid": resolved_aavid})
    resp = qc_client.get(f"{CHECK_TEXT_PATH}?{qs}")
    try:
        return _extract_dict_data(resp.json())
    except Exception:
        return {}


def pre_audit_product(
    qc_client: QianchuanClient,
    product_id: str,
    *,
    shop_id: str | None = None,
    fxg_client: FxgClient | None = None,
) -> dict[str, Any]:
    """Run Qianchuan machine pre-audit (`async-check-product`) for a single product.

    Typical response shape:
    `{"status_value": "pending|passed|rejected", "dangerWords": [], "warningWords": [...]}`.
    """
    resolved_shop_id = shop_id or (
        fxg_client or FxgClient(cookies=qc_client.cookies, settings=qc_client.settings)
    ).resolve_shop_id()
    qs = urllib.parse.urlencode({"product": product_id, "shop_id": resolved_shop_id})
    resp = qc_client.get(f"{ASYNC_CHECK_PATH}?{qs}")
    try:
        return _extract_dict_data(resp.json())
    except Exception:
        return {"status_value": f"ERR:{(resp.error or resp.body)[:80]}"}


def get_doudian_product_counts(fxg_client: FxgClient) -> dict[str, Any]:
    """Fetch official product counts (`onsale`, `audit`, `unpass`, `draft`, `forbidden`, etc.)."""
    resp = fxg_client.get(
        "/product/tproduct/aggsProductCount",
        referer="https://fxg.jinritemai.com/ffa/mshop/home",
    )
    try:
        return _extract_dict_data(resp.json())
    except Exception:
        return {}


def list_doudian_products(
    fxg_client: FxgClient,
    *,
    page: int = 0,
    page_size: int = 50,
    draft_status: int = 0,
    fetch_all: bool = False,
    max_pages: int = 20,
    delay: float = 0.25,
) -> list[dict[str, Any]]:
    """Fetch non-draft products from Doudian backend (optionally paginating all pages)."""
    results: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    cur_page = page
    pages_fetched = 0

    while True:
        qs = urllib.parse.urlencode(
            {"page": cur_page, "pageSize": page_size, "draft_status": draft_status}
        )
        resp = fxg_client.get(
            f"/product/tproduct/list?{qs}",
            referer="https://fxg.jinritemai.com/ffa/mshop/home",
        )
        try:
            payload = resp.json()
            data = payload.get("data") if isinstance(payload, dict) else None
        except Exception:
            break

        if isinstance(data, list):
            batch = [item for item in data if isinstance(item, dict)]
        elif isinstance(data, dict):
            raw_items = data.get("products") or data.get("list") or []
            batch = [item for item in raw_items if isinstance(item, dict)]
        else:
            batch = []

        new_in_batch = 0
        for item in batch:
            pid = str(item.get("product_id") or item.get("id") or "")
            if pid and pid in seen_ids:
                continue
            if pid:
                seen_ids.add(pid)
            results.append(item)
            new_in_batch += 1

        pages_fetched += 1
        if not fetch_all or len(batch) < page_size or new_in_batch == 0 or pages_fetched >= max_pages:
            break
        cur_page += 1
        if delay > 0:
            time.sleep(delay)

    return results


def scan_products(
    fxg_client: FxgClient,
    qc_client: QianchuanClient,
    *,
    shop_id: str | None = None,
    delay: float = 0.3,
) -> dict[str, Any]:
    """Cross-check Doudian products against Qianchuan eligibility & machine pre-audit."""
    fxg_client.require_login()
    qc_client.require_login()

    resolved_shop_id = fxg_client.resolve_shop_id(shop_id)
    counts = get_doudian_product_counts(fxg_client)
    items = list_doudian_products(fxg_client, fetch_all=True, delay=delay)

    ids = [
        str(it.get("product_id") or it.get("id"))
        for it in items
        if it.get("product_id") or it.get("id")
    ]
    qc_infos = get_products(qc_client, ids) if ids else {}

    rows: list[dict[str, Any]] = []
    delisted: list[dict[str, Any]] = []

    for idx, it in enumerate(items, 1):
        pid = str(it.get("product_id") or it.get("id") or "")
        if not pid:
            continue
        reason = str(it.get("reason") or "")
        if "资质失效" in reason:
            delisted.append(
                {
                    "product_id": pid,
                    "name": str(it.get("name") or ""),
                    "reason": reason,
                }
            )
        qc_info = qc_infos.get(pid, {})
        audit = pre_audit_product(qc_client, pid, shop_id=resolved_shop_id, fxg_client=fxg_client)
        summary_reason = ""
        for warn in (audit.get("warningWords") or []) + (audit.get("dangerWords") or []):
            if isinstance(warn, dict):
                summary_reason = f"[{warn.get('reason_code')}] {(warn.get('reason') or '')[:40]}"
                break
        rows.append(
            {
                "product_id": pid,
                "name": str(qc_info.get("name") or it.get("name") or ""),
                "status": qc_info.get("status"),
                "check_status": qc_info.get("checkStatus"),
                "put_status": qc_info.get("putStatus"),
                "in_pool": qc_info.get("doudianInPool"),
                "pre_audit": audit.get("status_value", "?"),
                "reason": summary_reason or reason,
            }
        )
        if delay > 0 and idx < len(items):
            time.sleep(delay)

    return {
        "shop_id": resolved_shop_id,
        "counts": counts,
        "delisted": delisted,
        "rows": rows,
    }


def format_products_table(infos: dict[str, dict[str, Any]]) -> str:
    """Render Qianchuan product status dict into a readable text table."""
    lines = [
        f"{'商品ID':<20}{'名称':<26}{'st':<4}{'chk':<5}{'put':<5}{'内容场':<7}{'在池':<7}{'可购库存':<10}",
        "-" * 90,
    ]
    for pid, p in infos.items():
        lines.append(
            f"{pid:<20}{(p.get('name') or '')[:24]:<26}"
            f"{str(p.get('status')):<4}{str(p.get('checkStatus')):<5}{str(p.get('putStatus')):<5}"
            f"{str(p.get('canDeliveryInContentDomain')):<7}{str(p.get('doudianInPool')):<7}"
            f"{str(p.get('purchasableStockNum')):<10}"
        )
    return "\n".join(lines)


def format_scan_report(report: dict[str, Any]) -> str:
    """Render combined Doudian × Qianchuan scan result into a CLI report."""
    lines: list[str] = []
    counts = report.get("counts") or {}
    if counts:
        lines.append(
            f"平台计数: 在售 {counts.get('onsale')} | 审核中 {counts.get('audit')} "
            f"| 未通过 {counts.get('unpass')} | 草稿 {counts.get('draft')} "
            f"| 禁售 {counts.get('forbidden')} | 售罄 {counts.get('sell_out_new')}"
        )

    rows = report.get("rows") or []
    lines.append(f"共扫描商品 {len(rows)} 个（shop_id={report.get('shop_id')}）：")
    lines.append(
        f"{'商品ID':<20}{'名称':<24}{'st':<4}{'chk':<5}{'put':<5}{'在池':<7}{'预审':<10}原因摘要"
    )
    lines.append("-" * 110)
    for row in rows:
        lines.append(
            f"{row['product_id']:<20}{(row['name'] or '')[:22]:<24}"
            f"{str(row['status']):<4}{str(row['check_status']):<5}{str(row['put_status']):<5}"
            f"{str(row['in_pool']):<7}{str(row['pre_audit']):<10}{row['reason']}"
        )

    delisted = report.get("delisted") or []
    if delisted:
        lines.append("")
        lines.append(f"主体资质失效下架 {len(delisted)} 个（需在抖店资质中心更新后重新上架）：")
        for item in delisted:
            lines.append(f"  · [{item['product_id']}] {item['name'][:38]}")

    return "\n".join(lines)
