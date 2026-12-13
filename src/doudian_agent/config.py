"""Configuration management for doudian-agent."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
)
FXG_BASE_URL = "https://fxg.jinritemai.com"
QIANCHUAN_BASE_URL = "https://qianchuan.jinritemai.com"

BUNDLED_CATALOG_DIR = Path(__file__).resolve().parent / "catalog"


def load_dotenv(path: Path | None = None) -> None:
    """Lightweight .env loader (no external dependency, never overwrites existing env vars)."""
    env_file = path or (Path.cwd() / ".env")
    if not env_file.is_file():
        return
    for raw_line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = os.path.expandvars(value)


def _is_installed_package_dir(path: Path) -> bool:
    """Detect whether a path resides under site-packages / dist-packages."""
    parts = set(path.parts)
    return "site-packages" in parts or "dist-packages" in parts


@dataclass(frozen=True)
class Settings:
    """Runtime settings resolved from environment variables and defaults."""

    work_dir: Path
    catalog_dir: Path
    app_support_dir: Path
    keychain_service: str
    shop_id: str | None
    aavid: str | None
    keep_days: int
    user_agent: str = DEFAULT_UA

    @property
    def data_dir(self) -> Path:
        return self.work_dir / "data"

    @property
    def archive_dir(self) -> Path:
        return self.work_dir / "archive"

    @property
    def logs_dir(self) -> Path:
        return self.work_dir / "logs"

    @property
    def cookies_db(self) -> Path:
        return self.app_support_dir / "Cookies"

    @property
    def endpoints_catalog(self) -> Path:
        return self.catalog_dir / "endpoints.json"

    @property
    def qianchuan_catalog(self) -> Path:
        return self.catalog_dir / "qianchuan.json"

    @property
    def writable_endpoints_catalog(self) -> Path:
        """Return a writable target for catalog updates.

        If reading from a bundled catalog inside `site-packages`, write updates
        into `<work_dir>/catalog/endpoints.json` instead of mutating installed
        package files.
        """
        if _is_installed_package_dir(self.catalog_dir):
            return self.work_dir / "catalog" / "endpoints.json"
        return self.endpoints_catalog

    @property
    def health_history(self) -> Path:
        return self.logs_dir / "health_history.jsonl"


def get_settings(*, load_env: bool = True) -> Settings:
    """Build Settings from current environment.

    Catalog resolution priority:
    1. Explicit `DOUDIAN_CATALOG_DIR` environment variable
    2. Local `<work_dir>/catalog` if `endpoints.json` exists there
    3. Bundled package catalog (`doudian_agent/catalog`)
    """
    if load_env:
        load_dotenv()

    work_dir = Path(os.environ.get("DOUDIAN_WORK_DIR", str(Path.cwd()))).expanduser().resolve()

    explicit_catalog = os.environ.get("DOUDIAN_CATALOG_DIR")
    if explicit_catalog:
        catalog_dir = Path(explicit_catalog).expanduser().resolve()
    elif (work_dir / "catalog" / "endpoints.json").is_file():
        catalog_dir = (work_dir / "catalog").resolve()
    else:
        catalog_dir = BUNDLED_CATALOG_DIR.resolve()

    default_app_support = Path.home() / "Library" / "Application Support" / "抖店工作台"
    app_support_dir = Path(
        os.environ.get("DOUDIAN_APP_SUPPORT", str(default_app_support))
    ).expanduser()

    keychain_service = os.environ.get("DOUDIAN_KEYCHAIN_SERVICE", "抖店工作台 Safe Storage")
    shop_id = os.environ.get("DOUDIAN_SHOP_ID") or None
    aavid = os.environ.get("QIANCHUAN_AAVID") or None

    try:
        keep_days = int(os.environ.get("DOUDIAN_KEEP_DAYS", "7"))
    except ValueError:
        keep_days = 7

    return Settings(
        work_dir=work_dir,
        catalog_dir=catalog_dir,
        app_support_dir=app_support_dir,
        keychain_service=keychain_service,
        shop_id=shop_id,
        aavid=aavid,
        keep_days=keep_days,
    )
