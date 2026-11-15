"""Steps for the UITAP home page."""

from __future__ import annotations

from urllib.parse import urlparse

import pytest
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import Page, expect
from pytest_bdd import parsers, then, when

from product.uitap.pages.challenge_page import ChallengePage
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


@when(parsers.parse('I click on the "{title}" challenge'))
def click_challenge(home_page: HomePage, title: str) -> None:
    home_page.open_challenge(title)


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


@then("each challenge link should open the page for that challenge")
def challenge_links_open_matching_pages(
    request: pytest.FixtureRequest, page: Page, home_page: HomePage, uitap_config: dict
) -> None:
    """Clicks every challenge from the home page and checks where it lands.

    For each challenge: the URL path must be the one in config.json, and the page heading
    must be the challenge title (or its "page_heading" override). One report row each.
    """
    challenge_page = ChallengePage(page)
    failures: list[str] = []

    for position, exp in enumerate(uitap_config["home"]["challenges"], start=1):
        expected_heading = exp.get("page_heading", exp["title"])
        problems = []
        try:
            home_page.open()
            home_page.open_challenge(exp["title"])
            actual_path = urlparse(page.url).path
            actual_heading = challenge_page.heading_text()
        except PlaywrightError as error:
            # Record it and move on, so one broken link doesn't hide the rest.
            problems.append(f"could not open: {str(error).splitlines()[0]}")
        else:
            if actual_path != exp["path"]:
                problems.append(f'URL is "{actual_path}"')
            if actual_heading != expected_heading:
                problems.append(f'page heading is "{actual_heading}"')
        note = "" if expected_heading == exp["title"] else f'page heading "{expected_heading}"'
        name = f"{position}. {exp['title']} opens {exp['path']}"
        log_step_result(request, name, not problems, "; ".join(problems) or note)
        if problems:
            failures.append(f"{exp['title']}: " + "; ".join(problems))

    assert not failures, "Challenge links mismatch:\n  " + "\n  ".join(failures)
