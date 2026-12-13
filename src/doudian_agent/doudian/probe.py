"""Probe candidate Doudian endpoints and auto-fix endpoints that require query params."""

from __future__ import annotations

import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from ..client import FxgClient
from ..config import FXG_BASE_URL, Settings, get_settings
from .catalog import load_catalog, save_catalog
from .maintain import probe_endpoint


def build_param_candidates(shop_id: str) -> dict[str, list[str]]:
    """Build parameter candidates for endpoints known to require query params."""
    d1 = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
    d0 = datetime.now().strftime("%Y-%m-%d")
    d1c = (datetime.now() - timedelta(days=7)).strftime("%Y%m%d")
    d0c = datetime.now().strftime("%Y%m%d")

    return {
        "/api/only_server/config/get": ["app_id=4272"],
        "/compass_api/fe_dynamic/page/schema/v2": [
            "pageKey=search",
            "pageKey=mcompass_search",
            "pageKey=shop_search",
        ],
        "/compass_api/config_center/data_range_v2": [
            "data_type=1",
            "page_key=search",
            "data_type=1&page_key=search",
        ],
        "/compass_api/config_center/category/cate_list": [
            "level=1",
            "category_id=0",
            "level=1&category_id=0",
        ],
        "/compass_api/shop/mall/search_diagnosis/batch_tool_card_v2": [
            f"start_date={d1}&end_date={d0}",
            f"start_date={d1c}&end_date={d0c}",
        ],
        "/compass_api/shop/mall/search_diagnosis/tab_num_v2": [
            f"start_date={d1}&end_date={d0}",
            f"start_date={d1c}&end_date={d0c}",
        ],
        "/compass_api/shop/mall/dd_search/search_analysis/core_data": [
            f"start_date={d1}&end_date={d0}&tab=all",
            f"start_date={d1c}&end_date={d0c}",
        ],
        "/compass_api/shop/mall/dd_search/search_analysis/core_data_trend_v2": [
            f"start_date={d1}&end_date={d0}",
            f"start_date={d1c}&end_date={d0c}",
        ],
        "/compass_api/shop/mall/dd_search/after_watch/author_video_list": [
            f"start_date={d1}&end_date={d0}&page=0&pageSize=10",
            f"start_date={d1c}&end_date={d0c}&page=0&pageSize=10",
        ],
        "/compass_api/shop/video/account_analysis/core_index": [
            f"start_date={d1}&end_date={d0}",
            f"start_date={d1c}&end_date={d0c}",
        ],
        "/product/tproduct/listTractionItems": ["tab=onSale"],
        "/product/tproduct/getProductGroupList": ["pageSize=100"],
        "/api/order/getPackageConfig": [f"shop_id={shop_id}", "order_id="],
        "/doudian/ai/common_suggest": ["biz_type=1&product_scene_id=14&suggest_biz_type=1"],
        "/product_diagnose/tproduct/get_diagnose_product_list": [
            "page=0&pageSize=20",
            "page=0&pageSize=20&tab=all",
            "page=0&pageSize=20&status=1",
        ],
        "/shopuser/power/getPackageFastTagInfo": [f"shop_id={shop_id}"],
        "/api/marketing/member/shop/status": [f"shop_id={shop_id}"],
        "/api/marketing/audience/get_operation_strategy_audience": [
            f"shop_id={shop_id}&page=0&pageSize=20"
        ],
        "/marketing/activity/v1/get_activity_gray": ["activity_id=0", "business_type=1"],
        "/ecomauth/loginv1/sso_mode": ["app_id=4272"],
        "/ecomauth/loginv1/get_login_user_detail_info": ["app_id=4272"],
    }


def run_probe(
    paths_file: Path,
    *,
    limit: int | None = None,
    delay: float = 0.8,
    settings: Settings | None = None,
    client: FxgClient | None = None,
) -> dict[str, Any]:
    """Probe candidate paths from a newline-delimited file and merge results into `endpoints.json`."""
    cfg = settings or get_settings()
    fxg = client or FxgClient(settings=cfg)
    fxg.require_login()

    raw_lines = paths_file.read_text(encoding="utf-8").splitlines()
    paths: list[str] = []
    for line in raw_lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        cleaned = stripped.replace(FXG_BASE_URL, "")
        if not cleaned.startswith("/"):
            cleaned = f"/{cleaned}"
        paths.append(cleaned)

    cat = load_catalog(cfg.endpoints_catalog)
    target_catalog = cfg.writable_endpoints_catalog
    todo = [p for p in paths if p not in cat]
    if limit is not None:
        todo = todo[:limit]

    print(f"待探测 {len(todo)} / 总 {len(paths)}", flush=True)
    for idx, path in enumerate(todo, 1):
        res = probe_endpoint(fxg, path)
        cat[path] = res
        flag = "✓" if res["ok"] else "✗"
        print(f"  {idx:3d} {flag} {path[:62]:62s} http={res['http']} size={res['size']}", flush=True)
        if idx % 20 == 0:
            save_catalog(target_catalog, cat)
        if delay > 0 and idx < len(todo):
            time.sleep(delay)

    save_catalog(target_catalog, cat)
    ok_count = sum(1 for v in cat.values() if isinstance(v, dict) and v.get("ok"))
    print(f"\n目录完成: {ok_count}/{len(cat)} 个接口可用 → {target_catalog}")
    return {"probed": len(todo), "ok": ok_count, "total": len(cat)}


def run_fix_params(
    *,
    shop_id: str | None = None,
    delay: float = 0.5,
    settings: Settings | None = None,
    client: FxgClient | None = None,
) -> dict[str, str]:
    """Try candidate query params on failing Doudian endpoints and save fixed paths."""
    cfg = settings or get_settings()
    fxg = client or FxgClient(settings=cfg)
    resolved_shop_id = fxg.resolve_shop_id(shop_id)

    cat = load_catalog(cfg.endpoints_catalog)
    candidates = build_param_candidates(resolved_shop_id)
    fixed: dict[str, str] = {}

    for base, variants in candidates.items():
        if base in cat and isinstance(cat[base], dict) and cat[base].get("ok"):
            continue
        hit: tuple[str, dict[str, Any]] | None = None
        for qs in variants:
            full_path = f"{base}{'&' if '?' in base else '?'}{qs}"
            res = probe_endpoint(fxg, full_path)
            if res["ok"]:
                hit = (full_path, res)
                break
            if delay > 0:
                time.sleep(delay)

        if hit:
            full_path, res = hit
            fixed[base] = full_path
            print(f"  ✓ 修复 {base[:56]:56s} 响应 {res['size']}B", flush=True)
            cat.pop(base, None)
            res["fixed_from"] = base
            cat[full_path] = res
        else:
            print(f"  ✗ 未修复 {base[:56]}", flush=True)

    target_catalog = cfg.writable_endpoints_catalog
    save_catalog(target_catalog, cat)
    ok_count = sum(1 for v in cat.values() if isinstance(v, dict) and v.get("ok"))
    print(f"\n修复 {len(fixed)} 个 → 目录可用接口: {ok_count}/{len(cat)}（已写入 {target_catalog}）")
    return fixed
