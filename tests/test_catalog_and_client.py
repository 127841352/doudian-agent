"""Unit tests for catalog helpers, URL normalization, fail-fast checks, pagination, and docs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from doudian_agent.auth import AuthError
from doudian_agent.client import FxgClient, HttpResponse, QianchuanClient
from doudian_agent.config import BUNDLED_CATALOG_DIR, Settings
from doudian_agent.docs_gen import render_api_markdown
from doudian_agent.doudian.catalog import categorize, slug, top_keys
from doudian_agent.doudian.crawl import run_crawl
from doudian_agent.doudian.maintain import run_maintain
from doudian_agent.qianchuan.api import parse_probe_verdict, sweep_catalog
from doudian_agent.qianchuan.product import list_doudian_products, product_detail_body


class _FakeFxgClient(FxgClient):
    def __init__(self, responses: dict[str, HttpResponse], settings: Settings) -> None:
        super().__init__(cookies={"sessionid": "dummy"}, settings=settings)
        self._responses = responses
        self.calls: list[str] = []

    def get(
        self,
        path: str,
        *,
        timeout: int = 25,
        referer: str | None = None,
        ensure_appid: bool = True,
    ) -> HttpResponse:
        self.calls.append(path)
        return self._responses.get(path, HttpResponse(200, '{"code": 0, "data": {}}'))


class _FakeQcClient(QianchuanClient):
    def __init__(self, responses: dict[str, HttpResponse], settings: Settings) -> None:
        super().__init__(cookies={"sessionid": "dummy"}, settings=settings)
        self._responses = responses
        self.calls: list[str] = []

    def get(self, path: str, *, timeout: int = 20, referer: str | None = None) -> HttpResponse:
        self.calls.append(path)
        return self._responses.get(path, HttpResponse(200, '{"status_code": 0, "data": {}}'))


def _make_settings(tmp_path: Path, *, catalog_dir: Path | None = None) -> Settings:
    return Settings(
        work_dir=tmp_path,
        catalog_dir=catalog_dir or (tmp_path / "catalog"),
        app_support_dir=tmp_path / "app_support",
        keychain_service="test",
        shop_id=None,
        aavid=None,
        keep_days=7,
    )


def test_categorize_matches_expected_domains() -> None:
    assert categorize("/product/tproduct/list") == "商品"
    assert categorize("/api/order/searchlist") == "订单"
    assert categorize("/shopuser/aftersale/counts") == "售后"
    assert categorize("/compass_api/shop/mall/shop_rank/search_v2") == "流量罗盘"
    assert categorize("/governance/shop/penalty/v3/overview_data") == "治理"
    assert categorize("/unknown/foo/bar") == "其他"


def test_slug_preserves_semantic_query_params() -> None:
    s1 = slug("/api/order/searchlist?order=desc&page=0&pageSize=50&tab=all")
    s2 = slug("/api/order/searchlist?order=desc&page=0&pageSize=50&tab=received")
    assert s1 != s2
    assert "taball" in s1
    assert "tabreceived" in s2
    assert len(s1) <= 80


def test_top_keys_handles_dict_list_and_invalid_json() -> None:
    assert top_keys(json.dumps({"code": 0, "data": {"a": 1, "b": 2}})) == ["a", "b"]
    assert top_keys(json.dumps({"code": 0, "data": [{"id": 1, "name": "x"}]})) == ["id", "name"]
    assert top_keys(json.dumps({"code": 0, "data": [1, 2, 3]})) == ["array[3]"]
    assert top_keys("not-json") == []


def test_fxg_build_url_avoids_duplicate_appid() -> None:
    assert FxgClient.build_url("/byteshop/logininfo") == "https://fxg.jinritemai.com/byteshop/logininfo?appid=1"
    assert (
        FxgClient.build_url("/product/tproduct/list?page=0&appid=1")
        == "https://fxg.jinritemai.com/product/tproduct/list?page=0&appid=1"
    )
    assert (
        FxgClient.build_url("/product/tproduct/list?page=0&pageSize=50")
        == "https://fxg.jinritemai.com/product/tproduct/list?page=0&pageSize=50&appid=1"
    )


def test_http_response_ok_fxg() -> None:
    assert HttpResponse(200, '{"code": 0, "data": {}}').ok_fxg is True
    assert HttpResponse(200, '{"st": "0", "data": {}}').ok_fxg is True
    assert HttpResponse(200, '{"code": 10008, "msg": "expired"}').ok_fxg is False
    assert HttpResponse(500, '{"code": 0}').ok_fxg is False


def test_whoami_handles_non_dict_json_safely(tmp_path: Path) -> None:
    cfg = _make_settings(tmp_path)
    fxg = _FakeFxgClient({"/byteshop/logininfo": HttpResponse(200, "[]")}, cfg)
    ok, _ = fxg.whoami()
    assert ok is False

    qc = _FakeQcClient({"/ad/api/v1/account/user/info": HttpResponse(200, "null")}, cfg)
    ok_qc, _ = qc.whoami()
    assert ok_qc is False


def test_maintain_and_crawl_fail_fast_on_expired_session(tmp_path: Path) -> None:
    cat_dir = tmp_path / "catalog"
    cat_dir.mkdir()
    ep_file = cat_dir / "endpoints.json"
    original = {"/byteshop/logininfo": {"http": 200, "code": 0, "size": 100, "ok": True}}
    ep_file.write_text(json.dumps(original), encoding="utf-8")

    cfg = _make_settings(tmp_path, catalog_dir=cat_dir)
    expired = HttpResponse(200, '{"code": 10008, "msg": "not login"}')
    fxg = _FakeFxgClient({"/byteshop/logininfo": expired}, cfg)

    with pytest.raises(AuthError):
        run_maintain(delay=0, archive=False, settings=cfg, client=fxg)
    # Must abort after 1 whoami call and never corrupt endpoints.json
    assert fxg.calls == ["/byteshop/logininfo"]
    assert json.loads(ep_file.read_text(encoding="utf-8")) == original

    with pytest.raises(AuthError):
        run_crawl(core_only=True, delay=0, settings=cfg, client=fxg)


def test_qc_sweep_fails_fast_on_expired_session(tmp_path: Path) -> None:
    cfg = _make_settings(tmp_path, catalog_dir=BUNDLED_CATALOG_DIR)
    qc = _FakeQcClient(
        {"/ad/api/v1/account/user/info": HttpResponse(200, '{"status_code": 40100}')},
        cfg,
    )
    with pytest.raises(AuthError):
        sweep_catalog(qc, cfg.qianchuan_catalog, sleep=0)
    assert qc.calls == ["/ad/api/v1/account/user/info"]


def test_list_doudian_products_paginates_until_short_page(tmp_path: Path) -> None:
    cfg = _make_settings(tmp_path)
    p0 = [{"product_id": "1", "name": "A"}, {"product_id": "2", "name": "B"}]
    p1 = [{"product_id": "3", "name": "C"}]
    fxg = _FakeFxgClient(
        {
            "/product/tproduct/list?page=0&pageSize=2&draft_status=0": HttpResponse(
                200, json.dumps({"code": 0, "data": p0})
            ),
            "/product/tproduct/list?page=1&pageSize=2&draft_status=0": HttpResponse(
                200, json.dumps({"code": 0, "data": p1})
            ),
        },
        cfg,
    )
    items = list_doudian_products(fxg, page_size=2, fetch_all=True, delay=0)
    assert [it["product_id"] for it in items] == ["1", "2", "3"]


def test_writable_catalog_avoids_mutating_site_packages(tmp_path: Path) -> None:
    fake_site_pkg = Path("/opt/venv/lib/python3.12/site-packages/doudian_agent/catalog")
    cfg = _make_settings(tmp_path, catalog_dir=fake_site_pkg)
    assert cfg.writable_endpoints_catalog == tmp_path / "catalog" / "endpoints.json"


def test_parse_probe_verdict() -> None:
    assert parse_probe_verdict('{"status_code":40002,"message":"路径权限校验失败"}') == "not_found"
    assert (
        parse_probe_verdict('{"rpcMessage":"Field \\"AdFilter\\" is required"}')
        == "exists_missing_param:AdFilter"
    )
    assert parse_probe_verdict('{"status_code":0,"data":{}}') == "ok"
    assert parse_probe_verdict("unexpected") == "unknown"


def test_product_detail_body_strips_empty_ids() -> None:
    body = product_detail_body([" 123 ", "", "456"])
    assert body["productIds"] == ["123", "456"]
    assert body["bizScene"] == "create_update"


def test_render_api_markdown_outputs_sections_and_notes() -> None:
    endpoints: dict[str, Any] = {
        "/product/tproduct/aggsProductCount": {
            "http": 200,
            "code": 0,
            "size": 161,
            "ok": True,
            "keys": ["onsale", "draft"],
        },
        "/api/bad/endpoint": {
            "http": 400,
            "code": None,
            "size": 0,
            "ok": False,
            "err": "HTTP Error 400",
        },
    }
    qianchuan = {
        "unique_count": 1,
        "verified": [
            {
                "path": "/ad/api/creation/v1/audit/async-check-product",
                "method": "GET",
                "size": 0,
                "note": "商品机审预审",
            }
        ],
    }
    md = render_api_markdown(endpoints, qianchuan)
    assert "收录 **2** 个，已验证可用 **1** 个" in md
    assert "### 商品（1 个）" in md
    assert "onsale、draft" in md
    assert "商品机审预审" in md
    assert "/api/bad/endpoint" in md


def test_bundled_catalogs_are_valid_and_clean() -> None:
    ep = json.loads((BUNDLED_CATALOG_DIR / "endpoints.json").read_text(encoding="utf-8"))
    qc = json.loads((BUNDLED_CATALOG_DIR / "qianchuan.json").read_text(encoding="utf-8"))
    assert len(ep) > 100
    assert all("keys" not in v for v in ep.values() if isinstance(v, dict) and not v.get("ok"))
    assert qc["unique_count"] == len(qc["verified"]) > 100
    assert not any(str(x.get("path", "")).endswith("vmok-manifest.json") for x in qc["verified"])
