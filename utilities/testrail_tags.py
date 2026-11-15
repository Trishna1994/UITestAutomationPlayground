"""pytest plugin: maps TestRail tags in .feature files to JUnit properties.

  @P1 on the Feature line  -> TestRail project ID
  @C7 on a Scenario        -> TestRail case ID

These tags are not turned into pytest markers (so they need no registration in pytest.ini).
They are written to test_reports/junit.xml as <property name="testrail_case_id" value="C7"/>
for the reporting step, and shown in the HTML report.
"""

from __future__ import annotations

import re
from collections.abc import Callable

import pytest

TESTRAIL_TAG = re.compile(r"^([CP])(\d+)$")
_ATTR = "_testrail_ids"


def parse_tag(tag: str) -> tuple[str, str] | None:
    """'C7' -> ('case', 'C7'); 'P1' -> ('project', 'P1'); anything else -> None."""
    match = TESTRAIL_TAG.match(tag)
    if not match:
        return None
    return ("case" if match.group(1) == "C" else "project", tag)


@pytest.hookimpl(tryfirst=True)
def pytest_bdd_apply_tag(tag: str, function: Callable[..., object]) -> bool | None:
    parsed = parse_tag(tag)
    if parsed is None:
        return None  # normal tag -> pytest-bdd turns it into a marker
    kind, value = parsed
    ids = getattr(function, _ATTR, {"case": [], "project": []})
    ids[kind].append(value)
    setattr(function, _ATTR, ids)
    return True


def testrail_ids(item: pytest.Item) -> dict[str, list[str]]:
    return getattr(getattr(item, "function", None), _ATTR, {"case": [], "project": []})


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        ids = testrail_ids(item)
        if ids["case"]:
            item.user_properties.append(("testrail_case_id", ",".join(sorted(ids["case"]))))
        if ids["project"]:
            item.user_properties.append(("testrail_project_id", ",".join(sorted(ids["project"]))))
