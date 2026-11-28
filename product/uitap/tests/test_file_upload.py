import pytest
from pytest_bdd import scenario

FEATURE = "../features/file_upload.feature"


@scenario(FEATURE, "User uploads a PDF file using the Browse files button")
def test_file_upload_browse_files():
    pass


@scenario(FEATURE, "User uploads a <file type> file using the Browse files button")
def test_file_upload_other_types():
    pass


# Known site gap: the widget accepts every file type. strict=True turns a pass into a failure,
# so this marker gets removed as soon as the site starts rejecting unsupported files.
@pytest.mark.xfail(reason="Site accepts unsupported file types (no type validation)", strict=True)
@scenario(FEATURE, "Upload of an unsupported <file type> file is rejected")
def test_file_upload_unsupported_types():
    pass
