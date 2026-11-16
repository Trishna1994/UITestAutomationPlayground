"""Page Object for the UITAP "Sample App" challenge (/sampleapp).

The challenge: the user name and password inputs get new random IDs on every page load,
so they are found by placeholder text instead. The login button is found by position in
the form because its name toggles between "Log In" and "Log Out".
"""

from __future__ import annotations

from playwright.sync_api import Locator, Page

from common.pages.base_page import BasePage


class SampleAppPage(BasePage):
    path = "/sampleapp"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        form = page.locator("section")
        self.heading: Locator = page.get_by_role("heading", level=3, name="Sample App", exact=True)
        self.username_input: Locator = page.get_by_placeholder("User Name", exact=True)
        self.password_input: Locator = page.get_by_placeholder("********", exact=True)
        #: The only label on the page; its text shows the login state.
        self.login_status: Locator = form.locator("label")
        self.login_button: Locator = form.get_by_role("button")

    def text(self, value: str) -> Locator:
        return self.page.get_by_text(value, exact=True)

    def log_in(self, username: str, password: str) -> None:
        self.username_input.fill(username)
        self.password_input.fill(password)
        self.login_button.click()
