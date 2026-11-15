"""Steps for the UITAP Text Input challenge."""

from __future__ import annotations

import random

import pytest
from playwright.sync_api import expect
from pytest_bdd import parsers, then, when

from product.uitap.pages.text_input_page import TextInputPage
from utilities.test_utils import log_step_result


@then("the Text Input page should show the expected texts")
def text_input_texts(
    request: pytest.FixtureRequest, text_input_page: TextInputPage, uitap_config: dict
) -> None:
    """Checks every text in config.json -> uitap.text_input.texts; one report row each."""
    text_input_page.heading.wait_for()
    missing = []
    for text in uitap_config["text_input"]["texts"]:
        visible = text_input_page.text(text).first.is_visible()
        log_step_result(request, f'"{text}"', visible, "" if visible else "not visible on the page")
        if not visible:
            missing.append(text)
    assert not missing, "Texts not visible on the Text Input page:\n  " + "\n  ".join(missing)


@when("I click on the button name input box")
def click_name_input(text_input_page: TextInputPage) -> None:
    text_input_page.name_input.click()


@when("I type a random place name", target_fixture="typed_button_name")
def type_random_place_name(
    request: pytest.FixtureRequest, text_input_page: TextInputPage, uitap_config: dict
) -> str:
    """Types a place picked at random from config.json -> uitap.text_input.place_names."""
    name = random.choice(uitap_config["text_input"]["place_names"])  # e.g. "Kathmandu", "Rio de Janeiro"
    text_input_page.type_button_name(name)
    log_step_result(request, f'Typed "{name}"', True)
    return name


@when(parsers.parse('I click the "{name}" button'))
def click_button(text_input_page: TextInputPage, name: str) -> None:
    button = text_input_page.updating_button
    expect(button).to_have_text(name)
    button.click()


@then("the button name should change to the typed name")
def button_renamed(text_input_page: TextInputPage, typed_button_name: str) -> None:
    expect(text_input_page.updating_button).to_have_text(typed_button_name)
