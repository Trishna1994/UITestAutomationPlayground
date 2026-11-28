"""Page Object for the UITAP "Disabled Input" challenge (/disabledinput).

The challenge: clicking the button disables the edit field and enables it again after
5 seconds. A test must wait for the field to become enabled before typing into it.
The status line under the button reports each change.
"""

from __future__ import annotations

from playwright.sync_api import Locator, Page

from common.pages.base_page import BasePage

#: The field is re-enabled after 5 s by design; allow extra time on a slow day.
ENABLE_TIMEOUT_MS = 10_000


class DisabledInputPage(BasePage):
    path = "/disabledinput"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        playground = page.locator(".form-group")
        self.heading: Locator = page.get_by_role("heading", level=3, name="Disabled Input", exact=True)
        self.edit_field: Locator = page.get_by_placeholder("Change me...", exact=True)
        self.enable_button: Locator = page.get_by_role(
            "button", name="Enable Edit Field with 5 seconds delay", exact=True
        )
        #: The only div in the Playground; its text is the status message.
        self.status: Locator = playground.locator("div")

    def text(self, value: str) -> Locator:
        return self.page.get_by_text(value, exact=True)

    def enter_text(self, value: str) -> None:
        """Type with real key presses, then Tab out so the field's change event fires."""
        self.edit_field.press_sequentially(value)
        self.edit_field.press("Tab")
