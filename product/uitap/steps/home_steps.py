"""Steps for the UITAP home page."""

from __future__ import annotations

import pytest
from playwright.sync_api import expect
from pytest_bdd import parsers, then

from product.uitap.pages.home_page import HomePage
from utilities.test_utils import log_step_result


@then(parsers.parse('the main heading should be "{text}"'))
def main_heading(home_page: HomePage, text: str) -> None:
    expect(home_page.heading).to_have_text(text, use_inner_text=True)


@then(parsers.parse('the quote should be "{text}"'))
def quote(home_page: HomePage, text: str) -> None:
    expect(home_page.quote).to_have_text(text)


@then(parsers.parse('the quote author should be "{author}"'))
def quote_author(home_page: HomePage, author: str) -> None:
    expect(home_page.quote_author).to_have_text(author)


@then(parsers.parse('the site purpose text should be "{text}"'))
def purpose_text(home_page: HomePage, text: str) -> None:
    expect(home_page.purpose_text).to_have_text(text)


@then(parsers.parse('the "{title}" challenge should be listed'))
def challenge_listed(home_page: HomePage, title: str) -> None:
    expect(home_page.challenge_heading(title)).to_be_visible()


@then("the challenge list should match the expected challenges")
def challenge_list_matches(request: pytest.FixtureRequest, home_page: HomePage, uitap_config: dict) -> None:
    """Compares every title and description, in order, against config.json.

    Each challenge is logged as its own row in the HTML report; all mismatches are
    reported together at the end.
    """
    expected = uitap_config["home"]["challenges"]
    actual = home_page.get_challenges()
    failures: list[str] = []

    for position, exp in enumerate(expected, start=1):
        found = next((c for c in actual if c["title"] == exp["title"]), None)
        page_position = actual.index(found) + 1 if found else None
        if found is None:
            problem = "not on the page"
        elif found["description"] != exp["description"]:
            problem = f'description on page is "{found["description"]}"'
        elif page_position != position:
            problem = f"at position {page_position} on the page"
        else:
            problem = ""
        log_step_result(request, f'{position}. {exp["title"]} — "{exp["description"]}"', not problem, problem)
        if problem:
            failures.append(f"{exp['title']}: {problem}")

    expected_titles = {e["title"] for e in expected}
    extra = [c["title"] for c in actual if c["title"] not in expected_titles]
    log_step_result(request, "Every challenge on the page is in config.json", not extra, ", ".join(extra))
    if extra:
        failures.append(f"On the page but not in config.json: {', '.join(extra)}")

    assert not failures, "Challenge list mismatch:\n  " + "\n  ".join(failures)
