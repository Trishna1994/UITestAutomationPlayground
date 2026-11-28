from pytest_bdd import scenario


@scenario("../features/disabled_input.feature", "User enters text as soon as the edit field becomes enabled")
def test_disabled_input_enter_text_when_enabled():
    pass
