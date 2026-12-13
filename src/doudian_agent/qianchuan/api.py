"""Qianchuan (`qianchuan.jinritemai.com`) direct HTTP helpers.

Qianchuan shares the `.jinritemai.com` session cookie with Doudian Workbench, so
most endpoints can be called directly via HTTP without browser automation or
`msToken`/`a_bogus` signing.

Notes on Qianchuan error semantics:
- Error code `40002` ("路径权限校验失败") typically indicates the endpoint path
  does not exist, not anti-bot blocking.
- Responses containing `Field "X" is required` (JSON-escaped in `rpcMessage`)
  confirm the endpoint exists and simply needs parameter `X`.
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from ..client import HttpResponse, QianchuanClient


def parse_probe_verdict(body: str) -> str:
    """Classify a Qianchuan probe response body into a structured verdict."""
    if "40002" in body:
        return "not_found"
    if "Field " in body and "is required" in body:
        field = body.split("Field ", 1)[1].split(" is required", 1)[0].strip('\\"')
        return f"exists_missing_param:{field}"
    if '"status_code":0' in body or "success" in body:
        return "ok"
    return "unknown"


def probe_endpoint(client: QianchuanClient, path: str) -> tuple[str, HttpResponse]:
    """Probe whether a Qianchuan POST endpoint exists or reports missing fields."""
    resp = client.post(path, {})
    return parse_probe_verdict(resp.body), resp


def list_uni_promotion_summary(
    client: QianchuanClient,
    *,
    mar_goal: int = 1,
    start: str | None = None,
    end: str | None = None,
    metrics: list[str] | None = None,
    page: int = 1,
    size: int = 10,
) -> HttpResponse:
    """Fetch Qianchuan Uni-Promotion (全域推广) campaign summary list.

    Backend Go struct field names are case-sensitive:
    `AdFilter.MarGoal`, `AdFilter.StartTime`, `AdFilter.EndTime`, `Metrics`.
    """
    if end is None:
        end = datetime.now().strftime("%Y-%m-%d")
    if start is None:
        start = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")

    body: dict[str, Any] = {
        "AdFilter": {
            "MarGoal": int(mar_goal),
            "StartTime": start,
            "EndTime": end,
        },
        "Metrics": metrics or [],
        "PageNum": page,
        "PageSize": size,
    }
    return client.post("/ad/api/pmc/v1/uni-promotion/ad/list-summary", body)


def sweep_catalog(
    client: QianchuanClient,
    catalog_path: Path,
    *,
    sleep: float = 0.25,
) -> tuple[list[tuple[int, str, str]], list[tuple[int, str, str]]]:
    """Health-check all GET endpoints recorded in `qianchuan.json`."""
    client.require_login()
    data = json.loads(catalog_path.read_text(encoding="utf-8"))
    ok_list: list[tuple[int, str, str]] = []
    bad_list: list[tuple[int, str, str]] = []

    entries = [x for x in data.get("verified", []) if x.get("method") == "GET"]
    for idx, entry in enumerate(entries, 1):
        path = entry["path"]
        resp = client.get(path)
        good = resp.status == 200 and ("status_code" in resp.body or '"data"' in resp.body)
        target = ok_list if good else bad_list
        target.append((resp.status, path, resp.body[:100]))
        if sleep > 0 and idx < len(entries):
            time.sleep(sleep)

    return ok_list, bad_list
