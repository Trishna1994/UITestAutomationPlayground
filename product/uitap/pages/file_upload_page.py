"""Page Object for the UITAP "File Upload" challenge (/upload).

The challenge: the upload widget lives inside an iframe, and its file input is hidden.
Only the "Browse files" button inside the dashed upload box opens the file chooser;
clicking elsewhere in the box does nothing. Playwright answers the chooser itself, so no
OS file dialog appears.
"""

from __future__ import annotations

from pathlib import Path

from playwright.sync_api import FrameLocator, Locator, Page

from common.pages.base_page import BasePage


class FileUploadPage(BasePage):
    path = "/upload"

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.heading: Locator = page.get_by_role("heading", level=3, name="File Upload", exact=True)
        #: The Playground iframe holding the upload widget.
        self.playground: FrameLocator = page.frame_locator("iframe[src*='upload']")
        #: The dashed upload box, found by its instruction text.
        self.upload_box: Locator = self.playground.locator("section").filter(
            has_text="Drag and drop your files here"
        )
        self.browse_button: Locator = self.upload_box.get_by_text("Browse files", exact=True)

    def text(self, value: str) -> Locator:
        return self.page.get_by_text(value, exact=True)

    def uploaded_file(self, file_name: str) -> Locator:
        return self.upload_box.get_by_text(file_name, exact=True)

    def files_selected_message(self, count: int) -> Locator:
        return self.upload_box.get_by_text(f"{count} file(s) selected", exact=True)

    def browse_and_select(self, file_path: Path) -> None:
        """Click "Browse files" in the upload box and select the file in the chooser."""
        with self.page.expect_file_chooser() as chooser:
            self.browse_button.click()
        chooser.value.set_files(file_path)
