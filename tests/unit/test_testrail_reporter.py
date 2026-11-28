from pathlib import Path

import pytest

from utilities import testrail_reporter as tr

pytestmark = pytest.mark.unit

JUNIT = """<?xml version="1.0" encoding="utf-8"?>
<testsuites><testsuite name="pytest">
  <testcase classname="t" name="test_pass" time="2.4">
    <properties><property name="testrail_case_id" value="C10"/>
    <property name="testrail_project_id" value="P1"/></properties>
  </testcase>
  <testcase classname="t" name="test_fail" time="1.0">
    <properties><property name="testrail_case_id" value="C11"/></properties>
    <failure message="AssertionError: boom">trace line</failure>
  </testcase>
  <testcase classname="t" name="test_xfail" time="0.2">
    <properties><property name="testrail_case_id" value="C12"/></properties>
    <skipped type="pytest.xfail" message="Known site gap"/>
  </testcase>
  <testcase classname="t" name="test_skip" time="0">
    <properties><property name="testrail_case_id" value="C13"/></properties>
    <skipped type="pytest.skip" message="not today"/>
  </testcase>
  <testcase classname="t" name="test_untagged" time="0.1"/>
  <testcase classname="t" name="test_shared_a" time="1"><properties>
    <property name="testrail_case_id" value="C14"/></properties></testcase>
  <testcase classname="t" name="test_shared_b" time="1"><properties>
    <property name="testrail_case_id" value="C14"/></properties><error message="setup broke"/></testcase>
</testsuite></testsuites>
"""


@pytest.fixture
def junit(tmp_path: Path) -> Path:
    path = tmp_path / "junit.xml"
    path.write_text(JUNIT)
    return path


def results_by_case(junit: Path, xfail_status: str = "failed") -> dict[int, dict]:
    return {r["case_id"]: r for r in tr.build_results(tr.parse_junit(junit), xfail_status)}


def test_outcomes_map_to_testrail_statuses(junit):
    results = results_by_case(junit)
    assert results[10]["status_id"] == tr.STATUS_IDS["passed"]
    assert results[11]["status_id"] == tr.STATUS_IDS["failed"]
    assert "AssertionError: boom" in results[11]["comment"]
    assert results[12]["status_id"] == tr.STATUS_IDS["failed"]
    assert "known issue" in results[12]["comment"]
    assert "Known site gap" in results[12]["comment"]


def test_skipped_and_untagged_tests_are_not_reported(junit):
    assert set(results_by_case(junit)) == {10, 11, 12, 14}


def test_xfail_status_is_configurable(junit):
    assert results_by_case(junit, "blocked")[12]["status_id"] == tr.STATUS_IDS["blocked"]
    passed = results_by_case(junit, "passed")[12]
    assert passed["status_id"] == tr.STATUS_IDS["passed"]
    assert "known issue" in passed["comment"]


def test_worst_result_wins_when_tests_share_a_case(junit):
    assert results_by_case(junit)[14]["status_id"] == tr.STATUS_IDS["failed"]


def test_elapsed_is_rounded_and_at_least_one_second(junit):
    results = results_by_case(junit)
    assert results[10]["elapsed"] == "2s"
    assert results[12]["elapsed"] == "1s"


class FakeClient:
    def __init__(self, *args):
        self.calls = []

    def add_run(self, project_id, name, case_ids, suite_id):
        self.calls.append(("add_run", project_id, name, case_ids, suite_id))
        return {"id": 99}

    def add_results_for_cases(self, run_id, results):
        self.calls.append(("add_results_for_cases", run_id, [r["case_id"] for r in results]))
        # TestRail answers with result IDs keyed by test ID (test ID = case ID + 1000 here)
        return [{"id": 500 + r["case_id"], "test_id": 1000 + r["case_id"]} for r in results]

    def get_tests(self, run_id):
        return [{"id": 1000 + c, "case_id": c} for c in (10, 11, 12, 14)]

    def add_attachment_to_result(self, result_id, file):
        self.calls.append(("add_attachment_to_result", result_id, file.name))
        return {"attachment_id": 1}


@pytest.fixture
def fake_client(monkeypatch):
    client = FakeClient()
    monkeypatch.setattr(tr, "TestRailClient", lambda *args: client)
    monkeypatch.setenv("TESTRAIL_URL", "https://x.testrail.io")
    monkeypatch.setenv("TESTRAIL_USER", "u")
    monkeypatch.setenv("TESTRAIL_API_KEY", "k")
    for name in ("TESTRAIL_PROJECT_ID", "TESTRAIL_SUITE_ID", "TESTRAIL_XFAIL_STATUS", "TESTRAIL_SCREENSHOTS"):
        monkeypatch.delenv(name, raising=False)
    return client


def test_report_creates_run_in_tagged_project_and_posts_results(junit, fake_client):
    assert tr.report(junit, run_name="Nightly") == 99
    assert fake_client.calls == [
        ("add_run", 1, "Nightly", [10, 11, 12, 14], None),
        ("add_results_for_cases", 99, [10, 11, 12, 14]),
    ]


def test_report_adds_to_existing_run(junit, fake_client):
    tr.report(junit, run_id=7)
    assert fake_client.calls == [("add_results_for_cases", 7, [10, 11, 12, 14])]


def test_dry_run_sends_nothing(junit, fake_client):
    assert tr.report(junit, dry_run=True) is None
    assert fake_client.calls == []


def test_missing_credentials_stop_with_a_clear_message(junit, fake_client, monkeypatch):
    monkeypatch.delenv("TESTRAIL_API_KEY")
    with pytest.raises(SystemExit, match="TESTRAIL_API_KEY is not set"):
        tr.report(junit)


@pytest.fixture
def junit_with_screenshots(tmp_path: Path) -> Path:
    """C11 failed with a screenshot, C12 (xfail) has one whose file is missing."""
    shot = tmp_path / "test_fail.png"
    shot.write_bytes(b"png")
    path = tmp_path / "junit.xml"
    path.write_text(
        JUNIT.replace(
            '<property name="testrail_case_id" value="C11"/>',
            f'<property name="testrail_case_id" value="C11"/>'
            f'<property name="testrail_screenshot" value="{shot}"/>',
        ).replace(
            '<property name="testrail_case_id" value="C12"/>',
            '<property name="testrail_case_id" value="C12"/>'
            '<property name="testrail_screenshot" value="screenshots/does_not_exist.png"/>',
        )
    )
    return path


def test_screenshots_are_read_from_junit_and_missing_files_dropped(junit_with_screenshots):
    shots = tr.screenshots_by_case(tr.parse_junit(junit_with_screenshots))
    assert {c: [f.name for f in files] for c, files in shots.items()} == {11: ["test_fail.png"]}


def test_report_attaches_screenshots_to_the_posted_result(junit_with_screenshots, fake_client):
    tr.report(junit_with_screenshots, run_id=7)
    assert fake_client.calls[-1] == ("add_attachment_to_result", 511, "test_fail.png")


def test_screenshots_can_be_turned_off(junit_with_screenshots, fake_client, monkeypatch):
    monkeypatch.setenv("TESTRAIL_SCREENSHOTS", "false")
    tr.report(junit_with_screenshots, run_id=7)
    assert all(call[0] != "add_attachment_to_result" for call in fake_client.calls)
