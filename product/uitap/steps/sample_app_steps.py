"""Steps for the UITAP Sample App challenge."""

from __future__ import annotations

from urllib.parse import urlparse

import pytest
from playwright.sync_api import Page, expect
from pytest_bdd import given, parsers, then, when

from product.uitap.pages.home_page import HomePage
from product.uitap.pages.sample_app_page import SampleAppPage
from utilities.test_utils import log_step_result


@given("the Sample App page is open with the user logged out")
def sample_app_open_logged_out(
    request: pytest.FixtureRequest, page: Page, home_page: HomePage, sample_app_page: SampleAppPage
) -> None:
    """Opens Sample App from Home only if it isn't already open, so a shared page is never reloaded."""
    if urlparse(page.url).path != sample_app_page.path:
        home_page.open()
        home_page.open_challenge("Sample App")
        log_step_result(request, 'Opened "Sample App" from the Home page', True)
    else:
        log_step_result(request, "Reused the open Sample App page (no reload)", True)
    if sample_app_page.login_button.inner_text() == "Log Out":
        sample_app_page.login_button.click()
        log_step_result(request, "Logged out the user left from the previous scenario", True)


@then("the Sample App page should show the expected texts")
def sample_app_texts(
    request: pytest.FixtureRequest, sample_app_page: SampleAppPage, uitap_config: dict
) -> None:
    """Checks every text in config.json -> uitap.sample_app.texts; one report row each."""
    sample_app_page.heading.wait_for()
    missing = []
    for text in uitap_config["sample_app"]["texts"]:
        visible = sample_app_page.text(text).first.is_visible()
        log_step_result(request, f'"{text}"', visible, "" if visible else "not visible on the page")
        if not visible:
            missing.append(text)
    assert not missing, "Texts not visible on the Sample App page:\n  " + "\n  ".join(missing)


# parsers.re (not parse) so an empty value "" from the Examples table still matches.
@when(parsers.re(r'I log in with user name "(?P<username>[^"]*)" and password "(?P<password>[^"]*)"'))
def log_in(
    request: pytest.FixtureRequest, sample_app_page: SampleAppPage, username: str, password: str
) -> None:
    sample_app_page.log_in(username, password)
    log_step_result(request, f'Logged in with user name "{username}" and password "{password}"', True)


@when("I click the login button")
def click_login_button(sample_app_page: SampleAppPage) -> None:
    sample_app_page.login_button.click()


@then(parsers.parse('the login status should be "{status}"'))
def login_status(sample_app_page: SampleAppPage, status: str) -> None:
    expect(sample_app_page.login_status).to_have_text(status)


@then(parsers.parse('the login button should be "{name}"'))
def login_button_name(sample_app_page: SampleAppPage, name: str) -> None:
    expect(sample_app_page.login_button).to_have_text(name)


@then("the user name and password fields should be empty")
def fields_empty(sample_app_page: SampleAppPage) -> None:
    expect(sample_app_page.username_input).to_have_value("")
    expect(sample_app_page.password_input).to_have_value("")
