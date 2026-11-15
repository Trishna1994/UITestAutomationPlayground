# Framework Structure

Use this file as the map of the framework and as the plan for upgrading it later.

- **Part 1** describes what is in the project and runs today.
- **Part 2** lists what the reference structure has that we haven't built yet, with enough detail to add each piece back.

Stack: **Python, pytest, pytest-bdd (Gherkin), Playwright (sync API)**. Reports are pytest-html and JUnit,
and TestRail case IDs come from tags.

---

## Part 1: Current structure (in use)

```
.
├── conftest.py              # Root hooks: CLI options, browser/page fixtures, screenshot on failure, step auto-loading
├── pytest.ini               # testpaths, markers (--strict-markers), HTML + JUnit report
├── config.json              # Non-secret settings per product and env (URLs, page paths, expected data)
├── .env / .env.example      # Local settings (TEST_ENV, BROWSER); .env is never committed
├── requirements.txt         # Pinned dependencies
├── ruff.toml                # Lint and format rules
├── README.md                # Setup, run commands, conventions
├── STRUCTURE.md             # This file
├── CLAUDE.md                # Project rules for Claude Code
│
├── product/uitap/           # UI/BDD tests for UI Test Automation Playground
│   ├── conftest.py          #   product fixtures: product_name, base_url, uitap_config, page objects
│   ├── features/            #   Gherkin
│   │   ├── home.feature     #     @P1 @uitap @uitap_home: page content (@C7), challenge list, challenge links
│   │   └── text_input.feature #   @P1 @uitap @uitap_text_input: texts + button renamed by typing
│   ├── steps/               #   @given/@when/@then, one file per page
│   │   ├── home_steps.py
│   │   └── text_input_steps.py
│   ├── pages/               #   Page objects (role/text locators, no element IDs)
│   │   ├── home_page.py     #     HomePage: heading, quote, challenge list, open_challenge()
│   │   ├── challenge_page.py #    ChallengePage: heading of any challenge page
│   │   └── text_input_page.py #   TextInputPage: name input, updating button (real key presses)
│   └── tests/               #   @scenario bindings, one pytest test per scenario
│       ├── test_home.py     #     one feature file per page, one test file per feature
│       └── test_text_input.py
│
├── common/
│   ├── pages/base_page.py   # BasePage: path, open(), wait_for_ready()
│   └── steps/navigation_steps.py  # Generic steps: app available, open page, on page, tab title
│
├── utilities/
│   ├── config_loader.py     # get_test_env(), get_config(), get_base_url(), get_page_path()
│   ├── testrail_tags.py     # @C/@P tags -> JUnit properties (not pytest markers)
│   ├── html_report_utils.py # Gherkin steps, per-check rows, TestRail IDs, screenshots in pytest-html
│   └── test_utils.py        # log_step_result(), clean_text()
│
├── test-cases/uitap/        # TestRail import XMLs (from the testrail-test-cases skill)
│   ├── update_cases.xml     #   existing case C7 -> "Update existing test cases" mode
│   └── new_cases.xml        #   challenge-list case -> "Add new test cases" mode
│
├── tests/unit/              # Unit tests for the framework (config_loader, testrail_tags)
│
└── test_reports/, screenshots/   # Generated output (git-ignored)
```

### How a test runs

```
.feature (Gherkin) → tests/test_*.py (@scenario) → steps/*.py (@given/@when/@then)
                   → pages/*.py (Page Object, Playwright) → browser → uitestingplayground.com
```

### Dependencies (requirements.txt)

| Package | Used for |
|---|---|
| pytest 9.2.0 | Test runner |
| pytest-bdd 9.0.1 | Gherkin feature files and steps |
| playwright 1.65.1 | Browser automation |
| pytest-html 4.2.0 | `test_reports/report.html` |
| pytest-xdist 3.8.0 | Parallel runs (`-n 4`) |
| python-dotenv 1.2.4 | Loads `.env` |
| ruff 0.17.5 | Lint and format |

### Run commands

```bash
source .venv/bin/activate
pytest                                      # everything (UI + unit)
pytest -m uitap_smoke                       # quick smoke checks
pytest -m uitap                             # all UITAP tests
pytest -m uitap_home --headed               # one area, visible browser
pytest -m uitap -n 4                        # parallel
pytest tests/unit                           # framework unit tests
TEST_ENV=prod pytest -m uitap                # choose the env
ruff check . && ruff format .               # lint / format
```

### Conventions

- **Tags:**
  - `@P<id>` on the Feature line is the TestRail project ID.
  - `@C<id>` on a scenario is the TestRail case ID.
  - Any other tag is a pytest marker and must be registered in `pytest.ini`.
