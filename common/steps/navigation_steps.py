"""Generic steps any product can use."""

from __future__ import annotations

from urllib.parse import urlparse

from playwright.sync_api import Page, expect
from pytest_bdd import given, parsers, then, when

from utilities.config_loader import get_page_path


@given("the application is available")
def application_is_available(page: Page, base_url: str) -> None:
    response = page.request.get(base_url)
    assert response.ok, f"{base_url} responded with HTTP {response.status}"


@when(parsers.parse('I open the "{page_name}" page'))
def open_named_page(page: Page, product_name: str, page_name: str) -> None:
    page.goto(get_page_path(product_name, page_name))


@then(parsers.parse('I should be on the "{page_name}" page'))
def on_named_page(page: Page, product_name: str, page_name: str) -> None:
    expected = get_page_path(product_name, page_name)
    actual = urlparse(page.url).path
    assert actual == expected, f"Expected path {expected}, got {actual} ({page.url})"


@then(parsers.parse('the browser tab title should be "{title}"'))
def tab_title(page: Page, title: str) -> None:
    expect(page).to_have_title(title)
