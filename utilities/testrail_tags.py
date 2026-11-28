"""pytest plugin: maps TestRail tags in .feature files to JUnit properties.

  @P1 on the Feature line              -> TestRail project ID
  @C7 on a Scenario                    -> TestRail case ID
  @C7 on an Examples block (Outline)   -> TestRail case ID for just those example rows

These tags are not real pytest markers, so they need no entry in pytest.ini. They are written to
test_reports/junit.xml as <property name="testrail_case_id" value="C7"/> for
utilities/testrail_reporter.py, and shown in the HTML report.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path

import pytest

TESTRAIL_TAG = re.compile(r"^([CP])(\d+)$")
#: Finds @C<id>/@P<id> anywhere in a .feature file (tag lines hold several tags).
_FEATURE_TAG = re.compile(r"(?<!\S)@([CP]\d+)(?!\S)")
_ATTR = "_testrail_ids"


def parse_tag(tag: str) -> tuple[str, str] | None:
    """'C7' -> ('case', 'C7'); 'P1' -> ('project', 'P1'); anything else -> None."""
    match = TESTRAIL_TAG.match(tag)
    if not match:
        return None
    return ("case" if match.group(1) == "C" else "project", tag)


def feature_testrail_tags(root: Path) -> set[str]:
    """Every @C/@P tag used in the .feature files under root (without the @)."""
    tags: set[str] = set()
    for feature in root.rglob("*.feature"):
        if ".venv" in feature.parts:
            continue
        tags.update(_FEATURE_TAG.findall(feature.read_text(encoding="utf-8")))
    return tags


def pytest_configure(config: pytest.Config) -> None:
    """pytest-bdd turns tags on an Examples block into pytest markers (not via the hook below).
    Register those TestRail tags so --strict-markers accepts them."""
    for tag in sorted(feature_testrail_tags(Path(config.rootpath))):
        config.addinivalue_line("markers", f"{tag}: TestRail ID (from a .feature tag)")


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
    """Scenario/Feature tags plus any @C/@P tags on this item's own Examples block."""
    base = getattr(getattr(item, "function", None), _ATTR, {"case": [], "project": []})
    ids = {"case": list(base["case"]), "project": list(base["project"])}
    for marker in item.iter_markers():
        parsed = parse_tag(marker.name)
        if parsed and parsed[1] not in ids[parsed[0]]:
            ids[parsed[0]].append(parsed[1])
    return ids


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        ids = testrail_ids(item)
        if ids["case"]:
            item.user_properties.append(("testrail_case_id", ",".join(sorted(ids["case"]))))
        if ids["project"]:
            item.user_properties.append(("testrail_project_id", ",".join(sorted(ids["project"]))))


# --- Optional push to TestRail at the end of the run (pytest --testrail) ---------------------------


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("testrail")
    group.addoption(
        "--testrail",
        action="store_true",
        help="After the run, post results for @C-tagged tests to TestRail (settings in .env)",
    )
    group.addoption("--testrail-run-name", default=None, help="Name for the new TestRail run")
    group.addoption("--testrail-run-id", type=int, default=None, help="Add results to this existing run")


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session: pytest.Session) -> None:
    """Runs after the JUnit plugin has written junit.xml (trylast); only on the main process."""
    config = session.config
    if not config.getoption("--testrail") or hasattr(config, "workerinput"):
        return
    xmlpath = getattr(config.option, "xmlpath", None)
    if not xmlpath:
        print("\nTestRail: --testrail needs the JUnit report (--junitxml); nothing sent.")
        return
    from utilities.testrail_reporter import report  # imported late: only needed with --testrail

    print()
    try:
        report(
            Path(xmlpath),
            run_name=config.getoption("--testrail-run-name"),
            run_id=config.getoption("--testrail-run-id"),
        )
    except (RuntimeError, SystemExit, OSError) as exc:
        # A TestRail problem must not change the test run's own result.
        print(f"TestRail: results NOT sent: {exc}")
