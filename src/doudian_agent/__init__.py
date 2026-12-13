"""doudian-agent (抖店 Agent 助理): macOS Doudian Workbench & Qianchuan local-session HTTP toolkit."""

from __future__ import annotations

__version__ = "0.1.0"

from .auth import AuthError, decrypt_workbench_cookies
from .client import FxgClient, QianchuanClient
from .config import Settings, get_settings

__all__ = [
    "__version__",
    "AuthError",
    "FxgClient",
    "QianchuanClient",
    "Settings",
    "decrypt_workbench_cookies",
    "get_settings",
]
