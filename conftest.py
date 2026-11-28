"""Root pytest hooks: CLI options, browser/page fixtures, screenshots on failure, report setup."""

from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

import pytest
from playwright.sync_api import Browser, Page, sync_playwright
from pytest_metadata.plugin import metadata_key

from utilities.config_loader import get_test_env

ROOT = Path(__file__).parent
SCREENSHOTS_DIR = ROOT / "screenshots"
PAGE_KEY = pytest.StashKey[Page]()


def _step_modules() -> list[str]:
    """Every common/steps/*_steps.py and product/<name>/steps/*_steps.py, loaded as plugins."""
    common = [f"common.steps.{f.stem}" for f in sorted((ROOT / "common" / "steps").glob("*_steps.py"))]
    products = [
        f"product.{f.parent.parent.name}.steps.{f.stem}"
        for f in sorted((ROOT / "product").glob("*/steps/*_steps.py"))
    ]
    return common + products


pytest_plugins = [
    "utilities.testrail_tags",
    "utilities.html_report_utils",
    *_step_modules(),
]


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("browser")
    group.addoption("--headed", action="store_true", help="Show the browser window")
    group.addoption(
        "--browser-name",
        default=os.getenv("BROWSER", "chromium"),
        choices=["chromium", "firefox", "webkit"],
        help="Browser engine (default: chromium, or $BROWSER)",
    )
    group.addoption("--slowmo", type=int, default=0, help="Slow each browser action down by N ms")


#: Scenarios tagged @pause_after keep the browser open this long when run with --headed.
PAUSE_AFTER_SECONDS = 5


def pytest_configure(config: pytest.Config) -> None:
    config.stash[metadata_key]["Environment"] = get_test_env()
    config.stash[metadata_key]["Browser"] = config.getoption("--browser-name")


# --- Browser fixtures ------------------------------------------------------------------------


@pytest.fixture(scope="session")
def browser(pytestconfig: pytest.Config) -> Browser:
    with sync_playwright() as playwright:
        engine = getattr(playwright, pytestconfig.getoption("--browser-name"))
        browser = engine.launch(
            headless=not pytestconfig.getoption("--headed"),
            slow_mo=pytestconfig.getoption("--slowmo"),
        )
        yield browser
        browser.close()


@pytest.fixture(scope="session")
def base_url() -> str | None:
    """Overridden in each product's conftest.py with that product's URL for the current env."""
    return None


def _new_page(browser: Browser, base_url: str | None) -> Page:
    context = browser.new_context(base_url=base_url, viewport={"width": 1440, "height": 900})
    page = context.new_page()
    page.set_default_timeout(10_000)
    return page


@pytest.fixture(scope="module")
def module_page(browser: Browser, base_url: str | None) -> Page:
    """One page kept open for every test in a module; used by scenarios tagged @shared_page."""
    page = _new_page(browser, base_url)
    yield page
    page.context.close()


@pytest.fixture
def page(browser: Browser, base_url: str | None, request: pytest.FixtureRequest) -> Page:
    if request.node.get_closest_marker("shared_page"):
        # Reuse the module's page: no new browser tab and no reload between scenarios.
        page = request.getfixturevalue("module_page")
        request.node.stash[PAGE_KEY] = page
        yield page
        return
    page = _new_page(browser, base_url)
    context = page.context
    request.node.stash[PAGE_KEY] = page
    yield page
    wants_pause = request.node.get_closest_marker("pause_after") and request.config.getoption("--headed")
    if wants_pause and not page.is_closed():
        page.wait_for_timeout(PAUSE_AFTER_SECONDS * 1000)  # time to look at the result before it closes
    context.close()


# --- Screenshot on failure ------------------------------------------------------------------


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    """Screenshot failed and xfailed (known issue) tests; with TESTRAIL_SCREENSHOTS=all, passed tests
    too. The path goes into junit.xml as the testrail_screenshot property, so the TestRail reporter
    can attach it to the result."""
    outcome = yield
    report = outcome.get_result()
    every_test = os.getenv("TESTRAIL_SCREENSHOTS", "").strip().lower() == "all"
    if report.when != "call" or not (report.failed or hasattr(report, "wasxfail") or every_test):
        return
    page = item.stash.get(PAGE_KEY, None)
    if page is None or page.is_closed():
        return
    SCREENSHOTS_DIR.mkdir(exist_ok=True)
    path = SCREENSHOTS_DIR / f"{item.name}_{datetime.now():%Y%m%d_%H%M%S}.png"
    png = page.screenshot(path=str(path), full_page=True)
    item.user_properties.append(("testrail_screenshot", path.relative_to(ROOT).as_posix()))

    from utilities.html_report_utils import add_screenshot  # imported late: it's a plugin module

    add_screenshot(report, png)
