"""Steps for the UITAP File Upload challenge."""

from __future__ import annotations

from pathlib import Path

import pytest
from playwright.sync_api import expect
from pytest_bdd import then, when

from product.uitap.pages.file_upload_page import FileUploadPage
from utilities.test_utils import log_step_result

REPO_ROOT = Path(__file__).resolve().parents[3]


@then("the File Upload page should show the expected texts")
def file_upload_texts(
    request: pytest.FixtureRequest, file_upload_page: FileUploadPage, uitap_config: dict
) -> None:
    """Checks every text in config.json -> uitap.file_upload.texts; one report row each."""
    file_upload_page.heading.wait_for()
    missing = []
    for text in uitap_config["file_upload"]["texts"]:
        visible = file_upload_page.text(text).first.is_visible()
        log_step_result(request, f'"{text}"', visible, "" if visible else "not visible on the page")
        if not visible:
            missing.append(text)
    assert not missing, "Texts not visible on the File Upload page:\n  " + "\n  ".join(missing)


@then("the upload box should be shown in the Playground")
def upload_box_shown(file_upload_page: FileUploadPage) -> None:
    expect(file_upload_page.upload_box).to_be_visible()
    expect(file_upload_page.browse_button).to_be_visible()


@when("I click the upload box and select the sample PDF file", target_fixture="uploaded_file_name")
def browse_and_select_sample_pdf(
    request: pytest.FixtureRequest, file_upload_page: FileUploadPage, uitap_config: dict
) -> str:
    """Selects config.json -> uitap.file_upload.sample_file through the "Browse files" chooser.

    The test picks the file from the repo, not the Desktop, so it runs on any machine.
    """
    file_path = REPO_ROOT / uitap_config["file_upload"]["sample_file"]
    assert file_path.is_file(), f"Sample file not found: {file_path}"
    file_upload_page.browse_and_select(file_path)
    log_step_result(request, f'Selected "{file_path.name}" in the file chooser', True)
    return file_path.name


@then("the sample PDF file should be uploaded")
def sample_pdf_uploaded(file_upload_page: FileUploadPage, uploaded_file_name: str) -> None:
    expect(file_upload_page.uploaded_file(uploaded_file_name)).to_be_visible()
    expect(file_upload_page.files_selected_message(1)).to_be_visible()
