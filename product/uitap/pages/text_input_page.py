"""Page Object for the UITAP "Text Input" challenge (/textinput).

The challenge: setting the value through DOM events may not update the button, so the
text is typed with real key presses (press_sequentially), not fill().
"""

from __future__ import annotations

from playwright.sync_api import Locator, Page

from common.pages.base_page import BasePage


class TextInputPage(BasePage):
    path = "/textinput"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.heading: Locator = page.get_by_role("heading", level=3, name="Text Input", exact=True)
        self.name_input: Locator = page.get_by_role("textbox", name="Set New Button Name")
        #: Found by position in the form, not by name: its name is what the test changes.
        self.updating_button: Locator = page.locator("form").get_by_role("button")

    def text(self, value: str) -> Locator:
        return self.page.get_by_text(value, exact=True)

    def type_button_name(self, name: str) -> None:
        self.name_input.press_sequentially(name)
