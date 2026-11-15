"""Page Object for any single UITAP challenge page (e.g. /dynamicid).

Every challenge page shows its name as the first level-3 heading.
"""

from __future__ import annotations

from playwright.sync_api import Locator, Page

from common.pages.base_page import BasePage
from utilities.test_utils import clean_text


class ChallengePage(BasePage):
    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.heading: Locator = page.get_by_role("heading", level=3).first

    def heading_text(self) -> str:
        self.heading.wait_for()
        return clean_text(self.heading.inner_text())
