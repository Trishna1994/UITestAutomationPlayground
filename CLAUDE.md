# Project notes for Claude

Python QA framework: pytest + pytest-bdd + Playwright (sync). See README.md for layout and conventions.

- Use the project venv: `.venv/bin/pytest`, `.venv/bin/ruff`. Run `ruff check . && ruff format .` after edits.
- UI tests live in `product/<name>/` (features, steps, pages, tests). Generic steps go in `common/steps/`.
- Expected data and URLs go in `config.json`, not in code. Locators: roles/text, never element IDs.
- Every new pytest marker must be registered in `pytest.ini` (`--strict-markers`).
- TestRail: `@P<id>` on Feature, `@C<id>` on Scenario. TestRail import XMLs from the
  `testrail-test-cases` skill go in `test-cases/<product>/` (not `testrail/`).
- Verify changes with `.venv/bin/pytest -q` (unit + UI) before reporting done.
