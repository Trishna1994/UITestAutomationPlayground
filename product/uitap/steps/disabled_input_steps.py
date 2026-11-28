"""Steps for the UITAP Disabled Input challenge."""

from __future__ import annotations

import random

import pytest
from playwright.sync_api import expect
from pytest_bdd import parsers, then, when

from product.uitap.pages.disabled_input_page import ENABLE_TIMEOUT_MS, DisabledInputPage
from utilities.test_utils import log_step_result


@then("the Disabled Input page should show the expected texts")
def disabled_input_texts(
    request: pytest.FixtureRequest, disabled_input_page: DisabledInputPage, uitap_config: dict
) -> None:
    """Checks every text in config.json -> uitap.disabled_input.texts; one report row each."""
    disabled_input_page.heading.wait_for()
    missing = []
    for text in uitap_config["disabled_input"]["texts"]:
        visible = disabled_input_page.text(text).first.is_visible()
        log_step_result(request, f'"{text}"', visible, "" if visible else "not visible on the page")
        if not visible:
            missing.append(text)
    assert not missing, "Texts not visible on the Disabled Input page:\n  " + "\n  ".join(missing)


@then("the edit field should be enabled")
def edit_field_enabled(disabled_input_page: DisabledInputPage) -> None:
    expect(disabled_input_page.edit_field).to_be_enabled()


@then("the edit field should be disabled")
def edit_field_disabled(disabled_input_page: DisabledInputPage) -> None:
    expect(disabled_input_page.edit_field).to_be_disabled()


@when("I click the enable edit field button")
def click_enable_button(disabled_input_page: DisabledInputPage) -> None:
    disabled_input_page.enable_button.click()


@when("I wait for the edit field to become enabled")
def wait_until_enabled(request: pytest.FixtureRequest, disabled_input_page: DisabledInputPage) -> None:
    expect(disabled_input_page.edit_field).to_be_enabled(timeout=ENABLE_TIMEOUT_MS)
    log_step_result(request, "Edit field became enabled", True)


@when("I enter a random place name into the edit field", target_fixture="entered_text")
def enter_random_place_name(
    request: pytest.FixtureRequest, disabled_input_page: DisabledInputPage, uitap_config: dict
) -> str:
    """Types a place picked at random from config.json -> uitap.disabled_input.place_names."""
    name = random.choice(uitap_config["disabled_input"]["place_names"])
    disabled_input_page.enter_text(name)
    log_step_result(request, f'Entered "{name}"', True)
    return name


@then(parsers.parse('the status should be "{status}"'))
def status_is(disabled_input_page: DisabledInputPage, status: str) -> None:
    expect(disabled_input_page.status).to_have_text(status)


@then("the edit field and status should show the entered text")
def entered_text_shown(disabled_input_page: DisabledInputPage, entered_text: str) -> None:
    expect(disabled_input_page.edit_field).to_have_value(entered_text)
    expect(disabled_input_page.status).to_have_text(f"Value changed to: {entered_text}")
