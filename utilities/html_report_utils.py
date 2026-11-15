"""pytest plugin: adds Gherkin steps, per-check results, TestRail IDs and screenshots to pytest-html."""

from __future__ import annotations

import base64
from html import escape

import pytest
from pytest_html import extras

from utilities.testrail_tags import testrail_ids

ROWS = pytest.StashKey[list]()


def _rows(item: pytest.Item) -> list[dict]:
    if ROWS not in item.stash:
        item.stash[ROWS] = []
    return item.stash[ROWS]


def record_check(item: pytest.Item, name: str, passed: bool, detail: str = "") -> None:
    status = "PASS" if passed else "FAIL"
    _rows(item).append({"kind": "check", "name": name, "status": status, "detail": detail})


def add_screenshot(report: pytest.TestReport, png: bytes) -> None:
    report.extras = [*getattr(report, "extras", []), extras.png(base64.b64encode(png).decode(), "Screenshot")]


# --- Gherkin step tracking ---------------------------------------------------------------------


def pytest_bdd_before_step(request, feature, scenario, step, step_func) -> None:
    _rows(request.node).append(
        {"kind": "step", "name": f"{step.keyword} {step.name}", "status": "RUNNING", "detail": ""}
    )


def _finish_step(request, status: str, detail: str = "") -> None:
    for row in reversed(_rows(request.node)):
        if row["kind"] == "step":
            row["status"], row["detail"] = status, detail
            return


def pytest_bdd_after_step(request, feature, scenario, step, step_func, step_func_args) -> None:
    _finish_step(request, "PASS")


def pytest_bdd_step_error(request, feature, scenario, step, step_func, step_func_args, exception) -> None:
    message = str(exception).splitlines()[0] if str(exception) else type(exception).__name__
    _finish_step(request, "FAIL", message)


# --- Render into the HTML report --------------------------------------------------------------

_COLORS = {"PASS": "#1a7f37", "FAIL": "#cf222e", "RUNNING": "#9a6700"}


def _render(item: pytest.Item) -> str:
    ids = testrail_ids(item)
    header = ""
    if ids["case"] or ids["project"]:
        header = f"<p><b>TestRail:</b> {escape(' '.join(ids['project'] + ids['case']))}</p>"
    lines = []
    for row in _rows(item):
        indent = "&nbsp;" * 8 if row["kind"] == "check" else ""
        weight = "600" if row["kind"] == "step" else "400"
        detail = f" <span style='color:#57606a'>— {escape(row['detail'])}</span>" if row["detail"] else ""
        status = row["status"] if row["status"] != "RUNNING" else "NOT RUN"
        lines.append(
            f"<tr><td style='color:{_COLORS[row['status']]};font-weight:600;padding-right:12px'>{status}</td>"
            f"<td style='font-weight:{weight}'>{indent}{escape(row['name'])}{detail}</td></tr>"
        )
    table = f"<table style='font-family:monospace;font-size:13px'>{''.join(lines)}</table>" if lines else ""
    return header + table


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo):
    outcome = yield
    report = outcome.get_result()
    if report.when == "call":
        html = _render(item)
        if html:
            report.extras = [*getattr(report, "extras", []), extras.html(html)]


def pytest_html_report_title(report) -> None:
    report.title = "QA Automation Report"
