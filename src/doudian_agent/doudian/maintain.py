"""Endpoint catalog health check & snapshot archiving."""

from __future__ import annotations

import json
import shutil
import tarfile
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from ..client import FxgClient
from ..config import Settings, get_settings
from .catalog import load_catalog, save_catalog, top_keys


def _log(msg: str, logs_dir: Path) -> None:
    line = f"[{datetime.now():%m-%d %H:%M:%S}] {msg}"
    print(line, flush=True)
    logs_dir.mkdir(parents=True, exist_ok=True)
    with (logs_dir / "maintain.log").open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def probe_endpoint(client: FxgClient, path: str, *, existing_keys: list[str] | None = None) -> dict[str, Any]:
    """Probe a single Doudian endpoint while preserving or refreshing its top-level response keys."""
    resp = client.get(path, timeout=20)
    now = datetime.now().isoformat(timespec="seconds")

    if resp.status == 0:
        entry: dict[str, Any] = {
            "http": 0,
            "code": None,
            "size": 0,
            "ok": False,
            "err": (resp.error or "request failed")[:80],
            "at": now,
        }
        if existing_keys:
            entry["keys"] = existing_keys
        return entry

    code: Any = None
    try:
        payload = resp.json()
        if isinstance(payload, dict):
            code = payload.get("code", payload.get("st"))
    except Exception:
        pass

    ok = resp.status == 200 and code in (0, "0")
    keys = top_keys(resp.body) if ok else (existing_keys or [])
    entry = {
        "http": resp.status,
        "code": code,
        "size": len(resp.body),
        "ok": ok,
        "at": now,
    }
    if keys:
        entry["keys"] = keys
    if resp.error and not ok:
        entry["err"] = resp.error[:80]
    return entry


def archive_old_snapshots(
    *,
    data_dir: Path,
    archive_dir: Path,
    keep_days: int = 7,
    logs_dir: Path | None = None,
) -> list[str]:
    """Compress snapshot directories older than `keep_days` into `archive/` as `.tar.gz`."""
    if not data_dir.is_dir():
        return []

    cutoff = time.time() - keep_days * 86400
    old_dirs = [
        d for d in sorted(data_dir.iterdir())
        if d.is_dir() and d.name[:8].isdigit() and d.stat().st_mtime < cutoff
    ]
    if not old_dirs:
        return []

    archive_dir.mkdir(parents=True, exist_ok=True)
    archived: list[str] = []

    for snap in old_dirs:
        dest = archive_dir / f"{snap.name}.tar.gz"
        if dest.exists():
            shutil.rmtree(snap, ignore_errors=True)
            archived.append(snap.name)
            continue
        try:
            with tarfile.open(dest, "w:gz") as tar:
                tar.add(snap, arcname=snap.name)
            shutil.rmtree(snap, ignore_errors=True)
            archived.append(snap.name)
            if logs_dir:
                _log(f"  已归档 {snap.name} → {dest}", logs_dir)
        except Exception as exc:
            if logs_dir:
                _log(f"  归档 {snap.name} 失败: {str(exc)[:60]}", logs_dir)

    if logs_dir and archived:
        _log(f"归档完成：{len(archived)} 个旧快照", logs_dir)
    return archived


def run_maintain(
    *,
    delay: float = 0.7,
    archive: bool = True,
    keep_days: int | None = None,
    settings: Settings | None = None,
    client: FxgClient | None = None,
) -> dict[str, Any]:
    """Re-test every endpoint in `catalog/endpoints.json`, update status, and archive old snapshots."""
    cfg = settings or get_settings()
    fxg = client or FxgClient(settings=cfg)
    fxg.require_login()

    cat = load_catalog(cfg.endpoints_catalog)
    targets = [p for p in cat.keys() if not p.startswith("_")]
    _log(f"巡检开始：{len(targets)} 个接口", cfg.logs_dir)

    prev_ok = {p: v.get("ok") for p, v in cat.items() if isinstance(v, dict)}
    broken: list[str] = []
    recovered: list[str] = []

    for idx, path in enumerate(targets, 1):
        prev_entry = cat.get(path) if isinstance(cat.get(path), dict) else {}
        existing_keys = prev_entry.get("keys") if isinstance(prev_entry, dict) else None

        result = probe_endpoint(fxg, path, existing_keys=existing_keys)
        was_ok = prev_ok.get(path)
        cat[path] = result

        if was_ok and not result["ok"]:
            broken.append(path)
        if was_ok is False and result["ok"]:
            recovered.append(path)

        if idx % 30 == 0:
            _log(f"  进度 {idx}/{len(targets)}", cfg.logs_dir)
        if delay > 0 and idx < len(targets):
            time.sleep(delay)

    target_catalog = cfg.writable_endpoints_catalog
    save_catalog(target_catalog, cat)
    ok_count = sum(1 for v in cat.values() if isinstance(v, dict) and v.get("ok"))

    record = {
        "at": datetime.now().isoformat(timespec="seconds"),
        "total": len(targets),
        "ok": ok_count,
        "broken": broken,
        "recovered": recovered,
    }
    cfg.logs_dir.mkdir(parents=True, exist_ok=True)
    with cfg.health_history.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    _log(f"巡检完成：可用 {ok_count}/{len(targets)}", cfg.logs_dir)
    if broken:
        _log(f"  新失效 {len(broken)} 个：" + ", ".join(b[:50] for b in broken[:5]), cfg.logs_dir)
    if recovered:
        _log(f"  已恢复 {len(recovered)} 个", cfg.logs_dir)

    if archive:
        archive_old_snapshots(
            data_dir=cfg.data_dir,
            archive_dir=cfg.archive_dir,
            keep_days=keep_days if keep_days is not None else cfg.keep_days,
            logs_dir=cfg.logs_dir,
        )

    return record
