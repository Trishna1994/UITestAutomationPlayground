from pytest_bdd import scenario


@scenario("../features/text_input.feature", "Button name changes to the text typed into the input box")
def test_button_name_changes():
    pass
