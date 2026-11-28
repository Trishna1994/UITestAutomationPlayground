"""Push test results from test_reports/junit.xml to TestRail.

Each test's TestRail case comes from its @C<id> tag (written to junit.xml by testrail_tags.py).
Tests without a @C tag are ignored. Screenshots of failed/xfailed tests (the testrail_screenshot
property, written by conftest.py) are attached to that case's result.

Run it after pytest:
    python -m utilities.testrail_reporter                      # new run named "Automated run <date>"
    python -m utilities.testrail_reporter --run-name "Nightly"
    python -m utilities.testrail_reporter --run-id 42          # add results to an existing run
    python -m utilities.testrail_reporter --dry-run            # print what would be sent
or let pytest do it at the end of a run:  pytest --testrail

Settings (.env or environment; never commit the API key):
    TESTRAIL_URL         e.g. https://yourcompany.testrail.io
    TESTRAIL_USER        your TestRail login email
    TESTRAIL_API_KEY     TestRail > My Settings > API Keys
    TESTRAIL_PROJECT_ID  optional; defaults to the @P<id> tag on the features
    TESTRAIL_SUITE_ID    only for projects that use multiple test suites
    TESTRAIL_XFAIL_STATUS  status for known failures (xfail): failed (default) | blocked | retest | passed
    TESTRAIL_SCREENSHOTS   failures (default: failed + xfail) | all (every test, see conftest.py) | false
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request
import uuid
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from utilities.config_loader import ROOT

DEFAULT_JUNIT = ROOT / "test_reports" / "junit.xml"

#: TestRail's built-in status IDs.
STATUS_IDS = {"passed": 1, "blocked": 2, "retest": 4, "failed": 5}
#: Worst status wins when several tests report to the same case.
_SEVERITY = {"passed": 0, "retest": 1, "blocked": 2, "failed": 3}
_MAX_COMMENT = 4_000


@dataclass
class TestResult:
    test: str
    case_ids: list[int]
    project_ids: list[int]
    outcome: str  # passed | failed | xfailed | skipped
    seconds: float
    message: str = ""
    screenshots: list[Path] = field(default_factory=list)


def _ids(value: str | None, prefix: str) -> list[int]:
    return [int(v.strip().removeprefix(prefix)) for v in (value or "").split(",") if v.strip()]


def parse_junit(path: Path) -> list[TestResult]:
    """Every <testcase> in a JUnit XML file, with its TestRail IDs and outcome."""
    results = []
    for case in ET.parse(path).iter("testcase"):
        props = {p.get("name"): p.get("value") for p in case.iter("property")}
        failure = case.find("failure")
        if failure is None:
            failure = case.find("error")
        skipped = case.find("skipped")
        if failure is not None:
            outcome, node = "failed", failure
        elif skipped is not None:
            outcome = "xfailed" if skipped.get("type") == "pytest.xfail" else "skipped"
            node = skipped
        else:
            outcome, node = "passed", None
        message = ""
        if node is not None:
            message = (node.get("message") or "").strip()
            details = (node.text or "").strip()
            if details and outcome == "failed":
                message = f"{message}\n\n{details}" if message else details
        name = case.get("name", "")
        classname = case.get("classname", "")
        results.append(
            TestResult(
                test=f"{classname}::{name}" if classname else name,
                case_ids=_ids(props.get("testrail_case_id"), "C"),
                project_ids=_ids(props.get("testrail_project_id"), "P"),
                outcome=outcome,
                seconds=float(case.get("time") or 0),
                message=message,
                screenshots=[
                    _resolve(p.get("value", ""))
                    for p in case.iter("property")
                    if p.get("name") == "testrail_screenshot" and p.get("value")
                ],
            )
        )
    return results


def _resolve(value: str) -> Path:
    """Screenshot paths in junit.xml are relative to the project root."""
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def screenshots_by_case(tests: list[TestResult]) -> dict[int, list[Path]]:
    """Existing screenshot files for each reported case (same filtering as build_results)."""
    shots: dict[int, list[Path]] = {}
    for t in tests:
        if t.outcome == "skipped" or not t.case_ids:
            continue
        for case_id in t.case_ids:
            for shot in t.screenshots:
                if shot.is_file() and shot not in shots.get(case_id, []):
                    shots.setdefault(case_id, []).append(shot)
    return shots


def build_results(tests: list[TestResult], xfail_status: str = "failed") -> list[dict]:
    """One TestRail result per case ID. Untagged and plainly skipped tests are left out."""
    by_case: dict[int, dict] = {}
    for t in tests:
        if t.outcome == "skipped" or not t.case_ids:
            continue
        if t.outcome == "xfailed":
            status = xfail_status
            line = f"{t.test}: known issue (expected failure): {t.message}"
        elif t.outcome == "failed":
            status, line = "failed", f"{t.test}: FAILED\n{t.message}"
        else:
            status, line = "passed", f"{t.test}: passed"
        for case_id in t.case_ids:
            entry = by_case.setdefault(case_id, {"status": "passed", "lines": [], "seconds": 0.0})
            if _SEVERITY[status] > _SEVERITY[entry["status"]]:
                entry["status"] = status
            entry["lines"].append(line)
            entry["seconds"] += t.seconds
    return [
        {
            "case_id": case_id,
            "status_id": STATUS_IDS[entry["status"]],
            "comment": "\n\n".join(entry["lines"])[:_MAX_COMMENT],
            "elapsed": f"{max(1, round(entry['seconds']))}s",
        }
        for case_id, entry in sorted(by_case.items())
    ]


class TestRailClient:
    """Minimal TestRail API v2 client (basic auth with an API key)."""

    def __init__(self, url: str, user: str, api_key: str) -> None:
        self.base = url.rstrip("/") + "/index.php?/api/v2/"
        token = base64.b64encode(f"{user}:{api_key}".encode()).decode()
        self.headers = {"Authorization": f"Basic {token}", "Content-Type": "application/json"}

    def send(self, method: str, endpoint: str, payload: dict | None = None) -> dict:
        data = json.dumps(payload).encode() if payload is not None else None
        request = urllib.request.Request(self.base + endpoint, data=data, headers=self.headers, method=method)
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                body = response.read().decode()
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")
            raise RuntimeError(f"TestRail {method} {endpoint} failed: HTTP {exc.code} {detail}") from exc
        return json.loads(body) if body else {}

    def add_run(self, project_id: int, name: str, case_ids: list[int], suite_id: int | None) -> dict:
        payload: dict = {"name": name, "include_all": False, "case_ids": case_ids}
        if suite_id:
            payload["suite_id"] = suite_id
        return self.send("POST", f"add_run/{project_id}", payload)

    def add_results_for_cases(self, run_id: int, results: list[dict]) -> list:
        return self.send("POST", f"add_results_for_cases/{run_id}", {"results": results})

    def get_tests(self, run_id: int) -> list[dict]:
        """Every test in a run (follows TestRail's pagination)."""
        tests: list[dict] = []
        endpoint: str | None = f"get_tests/{run_id}"
        while endpoint:
            page = self.send("GET", endpoint)
            if isinstance(page, list):  # older TestRail versions: no pagination
                return page
            tests.extend(page.get("tests", []))
            nxt = (page.get("_links") or {}).get("next")
            endpoint = nxt.split("/api/v2/", 1)[1] if nxt else None
        return tests

    def add_attachment_to_result(self, result_id: int, file: Path) -> dict:
        boundary = uuid.uuid4().hex
        head = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="attachment"; filename="{file.name}"\r\n'
            "Content-Type: image/png\r\n\r\n"
        )
        body = head.encode() + file.read_bytes() + f"\r\n--{boundary}--\r\n".encode()
        headers = {**self.headers, "Content-Type": f"multipart/form-data; boundary={boundary}"}
        request = urllib.request.Request(
            self.base + f"add_attachment_to_result/{result_id}", data=body, headers=headers, method="POST"
        )
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                text = response.read().decode()
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")
            raise RuntimeError(f"TestRail attachment upload failed: HTTP {exc.code} {detail}") from exc
        return json.loads(text) if text else {}