- **Locators:** use roles and visible text, never element IDs (UITAP generates some IDs dynamically).
  Locators live only in page objects. Steps never use raw selectors.
- **Config, not code:** URLs, page paths and expected data go in `config.json` under the product key.
- **Reporting each check:** call `log_step_result()` for every item a step checks, then assert once at the end.

---

## Part 2: Not in use yet (upgrade backlog)

These come from the reference structure ("Project Structure — Quick Guide") and are not in the project yet.
Each entry says what the piece is for and what to do when we add it.

### Pipeline configs (`pipeline_configs/`)

Removed for now: we run tests directly with `pytest -m <marker>`. Add these back together with Jenkins,
so a CI job can choose what to run by name (`PIPELINE_CONFIG=uitap-smoke`).

| File | Purpose |
|---|---|
| `pipeline_configs/<name>.yaml` | A run spec: product folder(s), markers and environment |
| `utilities/run_spec.py` | pytest plugin: `pytest --pipeline-config=<name>` turns the YAML into collection paths, `-m` and `TEST_ENV` |
| `tests/unit/test_run_spec.py` | Unit tests for the plugin |

To restore it:

1. Add `pyyaml==6.0.3` to `requirements.txt`.
2. Create the files below.
3. Add `"utilities.run_spec"` to `pytest_plugins` in the root `conftest.py`.

<details>
<summary>pipeline_configs/uitap-smoke.yaml</summary>

```yaml
pipeline_name: uitap-smoke
product: uitap
description: "UITAP quick smoke checks"
markers:
  - uitap_smoke
environment: prod
```

For `uitap-regression.yaml`, use `markers: [uitap]` instead.
</details>

<details>
<summary>utilities/run_spec.py (working version, removed with all tests passing)</summary>

```python
"""pytest plugin: `pytest --pipeline-config=<name>` runs pipeline_configs/<name>.yaml.

The YAML sets which product folder(s) to collect, the marker expression and TEST_ENV.
A TEST_ENV set in the shell overrides the YAML's environment.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
PIPELINE_DIR = ROOT / "pipeline_configs"

# Captured at import, before .env is loaded, so only a real shell TEST_ENV overrides the YAML.
_SHELL_TEST_ENV = os.environ.get("TEST_ENV")


def load_pipeline(name: str, directory: Path = PIPELINE_DIR) -> dict[str, Any]:
    path = directory / f"{name}.yaml"
    if not path.exists():
        available = ", ".join(sorted(p.stem for p in directory.glob("*.yaml")))
        raise pytest.UsageError(f"Pipeline config '{name}' not found. Available: {available}")
    spec = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    missing = [k for k in ("product", "environment") if not spec.get(k)]
    if missing:
        raise pytest.UsageError(f"{path.name} is missing: {', '.join(missing)}")
    return spec


def as_list(value: str | list[str] | None) -> list[str]:
    if not value:
        return []
    return [value] if isinstance(value, str) else list(value)


def build_markexpr(markers: list[str], existing: str = "") -> str:
    """['a', 'b'] -> 'a or b'; combined with any -m given on the command line."""
    expr = " or ".join(markers)
    if existing and expr:
        return f"({existing}) and ({expr})"
    return existing or expr


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--pipeline-config",
        default=None,
        help="Name of a pipeline_configs/<name>.yaml run spec (product, markers, environment)",
    )


@pytest.hookimpl(tryfirst=True)
def pytest_configure(config: pytest.Config) -> None:
    name = config.getoption("--pipeline-config")
    if not name:
        return
    spec = load_pipeline(name)

    products = as_list(spec["product"])
    for product in products:
        if not (ROOT / "product" / product).is_dir():
            raise pytest.UsageError(f"{name}.yaml: product folder 'product/{product}' does not exist")
    config.args[:] = [str(ROOT / "product" / p) for p in products]
    config.option.markexpr = build_markexpr(as_list(spec.get("markers")), config.option.markexpr)
    os.environ["TEST_ENV"] = _SHELL_TEST_ENV or spec["environment"]
```
</details>

### CI: Jenkins (`ci/`)

Removed for now because nothing runs it.

| File | Purpose |
|---|---|
| `ci/test-run.Jenkinsfile` | Main runner (needs pipeline configs above). Parameters: `PIPELINE_CONFIG`, `BRANCH`, `TEST_ENV`. Stages: validate → checkout → install → lint → run tests → report to TestRail |
| `ci/pr-check.Jenkinsfile` | Runs on each PR: checks the PR title, runs Ruff, validates TestRail case IDs and runs tests for the changed products |
| `ci/scheduled/*.Jenkinsfile` | Cron jobs (daily/weekly), built from `_template.Jenkinsfile` |
| `ci/scripts/report_to_testrail.py` | Reads `testrail_case_id` from `test_reports/junit.xml` and posts results through the TestRail API |

