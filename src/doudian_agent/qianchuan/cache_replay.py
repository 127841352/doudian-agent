"""Extract freshly signed Qianchuan URLs from local Electron HTTP cache and replay them.

Some sensitive Qianchuan endpoints require JS-computed `msToken` + `a_bogus`
signatures and return an empty body when called bare. When the user opens those
pages in the Doudian Workbench Electron client, Chromium records the full signed
request URLs inside:

    ~/Library/Application Support/抖店工作台/Partitions/<id>/Cache/Cache_Data/*_0

Signatures expire within minutes, so run this command shortly after navigating
in the client.
"""

from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from ..client import QianchuanClient
from ..config import Settings, get_settings

_QIANCHUAN_URL_RE = re.compile(
    rb"https://qianchuan\.jinritemai\.com/[A-Za-z0-9._~:/?#\[\]@!$&()*+,;=%-]+"
)


def find_cache_dirs(app_support_dir: Path) -> list[Path]:
    """Find all Chromium `Partitions/*/Cache/Cache_Data` directories under Workbench storage."""
    if not app_support_dir.is_dir():
        return []
    dirs: list[Path] = []
    for root, _, _ in os.walk(app_support_dir):
        if root.endswith(os.path.join("Cache", "Cache_Data")) and "Partitions" in root:
            dirs.append(Path(root))
    return sorted(dirs)


def find_fresh_cache_files(
    app_support_dir: Path,
    *,
    minutes: float = 5.0,
    now: float | None = None,
) -> list[Path]:
    """Return `*_0` cache entry files modified within the last `minutes` minutes.

    Uses Python `stat().st_mtime` directly instead of BSD `find -newermt` (which
    does not support relative timestamps on macOS).
    """
    cutoff = (now if now is not None else time.time()) - minutes * 60.0
    out: list[Path] = []
    for cache_dir in find_cache_dirs(app_support_dir):
        try:
            for entry in cache_dir.iterdir():
                if not entry.name.endswith("_0") or not entry.is_file():
                    continue
                try:
                    if entry.stat().st_mtime >= cutoff:
                        out.append(entry)
                except OSError:
                    continue
        except OSError:
            continue
    return sorted(out)


def extract_signed_urls_from_bytes(
    blob: bytes,
    *,
    keywords: list[str] | None = None,
) -> list[str]:
    """Extract matching Qianchuan API URLs directly from raw binary cache bytes."""
    lowered_kw = [k.strip().lower() for k in (keywords or []) if k.strip()]
    urls: set[str] = set()
    for match in _QIANCHUAN_URL_RE.finditer(blob):
        url = match.group(0).decode("ascii", "ignore")
        if "/ad/api" not in url and "/copilot" not in url:
            continue
        if lowered_kw and not any(k in url.lower() for k in lowered_kw):
            continue
        urls.add(url)
    return sorted(urls)


def extract_signed_urls(
    files: list[Path],
    *,
    keywords: list[str] | None = None,
) -> list[str]:
    """Scan binary cache files and return deduplicated matching Qianchuan API URLs."""
    urls: set[str] = set()
    for file_path in files:
        try:
            blob = file_path.read_bytes()
        except OSError:
            continue
        urls.update(extract_signed_urls_from_bytes(blob, keywords=keywords))
    return sorted(urls)


def run_cache_replay(
    *,
    minutes: float = 5.0,
    keywords: list[str] | None = None,
    settings: Settings | None = None,
    client: QianchuanClient | None = None,
) -> dict[str, Any]:
    """Scan recent Workbench HTTP cache entries, extract signed URLs, and replay immediately."""
    cfg = settings or get_settings()
    qc = client or QianchuanClient(settings=cfg)

    print(f"[1/3] 扫描最近 {minutes:g} 分钟的客户端 HTTP 缓存 ...", flush=True)
    files = find_fresh_cache_files(cfg.app_support_dir, minutes=minutes)
    print(f"      缓存条目: {len(files)}", flush=True)
    if not files:
        print("      没有新缓存 —— 请确认客户端千川页面已打开且在最近几分钟内操作过", flush=True)
        return {"files": 0, "urls": 0, "ok": 0, "outdir": None}

    print("[2/3] 提取带签名的千川 URL ...", flush=True)
    urls = extract_signed_urls(files, keywords=keywords)
    print(f"      URL: {len(urls)}", flush=True)
    for url in urls:
        print("      ", url.split("?", 1)[0], flush=True)
    if not urls:
        return {"files": len(files), "urls": 0, "ok": 0, "outdir": None}

    print("[3/3] 立即重放（签名有时效，尽快）...", flush=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    outdir = cfg.data_dir / "qc_replay" / stamp
    outdir.mkdir(parents=True, exist_ok=True)

    ok_count = 0
    for idx, url in enumerate(urls):
        resp = qc.replay_url(url)
        name = url.split("?", 1)[0].rstrip("/").split("/")[-1] or "root"
        safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", name)[:60]
        out_file = outdir / f"{idx:02d}_{safe_name}.json"
        out_file.write_text(
            json.dumps(
                {"url": url, "status": resp.status, "body": resp.body},
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        non_empty = resp.status == 200 and len(resp.body) > 2
        if non_empty:
            ok_count += 1
        tag = "OK " if non_empty else "空 "
        print(f"      {tag}{resp.status} {len(resp.body):7d}B  {safe_name}", flush=True)

    print(f"\n产出目录: {outdir}", flush=True)
    return {"files": len(files), "urls": len(urls), "ok": ok_count, "outdir": str(outdir)}