def _setting(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise SystemExit(f"{name} is not set. Add it to .env (see .env.example).")
    return value


def report(
    junit: Path = DEFAULT_JUNIT,
    run_name: str | None = None,
    run_id: int | None = None,
    dry_run: bool = False,
) -> int | None:
    """Push results; returns the TestRail run ID (None on a dry run or when nothing is tagged)."""
    if not junit.is_file():
        raise SystemExit(f"JUnit report not found: {junit}. Run pytest first.")
    tests = parse_junit(junit)
    xfail_status = os.environ.get("TESTRAIL_XFAIL_STATUS", "failed").strip().lower() or "failed"
    if xfail_status not in STATUS_IDS:
        raise SystemExit(f"TESTRAIL_XFAIL_STATUS must be one of {sorted(STATUS_IDS)}, got {xfail_status!r}")
    results = build_results(tests, xfail_status)
    untagged = sorted(t.test for t in tests if not t.case_ids and t.outcome != "skipped")
    if untagged:
        print(f"TestRail: {len(untagged)} test(s) have no @C tag and are not reported:")
        for name in untagged:
            print(f"  - {name}")
    if not results:
        print("TestRail: no tests with a @C tag in the report; nothing to send.")
        return None

    names = {v: k for k, v in STATUS_IDS.items()}
    summary = ", ".join(f"C{r['case_id']}={names[r['status_id']]}" for r in results)
    if dry_run:
        print(f"TestRail (dry run): would report {len(results)} case(s): {summary}")
        print(json.dumps(results, indent=2))
        for case_id, files in sorted(screenshots_by_case(tests).items()):
            print(f"  would attach to C{case_id}: {', '.join(f.name for f in files)}")
        return None

    client = TestRailClient(_setting("TESTRAIL_URL"), _setting("TESTRAIL_USER"), _setting("TESTRAIL_API_KEY"))
    if run_id is None:
        project = os.environ.get("TESTRAIL_PROJECT_ID", "").strip()
        tag_projects = sorted({p for t in tests for p in t.project_ids})
        if project:
            project_id = int(project.removeprefix("P"))
        elif len(tag_projects) == 1:
            project_id = tag_projects[0]
        else:
            raise SystemExit(f"Set TESTRAIL_PROJECT_ID (features use project tags {tag_projects or 'none'}).")
        suite = os.environ.get("TESTRAIL_SUITE_ID", "").strip()
        name = run_name or f"Automated run {datetime.now():%Y-%m-%d %H:%M}"
        run = client.add_run(project_id, name, [r["case_id"] for r in results], int(suite) if suite else None)
        run_id = run["id"]
        print(f'TestRail: created run R{run_id} "{name}" in project P{project_id}')
    posted = client.add_results_for_cases(run_id, results)
    print(f"TestRail: posted {len(results)} result(s) to run R{run_id}: {summary}")
    if os.environ.get("TESTRAIL_SCREENSHOTS", "true").strip().lower() not in ("false", "0", "no"):
        attach_screenshots(client, run_id, posted, screenshots_by_case(tests))
    return run_id


def attach_screenshots(
    client: TestRailClient, run_id: int, posted: list[dict], shots: dict[int, list[Path]]
) -> None:
    """Attach each case's screenshots to the result just posted for it.
    Results carry a test_id, not a case_id, so map them through the run's tests."""
    if not shots:
        return
    case_of_test = {t["id"]: t["case_id"] for t in client.get_tests(run_id)}
    result_of_case = {case_of_test.get(r.get("test_id")): r["id"] for r in posted or []}
    sent = 0
    for case_id, files in sorted(shots.items()):
        result_id = result_of_case.get(case_id)
        if result_id is None:
            print(f"TestRail: no result found for C{case_id}; screenshot not attached")
            continue
        for file in files:
            try:
                client.add_attachment_to_result(result_id, file)
                sent += 1
            except (RuntimeError, OSError) as exc:  # a missing screenshot must not lose the results
                print(f"TestRail: could not attach {file.name} to C{case_id}: {exc}")
    print(f"TestRail: attached {sent} screenshot(s)")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Push pytest JUnit results to TestRail.")
    parser.add_argument("--junit", type=Path, default=DEFAULT_JUNIT, help="JUnit XML (default: %(default)s)")
    parser.add_argument("--run-name", help='Name for the new run (default: "Automated run <date time>")')
    parser.add_argument("--run-id", type=int, help="Add results to this existing run instead of creating one")
    parser.add_argument("--dry-run", action="store_true", help="Print the results without sending them")
    args = parser.parse_args(argv)
    try:
        report(args.junit, args.run_name, args.run_id, args.dry_run)
    except RuntimeError as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
