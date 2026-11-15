"""Page Object for the UITAP home page.

Locators use roles, tags and visible text only — never element IDs, which the
playground deliberately generates dynamically on some pages.
"""

from __future__ import annotations

from playwright.sync_api import Locator, Page

from common.pages.base_page import BasePage
from utilities.test_utils import clean_text

#: Load Delay takes ~5-10 s by design, beyond the default 10 s timeout on a slow day.
CHALLENGE_LOAD_TIMEOUT_MS = 30_000


class HomePage(BasePage):
    path = "/"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        #: Rendered as "UI Test Automation<br>Playground" — compare with use_inner_text.
        self.heading: Locator = page.get_by_role("heading", level=1)
        self.quote: Locator = page.get_by_role("blockquote").locator("p")
        self.quote_author: Locator = page.get_by_role("blockquote").locator("footer")
        self.purpose_text: Locator = page.get_by_role("alert")
        self.challenge_headings: Locator = page.get_by_role("heading", level=3)

    def challenge_heading(self, title: str) -> Locator:
        return self.page.get_by_role("heading", level=3, name=title, exact=True)

    def challenge_link(self, title: str) -> Locator:
        return self.challenge_heading(title).get_by_role("link", name=title, exact=True)

    def open_challenge(self, title: str) -> None:
        """Click the challenge's link on the home page and wait for its page to load.

        Uses a longer timeout: some challenge pages (e.g. Load Delay) are slow on purpose.
        """
        self.challenge_link(title).click(timeout=CHALLENGE_LOAD_TIMEOUT_MS)
        self.page.wait_for_load_state("domcontentloaded", timeout=CHALLENGE_LOAD_TIMEOUT_MS)

    def get_challenges(self) -> list[dict[str, str]]:
        """Every challenge card in page order: {'title': link text, 'description': text below it}."""
        self.challenge_headings.first.wait_for()
        challenges = []
        for heading in self.challenge_headings.all():
            link = heading.get_by_role("link")
            description = heading.locator("xpath=following-sibling::p[1]")
            challenges.append(
                {
                    "title": clean_text(link.inner_text()) if link.count() else "",
                    "description": clean_text(description.inner_text()) if description.count() else "",
                }
            )
        return challenges
