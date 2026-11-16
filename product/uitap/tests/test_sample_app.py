from pytest_bdd import scenario

FEATURE = "../features/sample_app.feature"


@scenario(FEATURE, "Sample App page shows the login form with the user logged out")
def test_sample_app_logged_out_form():
    pass


@scenario(FEATURE, 'User logs in with a non-empty user name and the password "pwd"')
def test_sample_app_login():
    pass


@scenario(FEATURE, "User logs out after logging in")
def test_sample_app_logout():
    pass


@scenario(FEATURE, "Login is rejected with invalid credentials")
def test_sample_app_invalid_login():
    pass
