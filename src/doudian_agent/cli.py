"""Unified command-line interface for doudian-agent (抖店 Agent 助理)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .auth import AuthError, decrypt_workbench_cookies
from .client import FxgClient, QianchuanClient
from .config import get_settings
from .docs_gen import generate_api_docs
from .doudian.crawl import run_crawl
from .doudian.maintain import run_maintain
from .doudian.probe import run_fix_params, run_probe
from .qianchuan.api import list_uni_promotion_summary, probe_endpoint, sweep_catalog
from .qianchuan.cache_replay import run_cache_replay
from .qianchuan.product import (
    check_text,
    format_products_table,
    format_scan_report,
    get_ad_detail,
    get_products,
    pre_audit_product,
    scan_products,
)


def _cmd_auth_check(_args: argparse.Namespace) -> int:
    cfg = get_settings()
    cookies = decrypt_workbench_cookies(cfg)
    has_sid = "已存在" if cookies.get("sessionid") else "缺失"
    print(f"Cookie 解密成功：共 {len(cookies)} 条（sessionid={has_sid}）")

    fxg = FxgClient(cookies=cookies, settings=cfg)
    fxg_ok, fxg_info = fxg.whoami()
    print("抖店后台:", "已登录" if fxg_ok else "未登录/已失效", json.dumps(fxg_info, ensure_ascii=False))

    qc = QianchuanClient(cookies=cookies, settings=cfg)
    qc_ok, qc_info = qc.whoami()
    print("巨量千川:", "已登录" if qc_ok else "未登录/已失效", json.dumps(qc_info, ensure_ascii=False))

    return 0 if (fxg_ok or qc_ok) else 1


def _cmd_crawl(args: argparse.Namespace) -> int:
    run_crawl(core_only=args.core, delay=args.delay)
    return 0


def _cmd_maintain(args: argparse.Namespace) -> int:
    run_maintain(
        delay=args.delay,
        archive=not args.no_archive,
        keep_days=args.keep_days,
    )
    return 0


def _cmd_probe(args: argparse.Namespace) -> int:
    run_probe(Path(args.paths_file), limit=args.limit, delay=args.delay)
    return 0


def _cmd_fix_params(args: argparse.Namespace) -> int:
    run_fix_params(shop_id=args.shop_id, delay=args.delay)
    return 0


def _cmd_docs(args: argparse.Namespace) -> int:
    out = Path(args.output) if args.output else None
    dest = generate_api_docs(output_path=out)
    line_count = len(dest.read_text(encoding="utf-8").splitlines())
    print(f"{dest} 已生成（{line_count} 行）")
    return 0


def _cmd_qc_whoami(_args: argparse.Namespace) -> int:
    qc = QianchuanClient()
    ok, info = qc.whoami()
    print("已登录" if ok else "未登录/已失效", json.dumps(info, ensure_ascii=False))
    return 0 if ok else 1


def _cmd_qc_get(args: argparse.Namespace) -> int:
    qc = QianchuanClient()
    resp = qc.get(args.path)
    print(resp.status, resp.body[: args.max_chars] if args.max_chars else resp.body)
    return 0 if resp.status == 200 else 1


def _cmd_qc_post(args: argparse.Namespace) -> int:
    qc = QianchuanClient()
    body = json.loads(args.body) if args.body else {}
    resp = qc.post(args.path, body)
    print(resp.status, resp.body[: args.max_chars] if args.max_chars else resp.body)
    return 0 if resp.status == 200 else 1


def _cmd_qc_probe(args: argparse.Namespace) -> int:
    qc = QianchuanClient()
    verdict, resp = probe_endpoint(qc, args.path)
    print(f"{verdict:26s} http={resp.status} {resp.body[:200]}")
    return 0


def _cmd_qc_summary(args: argparse.Namespace) -> int:
    qc = QianchuanClient()
    resp = list_uni_promotion_summary(
        qc,
        mar_goal=args.mar_goal,
        start=args.start,
        end=args.end,
        page=args.page,
        size=args.size,
    )
    print(resp.status, resp.body[: args.max_chars] if args.max_chars else resp.body)
    return 0 if resp.status == 200 else 1


def _cmd_qc_sweep(args: argparse.Namespace) -> int:
    cfg = get_settings()
    qc = QianchuanClient(settings=cfg)
    ok, bad = sweep_catalog(qc, cfg.qianchuan_catalog, sleep=args.sleep)
    print(f"可用 {len(ok)} / 不可用 {len(bad)}")
    for status, path, _ in ok:
        print(f"  OK  {status} {path}")
    if args.show_bad and bad:
        print("\n不可用接口:")
        for status, path, snippet in bad:
            print(f"  BAD {status} {path}  {snippet}")
    return 0


def _cmd_qc_products(args: argparse.Namespace) -> int:
    qc = QianchuanClient()
    ids = [x.strip() for x in args.product_ids.split(",") if x.strip()]
    infos = get_products(qc, ids)
    print(format_products_table(infos))
    return 0


def _cmd_qc_ad(args: argparse.Namespace) -> int:
    qc = QianchuanClient()
    data = get_ad_detail(qc, args.ad_id, aavid=args.aavid, delivery_scene=args.scene)
    if not data:
        print(f"未获取到计划 {args.ad_id} 的详情（请确认 adId 正确且当前账户有权限）。", file=sys.stderr)
        return 1
    info = data.get("adDetailInfo") or {}
    goods = data.get("goodsInfos") or []
    print(
        "计划:", info.get("name"),
        "| 状态:", info.get("adDeliveryName"),
        "| marGoal:", info.get("marGoal"),
    )
    print(format_products_table({g["id"]: g for g in goods if isinstance(g, dict) and g.get("id")}))
    return 0


def _cmd_qc_text(args: argparse.Namespace) -> int:
    qc = QianchuanClient()
    result = check_text(qc, args.text, aavid=args.aavid)
    print("判定:", result.get("status_value"))
    print("危险词:", json.dumps(result.get("dangerWords"), ensure_ascii=False))
    print("警示词:", json.dumps(result.get("warningWords"), ensure_ascii=False))
    return 0


def _cmd_qc_check(args: argparse.Namespace) -> int:
    qc = QianchuanClient()
    result = pre_audit_product(qc, args.product_id, shop_id=args.shop_id)
    print("预审状态:", result.get("status_value"))
    for w in result.get("warningWords") or []:
        if isinstance(w, dict):
            print(f"  警告[{w.get('reason_code')}]:", w.get("reason"))
    for w in result.get("dangerWords") or []:
        print("  危险:", json.dumps(w, ensure_ascii=False)[:300])
    if not (result.get("warningWords") or result.get("dangerWords")):
        print("  （无附加原因）")
    return 0


def _cmd_qc_scan(args: argparse.Namespace) -> int:
    cfg = get_settings()
    cookies = decrypt_workbench_cookies(cfg)
    fxg = FxgClient(cookies=cookies, settings=cfg)
    qc = QianchuanClient(cookies=cookies, settings=cfg)
    report = scan_products(fxg, qc, shop_id=args.shop_id, delay=args.delay)
    print(format_scan_report(report))
    return 0


def _cmd_qc_replay(args: argparse.Namespace) -> int:
    keywords = [k.strip() for k in args.only.split(",")] if args.only else None
    run_cache_replay(minutes=args.minutes, keywords=keywords)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="doudian-agent",
        description="抖店 Agent 助理 — macOS 抖店工作台 & 巨量千川本地会话直连 CLI",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    sub = parser.add_subparsers(dest="command", required=True)

    # auth
    p_auth = sub.add_parser("auth", help="检查本地 Cookie 解密与双端登录态")
    auth_sub = p_auth.add_subparsers(dest="auth_cmd", required=True)
    p_auth_check = auth_sub.add_parser("check", help="验证抖店后台与千川会话有效性")
    p_auth_check.set_defaults(func=_cmd_auth_check)

    # crawl
    p_crawl = sub.add_parser("crawl", help="抓取抖店后台已验证接口数据")
    p_crawl.add_argument("--core", action="store_true", help="仅抓取核心业务接口（更快）")
    p_crawl.add_argument("--delay", type=float, default=0.9, help="请求间隔秒数（默认 0.9）")
    p_crawl.set_defaults(func=_cmd_crawl)

    # maintain
    p_mt = sub.add_parser("maintain", help="全量接口健康巡检并归档旧快照")
    p_mt.add_argument("--delay", type=float, default=0.7, help="请求间隔秒数（默认 0.7）")
    p_mt.add_argument("--keep-days", type=int, default=None, help="保留热数据快照天数（默认 7）")
    p_mt.add_argument("--no-archive", action="store_true", help="跳过旧快照归档")
    p_mt.set_defaults(func=_cmd_maintain)

    # probe
    p_probe = sub.add_parser("probe", help="批量探测候选抖店接口路径并并入目录")
    p_probe.add_argument("paths_file", help="候选路径文件（每行一个路径）")
    p_probe.add_argument("--limit", type=int, default=None, help="最多探测前 N 条")
    p_probe.add_argument("--delay", type=float, default=0.8, help="请求间隔秒数（默认 0.8）")
    p_probe.set_defaults(func=_cmd_probe)

    # fix-params
    p_fix = sub.add_parser("fix-params", help="对缺参失效的抖店接口尝试参数补全")
    p_fix.add_argument("--shop-id", default=None, help="手动指定 shop_id（默认自动查询）")
    p_fix.add_argument("--delay", type=float, default=0.5, help="请求间隔秒数（默认 0.5）")
    p_fix.set_defaults(func=_cmd_fix_params)

    # docs
    p_docs = sub.add_parser("docs", help="根据 catalog/ 重新生成 docs/API.md")
    p_docs.add_argument("-o", "--output", default=None, help="输出路径（默认 docs/API.md）")
    p_docs.set_defaults(func=_cmd_docs)

    # qc (qianchuan)
    p_qc = sub.add_parser("qc", help="巨量千川直连、商品预审与客户端缓存重放")
    qc_sub = p_qc.add_subparsers(dest="qc_cmd", required=True)

    p_qc_who = qc_sub.add_parser("whoami", help="验证千川登录态并打印 adv_id")
    p_qc_who.set_defaults(func=_cmd_qc_whoami)

    p_qc_get = qc_sub.add_parser("get", help="千川 GET 直连")
    p_qc_get.add_argument("path", help="以 / 开头的接口路径")
    p_qc_get.add_argument("--max-chars", type=int, default=2000, help="最多打印字符数，0 表示不截断")
    p_qc_get.set_defaults(func=_cmd_qc_get)

    p_qc_post = qc_sub.add_parser("post", help="千川 JSON POST 直连")
    p_qc_post.add_argument("path", help="以 / 开头的接口路径")
    p_qc_post.add_argument("body", nargs="?", default=None, help="JSON 请求体字符串")
    p_qc_post.add_argument("--max-chars", type=int, default=2000, help="最多打印字符数，0 表示不截断")
    p_qc_post.set_defaults(func=_cmd_qc_post)

    p_qc_probe = qc_sub.add_parser("probe", help="探测千川接口是否存在或缺失必填字段")
    p_qc_probe.add_argument("path", help="以 / 开头的接口路径")
    p_qc_probe.set_defaults(func=_cmd_qc_probe)

    p_qc_sum = qc_sub.add_parser("summary", help="获取全域推广（乘方）计划列表")
    p_qc_sum.add_argument("--mar-goal", type=int, default=1, help="营销目标（默认 1）")
    p_qc_sum.add_argument("--start", default=None, help="起始日期 YYYY-MM-DD（默认近 30 天）")
    p_qc_sum.add_argument("--end", default=None, help="结束日期 YYYY-MM-DD（默认今天）")
    p_qc_sum.add_argument("--page", type=int, default=1, help="页码（默认 1）")
    p_qc_sum.add_argument("--size", type=int, default=10, help="每页条数（默认 10）")
    p_qc_sum.add_argument("--max-chars", type=int, default=2000, help="最多打印字符数，0 表示不截断")
    p_qc_sum.set_defaults(func=_cmd_qc_summary)

    p_qc_sweep = qc_sub.add_parser("sweep", help="巡检 catalog/qianchuan.json 中全部 GET 接口")
    p_qc_sweep.add_argument("--sleep", type=float, default=0.25, help="请求间隔秒数（默认 0.25）")
    p_qc_sweep.add_argument("--show-bad", action="store_true", help="同时打印不可用接口列表")
    p_qc_sweep.set_defaults(func=_cmd_qc_sweep)

    p_qc_prod = qc_sub.add_parser("products", help="查询商品在千川侧的投放状态")
    p_qc_prod.add_argument("product_ids", help="商品 ID（多个用逗号分隔）")
    p_qc_prod.set_defaults(func=_cmd_qc_products)

    p_qc_ad = qc_sub.add_parser("ad", help="查询千川计划详情及绑定商品")
    p_qc_ad.add_argument("ad_id", help="计划 adId")
    p_qc_ad.add_argument("--aavid", default=None, help="广告主 ID（默认自动获取）")
    p_qc_ad.add_argument("--scene", type=int, default=1, help="deliveryScene（默认 1）")
    p_qc_ad.set_defaults(func=_cmd_qc_ad)

    p_qc_text = qc_sub.add_parser("text", help="广告文案违禁词/警示词检测")
    p_qc_text.add_argument("text", help="待检测文案")
    p_qc_text.add_argument("--aavid", default=None, help="广告主 ID（默认自动获取）")
    p_qc_text.set_defaults(func=_cmd_qc_text)

    p_qc_check = qc_sub.add_parser("check", help="单商品千川机审预审（不可投放判定源）")
    p_qc_check.add_argument("product_id", help="商品 ID")
    p_qc_check.add_argument("--shop-id", default=None, help="店铺 ID（默认自动获取）")
    p_qc_check.set_defaults(func=_cmd_qc_check)

    p_qc_scan = qc_sub.add_parser("scan", help="抖店在售商品 × 千川投放状态与机审预审全量对比")
    p_qc_scan.add_argument("--shop-id", default=None, help="店铺 ID（默认自动获取）")
    p_qc_scan.add_argument("--delay", type=float, default=0.3, help="请求间隔秒数（默认 0.3）")
    p_qc_scan.set_defaults(func=_cmd_qc_scan)

    p_qc_replay = qc_sub.add_parser("replay", help="从客户端 HTTP 缓存提取新鲜签名 URL 并立即重放")
    p_qc_replay.add_argument("--minutes", type=float, default=5.0, help="扫描最近 N 分钟缓存（默认 5）")
    p_qc_replay.add_argument("--only", default=None, help="仅重放含指定关键字的 URL（逗号分隔）")
    p_qc_replay.set_defaults(func=_cmd_qc_replay)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (AuthError, RuntimeError, FileNotFoundError, json.JSONDecodeError) as exc:
        print(f"错误: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n已中止。", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
