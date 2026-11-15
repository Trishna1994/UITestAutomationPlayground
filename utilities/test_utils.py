"""Helpers for step implementations."""

from __future__ import annotations

import logging

import pytest

from utilities import html_report_utils

log = logging.getLogger("qa")


def log_step_result(request: pytest.FixtureRequest, name: str, passed: bool, detail: str = "") -> None:
    """Record one check (pass/fail) so it appears as its own row in the HTML report."""
    html_report_utils.record_check(request.node, name, passed, detail)
    log.info("%s  %s%s", "PASS" if passed else "FAIL", name, f"  ({detail})" if detail else "")


def clean_text(text: str | None) -> str:
    """Collapse whitespace (incl. non-breaking spaces and line breaks) and trim."""
    return " ".join((text or "").split())
