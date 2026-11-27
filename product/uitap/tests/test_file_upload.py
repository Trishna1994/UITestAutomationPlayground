from pytest_bdd import scenario


@scenario("../features/file_upload.feature", "User uploads a PDF file using the Browse files button")
def test_file_upload_browse_files():
    pass
