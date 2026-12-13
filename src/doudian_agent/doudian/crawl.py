"""Doudian merchant backend direct-HTTP crawler."""

from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from ..client import FxgClient
from ..config import Settings, get_settings
from .catalog import CORE_ENDPOINTS, categorize, load_catalog, slug


def _log(msg: str, logs_dir: Path) -> None:
    line = f"[{datetime.now():%m-%d %H:%M:%S}] {msg}"
    print(line, flush=True)
    logs_dir.mkdir(parents=True, exist_ok=True)
    with (logs_dir / "crawl.log").open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def run_crawl(
    *,
    core_only: bool = False,
    delay: float = 0.9,
    settings: Settings | None = None,
    client: FxgClient | None = None,
) -> dict[str, Any]:
    """Crawl verified Doudian endpoints and persist categorized JSON snapshots under `data/`."""
    cfg = settings or get_settings()
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    cfg.logs_dir.mkdir(parents=True, exist_ok=True)

    fxg = client or FxgClient(settings=cfg)
    ck = fxg.cookies
    fxg.require_login()
    _log(f"登录态校验通过（{len(ck)} 条 cookie）", cfg.logs_dir)

    if core_only:
        targets = list(CORE_ENDPOINTS)
    else:
        cat = load_catalog(cfg.endpoints_catalog)
        targets = [p for p, v in cat.items() if isinstance(v, dict) and v.get("ok")]
        for c in CORE_ENDPOINTS:
            if c not in targets:
                targets.append(c)

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    outdir = cfg.data_dir / ts
    outdir.mkdir(parents=True, exist_ok=True)

    summary: dict[str, list[dict[str, Any]]] = {}
    ok = 0
    fail = 0

    for idx, path in enumerate(targets, 1):
        body: str | None = None
        for attempt in range(2):
            resp = fxg.get(path, timeout=25)
            if resp.ok_fxg:
                body = resp.body
                break
            if attempt == 0:
                time.sleep(2.5)

        if body is not None:
            cat_name = categorize(path)
            sub = outdir / cat_name
            sub.mkdir(parents=True, exist_ok=True)
            (sub / f"{slug(path)}.json").write_text(body, encoding="utf-8")
            summary.setdefault(cat_name, []).append({"path": path, "size": len(body)})
            ok += 1
        else:
            fail += 1

        if idx % 20 == 0:
            _log(f"  进度 {idx}/{len(targets)}（成功 {ok}）", cfg.logs_dir)
        if delay > 0 and idx < len(targets):
            time.sleep(delay)

    index_payload = {"time": ts, "ok": ok, "fail": fail, "categories": summary}
    index_text = json.dumps(index_payload, ensure_ascii=False, indent=2) + "\n"
    (outdir / "_index.json").write_text(index_text, encoding="utf-8")
    (cfg.data_dir / "latest_index.json").write_text(index_text, encoding="utf-8")

    _log(f"完成: 成功 {ok} / 失败 {fail} → {outdir}", cfg.logs_dir)
    for category, items in sorted(summary.items(), key=lambda x: -len(x[1])):
        _log(f"   {category:8s} {len(items)} 个接口", cfg.logs_dir)

    return index_payload
