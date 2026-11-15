import pytest

from utilities import config_loader

pytestmark = pytest.mark.unit


def test_default_env_is_prod(monkeypatch):
    monkeypatch.delenv("TEST_ENV", raising=False)
    assert config_loader.get_test_env() == "prod"


def test_env_from_variable_is_normalised(monkeypatch):
    monkeypatch.setenv("TEST_ENV", " PROD ")
    assert config_loader.get_test_env() == "prod"


def test_base_url_for_env():
    assert config_loader.get_base_url("uitap", "prod") == "http://www.uitestingplayground.com"


def test_unknown_env_lists_available_envs():
    with pytest.raises(KeyError, match="Available: prod"):
        config_loader.get_base_url("uitap", "nope")


def test_unknown_product():
    with pytest.raises(KeyError, match="No 'nope' section"):
        config_loader.get_config("nope")


def test_page_path_is_case_insensitive():
    assert config_loader.get_page_path("uitap", "Home") == "/"


def test_every_challenge_has_title_and_description():
    challenges = config_loader.get_config("uitap")["home"]["challenges"]
    assert challenges
    assert all(c["title"].strip() and c["description"].strip() for c in challenges)
    titles = [c["title"] for c in challenges]
    assert len(titles) == len(set(titles)), "duplicate challenge titles in config.json"
