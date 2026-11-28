"""Steps for the UITAP File Upload challenge."""

from __future__ import annotations

from pathlib import Path

import pytest
from playwright.sync_api import expect
from pytest_bdd import parsers, then, when

from product.uitap.pages.file_upload_page import FileUploadPage
from utilities.test_utils import log_step_result

REPO_ROOT = Path(__file__).resolve().parents[3]
#: How long to let the widget react before checking that a rejected file is not listed.
REJECT_SETTLE_MS = 1_000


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


@when(
    parsers.parse("I click the upload box and select the sample {file_type} file"),
    target_fixture="uploaded_file_name",
)
def browse_and_select_sample_file(
    request: pytest.FixtureRequest, file_upload_page: FileUploadPage, uitap_config: dict, file_type: str
) -> str:
    """Selects config.json -> uitap.file_upload.sample_files[file_type] via the "Browse files" chooser.

    The test picks the file from the repo, not the Desktop, so it runs on any machine.
    """
    return _select_file(request, file_upload_page, uitap_config["file_upload"]["sample_files"], file_type)


@when(
    parsers.parse("I click the upload box and select the unsupported {file_type} file"),
    target_fixture="uploaded_file_name",
)
def browse_and_select_unsupported_file(
    request: pytest.FixtureRequest, file_upload_page: FileUploadPage, uitap_config: dict, file_type: str
) -> str:
    """Selects config.json -> uitap.file_upload.unsupported_files[file_type] via the chooser."""
    unsupported_files = uitap_config["file_upload"]["unsupported_files"]
    return _select_file(request, file_upload_page, unsupported_files, file_type)


@then(parsers.parse("the {file_type} file should be rejected"))
def file_rejected(file_upload_page: FileUploadPage, uploaded_file_name: str, file_type: str) -> None:
    """The file must not be listed and no "file(s) selected" message may appear.

    Checking for absence passes at once, so first give the widget time to render the file list.
    """
    file_upload_page.page.wait_for_timeout(REJECT_SETTLE_MS)
    expect(file_upload_page.uploaded_file(uploaded_file_name)).not_to_be_visible()
    expect(file_upload_page.files_selected_message(1)).not_to_be_visible()


def _select_file(
    request: pytest.FixtureRequest, file_upload_page: FileUploadPage, files: dict[str, str], file_type: str
) -> str:
    assert file_type in files, f"No {file_type} file in config; have {list(files)}"
    file_path = REPO_ROOT / files[file_type]
    assert file_path.is_file(), f"Sample file not found: {file_path}"
    file_upload_page.browse_and_select(file_path)
    log_step_result(request, f'Selected "{file_path.name}" in the file chooser', True)
    return file_path.name


@then(parsers.parse("the sample {file_type} file should be uploaded"))
def sample_file_uploaded(file_upload_page: FileUploadPage, uploaded_file_name: str, file_type: str) -> None:
    expect(file_upload_page.uploaded_file(uploaded_file_name)).to_be_visible()
    expect(file_upload_page.files_selected_message(1)).to_be_visible()
