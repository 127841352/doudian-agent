"""Unified HTTP clients for Doudian (`fxg.jinritemai.com`) and Qianchuan (`qianchuan.jinritemai.com`)."""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any

from .auth import AuthError, decrypt_workbench_cookies, format_cookie_header
from .config import FXG_BASE_URL, QIANCHUAN_BASE_URL, Settings, get_settings


@dataclass
class HttpResponse:
    """Normalized HTTP response wrapper."""

    status: int
    body: str
    error: str | None = None

    def json(self) -> Any:
        return json.loads(self.body)

    @property
    def ok_fxg(self) -> bool:
        """Whether a Doudian fxg JSON payload indicates success (`code == 0` or `st == 0`)."""
        if self.status != 200:
            return False
        try:
            payload = self.json()
        except Exception:
            return False
        if not isinstance(payload, dict):
            return False
        return payload.get("code") in (0, "0") or payload.get("st") in (0, "0")


class _BaseClient:
    """Shared cookie loading and urllib request execution."""

    base_url: str = ""
    default_referer: str = ""

    def __init__(
        self,
        *,
        cookies: dict[str, str] | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self._cookies: dict[str, str] | None = cookies

    @property
    def cookies(self) -> dict[str, str]:
        if self._cookies is None:
            self._cookies = decrypt_workbench_cookies(self.settings)
        return self._cookies

    def build_headers(
        self,
        *,
        referer: str | None = None,
        content_type: str | None = None,
    ) -> dict[str, str]:
        headers = {
            "User-Agent": self.settings.user_agent,
            "Cookie": format_cookie_header(self.cookies),
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Referer": referer or self.default_referer,
        }
        if content_type:
            headers["Content-Type"] = content_type
        return headers

    def _send(
        self,
        url: str,
        *,
        data: bytes | None = None,
        headers: dict[str, str],
        timeout: int = 20,
    ) -> HttpResponse:
        req = urllib.request.Request(url, data=data, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return HttpResponse(
                    status=resp.status,
                    body=resp.read().decode("utf-8", "replace"),
                )
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")
            return HttpResponse(status=exc.code, body=body, error=str(exc))
        except Exception as exc:
            return HttpResponse(status=0, body="", error=str(exc))


class FxgClient(_BaseClient):
    """Direct HTTP client for Doudian merchant backend (`https://fxg.jinritemai.com`)."""

    base_url = FXG_BASE_URL
    default_referer = f"{FXG_BASE_URL}/ffa/morder/order/list"

    @classmethod
    def build_url(cls, path: str, *, ensure_appid: bool = True) -> str:
        """Build full fxg URL while avoiding duplicate `appid=1` query params."""
        normalized = path if path.startswith("/") else f"/{path}"
        if not ensure_appid:
            return cls.base_url + normalized
        parsed = urllib.parse.urlsplit(normalized)
        query_pairs = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
        if not any(k == "appid" for k, _ in query_pairs):
            query_pairs.append(("appid", "1"))
        rebuilt_query = urllib.parse.urlencode(query_pairs)
        return cls.base_url + urllib.parse.urlunsplit(
            ("", "", parsed.path, rebuilt_query, "")
        )

    def get(
        self,
        path: str,
        *,
        timeout: int = 25,
        referer: str | None = None,
        ensure_appid: bool = True,
    ) -> HttpResponse:
        url = self.build_url(path, ensure_appid=ensure_appid)
        return self._send(url, headers=self.build_headers(referer=referer), timeout=timeout)

    def whoami(self) -> tuple[bool, dict[str, Any]]:
        """Query `/byteshop/logininfo` to check session validity and retrieve shop_id."""
        resp = self.get("/byteshop/logininfo", timeout=15)
        try:
            payload = resp.json()
        except Exception:
            return False, {"status": resp.status, "error": resp.error or resp.body[:200]}
        if not isinstance(payload, dict):
            return False, {"status": resp.status, "raw": resp.body[:200]}
        if payload.get("code") in (0, "0"):
            data = payload.get("data")
            if isinstance(data, dict):
                return True, {
                    "shop_id": str(data.get("shop_id") or ""),
                    "shop_name": data.get("shop_name"),
                    "is_sub_account": data.get("is_sub_account"),
                }
        return False, payload

    def require_login(self) -> dict[str, Any]:
        """Verify active Doudian session up front; raise AuthError on failure."""
        ok, info = self.whoami()
        if not ok:
            code = info.get("code") if isinstance(info, dict) else None
            hint = f"（code={code}）" if code is not None else ""
            raise AuthError(
                f"抖店后台登录态无效或已过期{hint}，请在抖店工作台客户端重新登录后重试。"
            )
        return info

    def resolve_shop_id(self, override: str | None = None) -> str:
        """Resolve shop_id from explicit override -> env settings -> `/byteshop/logininfo`."""
        if override:
            return str(override)
        if self.settings.shop_id:
            return str(self.settings.shop_id)
        info = self.require_login()
        if info.get("shop_id"):
            return str(info["shop_id"])
        raise AuthError(
            "无法自动获取 shop_id，请通过 --shop-id 或环境变量 DOUDIAN_SHOP_ID 指定。"
        )


class QianchuanClient(_BaseClient):
    """Direct HTTP client for Qianchuan (`https://qianchuan.jinritemai.com`)."""

    base_url = QIANCHUAN_BASE_URL
    default_referer = f"{QIANCHUAN_BASE_URL}/"

    def get(self, path: str, *, timeout: int = 20, referer: str | None = None) -> HttpResponse:
        normalized = path if path.startswith("/") else f"/{path}"
        return self._send(
            self.base_url + normalized,
            headers=self.build_headers(referer=referer),
            timeout=timeout,
        )

    def post(
        self,
        path: str,
        body: Any = None,
        *,
        timeout: int = 25,
        referer: str | None = None,
    ) -> HttpResponse:
        """Send JSON POST request (Qianchuan rejects form-encoded bodies with HTTP 403)."""
        normalized = path if path.startswith("/") else f"/{path}"
        payload = {} if body is None else body
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        return self._send(
            self.base_url + normalized,
            data=data,
            headers=self.build_headers(referer=referer, content_type="application/json"),
            timeout=timeout,
        )

    def replay_url(self, full_url: str, *, timeout: int = 20) -> HttpResponse:
        """Replay a full pre-signed URL verbatim (preserving query param order and signature)."""
        return self._send(full_url, headers=self.build_headers(), timeout=timeout)

    def whoami(self) -> tuple[bool, dict[str, Any]]:
        """Verify Qianchuan login state via `/ad/api/v1/account/user/info`."""
        resp = self.get("/ad/api/v1/account/user/info", timeout=15)
        try:
            payload = resp.json()
        except Exception:
            return False, {"status": resp.status, "error": resp.error or resp.body[:200]}
        if not isinstance(payload, dict):
            return False, {"status": resp.status, "raw": resp.body[:200]}
        if payload.get("status_code") == 0:
            data = payload.get("data")
            info = data.get("accountInfo") if isinstance(data, dict) else None
            if isinstance(info, dict):
                return True, {
                    "adv_id": str(info.get("advId") or ""),
                    "name": info.get("advName"),
                }
        return False, payload

    def require_login(self) -> dict[str, Any]:
        """Verify active Qianchuan session up front; raise AuthError on failure."""
        ok, info = self.whoami()
        if not ok:
            code = info.get("status_code") if isinstance(info, dict) else None
            hint = f"（status_code={code}）" if code is not None else ""
            raise AuthError(
                f"千川登录态无效或已过期{hint}，请在抖店工作台客户端重新登录后重试。"
            )
        return info

    def resolve_aavid(self, override: str | None = None) -> str:
        """Resolve advertiser ID (aavid) from override -> env settings -> `whoami()`."""
        if override:
            return str(override)
        if self.settings.aavid:
            return str(self.settings.aavid)
        info = self.require_login()
        if info.get("adv_id"):
            return str(info["adv_id"])
        raise AuthError(
            "无法自动获取千川 aavid，请通过 --aavid 或环境变量 QIANCHUAN_AAVID 指定。"
        )
