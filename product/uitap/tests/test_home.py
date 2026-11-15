from pytest_bdd import scenario


@scenario("../features/home.feature", "Home page displays title, Aristotle quote and site purpose text")
def test_home_page_content():
    pass


@scenario("../features/home.feature", "Home page lists the expected challenges with their descriptions")
def test_challenge_list():
    pass


@scenario("../features/home.feature", "Each challenge link opens the page that matches its title")
def test_challenge_links():
    pass
