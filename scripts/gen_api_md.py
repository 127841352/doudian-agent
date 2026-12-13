#!/usr/bin/env python3
"""Regenerate `docs/API.md` from bundled catalog JSON files."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ["DOUDIAN_CATALOG_DIR"] = str(ROOT / "src" / "doudian_agent" / "catalog")

from doudian_agent.docs_gen import generate_api_docs  # noqa: E402


def main() -> int:
    dest = generate_api_docs(output_path=ROOT / "docs" / "API.md")
    lines = len(dest.read_text(encoding="utf-8").splitlines())
    print(f"Generated {dest} ({lines} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
