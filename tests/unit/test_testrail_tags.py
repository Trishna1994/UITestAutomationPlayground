import pytest

from utilities.testrail_tags import parse_tag

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("tag", "expected"),
    [("C7", ("case", "C7")), ("P1", ("project", "P1")), ("C22221", ("case", "C22221"))],
)
def test_testrail_tags_are_recognised(tag, expected):
    assert parse_tag(tag) == expected


@pytest.mark.parametrize("tag", ["uitap", "uitap_smoke", "C", "c7", "CX7", "Case7"])
def test_other_tags_are_left_as_markers(tag):
    assert parse_tag(tag) is None