<details>
<summary>Starting point for ci/test-run.Jenkinsfile (this was written earlier but never run)</summary>

```groovy
pipeline {
  agent any
  parameters {
    string(name: 'PIPELINE_CONFIG', defaultValue: 'uitap-smoke', description: 'pipeline_configs/<name>.yaml')
    string(name: 'BRANCH', defaultValue: 'main', description: 'Branch to test')
    string(name: 'TEST_ENV', defaultValue: '', description: 'Optional env override (e.g. prod)')
  }
  stages {
    stage('Validate') {
      steps { sh 'test -f "pipeline_configs/${PIPELINE_CONFIG}.yaml" || (echo "Unknown PIPELINE_CONFIG" && exit 1)' }
    }
    stage('Checkout') {
      steps { checkout scmGit(branches: [[name: params.BRANCH]], userRemoteConfigs: scm.userRemoteConfigs) }
    }
    stage('Install') {
      steps {
        sh '''
          python3 -m venv .venv
          . .venv/bin/activate
          pip install -q -r requirements.txt
          playwright install --with-deps chromium
        '''
      }
    }
    stage('Lint') { steps { sh '. .venv/bin/activate && ruff check .' } }
    stage('Run tests') {
      steps {
        sh '''
          . .venv/bin/activate
          if [ -n "$TEST_ENV" ]; then export TEST_ENV; else unset TEST_ENV; fi
          pytest --pipeline-config="$PIPELINE_CONFIG"
        '''
      }
    }
    // TODO: "Report to TestRail" stage (ci/scripts/report_to_testrail.py)
  }
  post {
    always {
      junit allowEmptyResults: true, testResults: 'test_reports/junit.xml'
      archiveArtifacts allowEmptyArchive: true, artifacts: 'test_reports/**, screenshots/**'
    }
  }
}
```
</details>

### TestRail result reporting

Today, TestRail tags only end up in the JUnit XML as `testrail_case_id` and `testrail_project_id`.
To push results to TestRail automatically:

- Add these to `.env.example`: `TESTRAIL_URL=https://uitestautomationplayground.testrail.io`, `TESTRAIL_USER=`, `TESTRAIL_API_KEY=`.
- Write `ci/scripts/report_to_testrail.py`. It should create a run and post a pass or fail result for each case ID.
- Add `@C<id>` to the challenges scenario once its case has been imported into TestRail.
- Confirm that `@P1` is the right TestRail project ID (it was a guess).

### Utilities not yet added

| File | Purpose |
|---|---|
| `utilities/test_report_manager.py` | A report folder per run (`test_reports/run_<timestamp>/`) with `metadata.json` |
| `utilities/retest.py` | Reruns failed tests (default 3; `--retest-count` / `RETEST_COUNT`) |
| `utilities/box_utils.py` | Fetches large datasets from Box |
| `utilities/llm_utils*.py` | LLM-as-judge (Azure OpenAI / LangChain); only needed for chatbot testing |
| `common/pages/page_factory.py` | A `Pages` factory that builds page objects by name |

### Folders not yet added

| Folder | Purpose | When to add |
|---|---|---|
| `datasets/` | Local data files (xlsx/txt/csv) for data-driven tests; large ones in Box | When a test needs external data |
| `results/` | Generated output from evaluation runs (git-ignored) | Together with `evaluation/` |
| `scripts/` | One-off and ops scripts | When needed |
| `raptor_engine/` | Headless WebSocket/REST test engine with regex, metadata and LLM checks | Chatbot or API testing only |
| `evaluation/` | Dataset-driven, LLM-graded answer evaluation written to CSV | Chatbot testing only |
| `product/<name>/campaigns.py` | Optional product-specific helpers | When a product needs them |

### Other ideas

- **Scenario Outline + Examples** for data-driven runs (one row per variation).
- **More environments**: add `stg` and `dev` URLs under `uitap.base_url` in `config.json`.
- **More browsers**: `pytest --browser-name=firefox` already works after `playwright install firefox`.

### Checklist for adding a backlog item

1. Add the file or folder at the path shown above.
2. New dependency? Pin it in `requirements.txt`.
3. New marker? Register it in `pytest.ini`.
4. New secret? Add it to `.env.example` (and never to `config.json`).
5. Move the entry from Part 2 to Part 1 of this file and update `README.md`.
6. Run `ruff check . && ruff format . && pytest -q`.
