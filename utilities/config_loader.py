"""Loads config.json (non-secret settings) and .env (secrets), and resolves the current env."""

from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
CONFIG_FILE = ROOT / "config.json"
DEFAULT_ENV = "prod"

load_dotenv(ROOT / ".env", override=False)  # real environment variables win over .env


def get_test_env() -> str:
    """Current environment: $TEST_ENV (from the shell or .env), default 'prod'."""
    return os.getenv("TEST_ENV", DEFAULT_ENV).strip().lower()


@lru_cache
def _load_config() -> dict[str, Any]:
    with CONFIG_FILE.open(encoding="utf-8") as f:
        return json.load(f)


def get_config(product: str) -> dict[str, Any]:
    """The whole config.json block for one product."""
    config = _load_config()
    if product not in config:
        raise KeyError(f"No '{product}' section in config.json. Products: {', '.join(config)}")
    return config[product]


def get_base_url(product: str, env: str | None = None) -> str:
    """The product's base URL for the given (or current) environment."""
    env = env or get_test_env()
    urls = get_config(product)["base_url"]
    if env not in urls:
        raise KeyError(f"'{product}' has no base_url for env '{env}'. Available: {', '.join(urls)}")
    return urls[env]


def get_page_path(product: str, page_name: str) -> str:
    """Path of a named page (as written in .feature files), e.g. 'Home' -> '/'."""
    pages = get_config(product)["pages"]
    key = page_name.strip().lower()
    if key not in pages:
        raise KeyError(f"Unknown page '{page_name}' for '{product}'. Known pages: {', '.join(pages)}")
    return pages[key]
