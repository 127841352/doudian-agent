"""Generate human- and AI-readable `docs/API.md` directly from catalog JSON files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .config import Settings, get_settings
from .doudian.catalog import categorize


def _fmt_size(size: int) -> str:
    if size >= 1024:
        return f"{size // 1024}KB"
    if size > 0:
        return f"{size}B"
    return "—"


def render_api_markdown(
    endpoints: dict[str, Any],
    qianchuan: dict[str, Any] | None = None,
) -> str:
    """Render sanitized Doudian + Qianchuan endpoint catalogs as Markdown."""
    ok_items = [
        (path, info)
        for path, info in endpoints.items()
        if isinstance(info, dict) and info.get("ok")
    ]
    bad_items = [
        (path, info)
        for path, info in endpoints.items()
        if isinstance(info, dict) and not info.get("ok")
    ]

    grouped: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    for path, info in ok_items:
        grouped.setdefault(categorize(path), []).append((path, info))

    lines: list[str] = [
        "# 抖店 / 千川接口清单（工作台客户端直连 · 已实测）",
        "",
        f"- 抖店（`fxg.jinritemai.com`）：收录 **{len(ok_items) + len(bad_items)}** 个，已验证可用 **{len(ok_items)}** 个",
    ]

    qc_verified = (qianchuan or {}).get("verified", [])
    qc_uniq: dict[tuple[str, str], dict[str, Any]] = {}
    for item in qc_verified:
        key = (str(item.get("method", "GET")).upper(), str(item.get("path", "")))
        if key[1]:
            qc_uniq.setdefault(key, item)

    if qc_uniq:
        lines.append(
            f"- 千川（`qianchuan.jinritemai.com`）：已验证去重 **{len(qc_uniq)}** 个（与抖店共用 `.jinritemai.com` 会话 Cookie）"
        )

    lines.extend(
        [
            "",
            "> 本文件由 `doudian-agent docs`（或 `scripts/gen_api_md.py`）根据内置接口目录自动生成，不含任何账号 ID 或凭证信息。",
            "",
            "调用方式：`GET https://fxg.jinritemai.com<路径>`（自动补充 `appid=1`），请求头携带抖店工作台解密出的 `.jinritemai.com` Cookie。",
            "",
            "---",
            "",
            "## 一、抖店后台接口（`fxg.jinritemai.com`）",
            "",
        ]
    )

    for category, items in sorted(grouped.items(), key=lambda x: (-len(x[1]), x[0])):
        lines.append(f"### {category}（{len(items)} 个）")
        lines.append("")
        lines.append("| 接口路径 | 参考大小 | 顶层字段 |")
        lines.append("|---|---:|---|")
        for path, info in sorted(items, key=lambda x: (-int(x[1].get("size") or 0), x[0])):
            keys = "、".join(str(k) for k in (info.get("keys") or [])[:5])
            lines.append(f"| `{path}` | {_fmt_size(int(info.get('size') or 0))} | {keys} |")
        lines.append("")

    if qc_uniq:
        lines.extend(
            [
                "---",
                "",
                "## 二、千川广告接口（`qianchuan.jinritemai.com`）",
                "",
                f"- 已验证去重：**{len(qc_uniq)}** 个接口",
                "- 大多数接口可直接复用工作台 `.jinritemai.com` Cookie 纯 HTTP 调用（`doudian-agent qc get/post`）。",
                "- 少数需 `msToken`/`a_bogus` 签名的页面接口，可通过 `doudian-agent qc replay` 从客户端本地 HTTP 缓存提取新鲜签名 URL 后立即重放。",
                "",
                "| 方法 | 接口路径 | 参考大小 | 备注 |",
                "|---|---|---:|---|",
            ]
        )
        sorted_qc = sorted(
            qc_uniq.values(),
            key=lambda x: (0 if x.get("note") else 1, -int(x.get("size") or 0), x.get("path", "")),
        )
        for item in sorted_qc:
            method = str(item.get("method", "GET")).upper()
            path = str(item.get("path", ""))
            size = _fmt_size(int(item.get("size") or 0))
            note = str(item.get("note") or "").replace("|", "\\|")
            lines.append(f"| `{method}` | `{path}` | {size} | {note} |")
        lines.append("")

    if bad_items:
        lines.extend(
            [
                "---",
                "",
                f"## 三、暂不可用 / 需补充参数的抖店接口（{len(bad_items)} 个）",
                "",
            ]
        )
        for path, info in sorted(bad_items, key=lambda x: x[0]):
            err = info.get("err")
            code = info.get("code")
            if err:
                reason = str(err)
            elif code is not None:
                reason = f"返回非 0 状态码（code={code}）"
            else:
                reason = "需补充参数或权限"
            lines.append(f"- `{path}` — {reason}")
        lines.append("")

    return "\n".join(lines)


def generate_api_docs(
    *,
    output_path: Path | None = None,
    settings: Settings | None = None,
) -> Path:
    """Read catalog JSONs and write `docs/API.md`."""
    cfg = settings or get_settings()
    endpoints = (
        json.loads(cfg.endpoints_catalog.read_text(encoding="utf-8"))
        if cfg.endpoints_catalog.is_file()
        else {}
    )
    qianchuan = (
        json.loads(cfg.qianchuan_catalog.read_text(encoding="utf-8"))
        if cfg.qianchuan_catalog.is_file()
        else None
    )

    dest = output_path or (cfg.work_dir / "docs" / "API.md")
    dest.parent.mkdir(parents=True, exist_ok=True)
    markdown = render_api_markdown(endpoints, qianchuan)
    dest.write_text(markdown, encoding="utf-8")
    return dest
