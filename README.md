# QA Automation Framework — UI Test Automation Playground

Python UI test framework built on **pytest + pytest-bdd (Gherkin) + Playwright**, reporting to
 **HTML/JUnit** with **TestRail** case IDs.

Full structure and upgrade backlog (Jenkins, TestRail reporting, …): [STRUCTURE.md](STRUCTURE.md).

Product under test: [UI Test Automation Playground](http://www.uitestingplayground.com) (`uitap`).

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt && playwright install chromium
cp .env.example .env            # optional local settings (TEST_ENV, BROWSER)
```

## Running

```bash
pytest                                      # everything (UI + unit)
pytest -m uitap_smoke                       # quick smoke checks
pytest -m uitap                             # all UITAP tests
pytest -m uitap_home --headed               # one area, visible browser
pytest -m uitap -n 4                        # parallel (pytest-xdist)
pytest product --browser-name=firefox       # other engine (playwright install firefox first)
pytest tests/unit                           # framework unit tests
TEST_ENV=prod pytest -m uitap                # choose the env
ruff check . && ruff format .               # lint / format
```

Reports: `test_reports/report.html` (Gherkin steps + per-check PASS/FAIL rows, TestRail IDs,
screenshot on failure) and `test_reports/junit.xml` (with `testrail_case_id` properties).

## TestRail results

Tests tagged `@C<id>` post their result to that TestRail case. Untagged tests are skipped.

1. Fill in the `TESTRAIL_*` settings in `.env` (see `.env.example`). The API key comes from TestRail → My Settings → API Keys.
2. Run with `--testrail`. A new run is created and one result is posted per case:
   ```bash
   pytest -m uitap --testrail                                  # run "Automated run <date time>"
   pytest -m uitap --testrail --testrail-run-name "Nightly"
   pytest -m uitap --testrail --testrail-run-id 42             # add to an existing run
   python -m utilities.testrail_reporter --dry-run             # show what the last run would send
   ```

Status mapping: passed → Passed, failed or error → Failed, xfail (known issue) → Failed with a
"known issue" comment (change it with `TESTRAIL_XFAIL_STATUS=blocked` or `passed`), skipped → not sent.
In a Scenario Outline, put the `@C` tag on each `Examples:` block so every row has its own case.

### Screenshots

Failed and xfail (known issue) tests save a full-page screenshot to `screenshots/` and the HTML report.
With `--testrail`, each screenshot is also attached to that case's result in the run (open the result
in TestRail to see it). Set `TESTRAIL_SCREENSHOTS` in `.env` to choose which results get one:
`failures` (default: failed and xfail tests), `all` (every test, including passed), or `false` (none).

Running locally, end to end:

```bash
cp .env.example .env                                  # once: fill in TESTRAIL_URL, _USER, _API_KEY
.venv/bin/pytest --headed --testrail                  # run, post results + screenshots to a new run
.venv/bin/python -m utilities.testrail_reporter --dry-run   # preview: results and screenshots, nothing sent
.venv/bin/python -m utilities.testrail_reporter --run-id 3  # re-send the last run's results to run R3
```

On macOS with Python from python.org, run `Install Certificates.command` (in `/Applications/Python 3.x/`)
once; without it the upload fails with `CERTIFICATE_VERIFY_FAILED`.

## Layout

```
.
├── conftest.py              # Root hooks: CLI options, browser/page fixtures, screenshots, step auto-loading
├── pytest.ini               # testpaths, markers (--strict-markers), html + junit report
├── config.json              # Non-secret settings per product and env (URLs, pages, expected data)
├── .env / .env.example      # Local settings, never committed
├── requirements.txt
├── ruff.toml                # Lint rules
│
├── product/uitap/           # UI/BDD tests for one product
│   ├── conftest.py          #   product fixtures: base_url, product_name, page objects
│   ├── features/*.feature   #   Gherkin: @P<project> on Feature, @C<case> + markers per scenario
│   ├── steps/*_steps.py     #   @given/@when/@then (auto-loaded by root conftest)
│   ├── pages/*.py           #   Page Objects: locators + actions
│   └── tests/test_*.py      #   @scenario bindings, one pytest test per scenario
├── common/
│   ├── pages/base_page.py   # Shared page-object behaviour
│   └── steps/               # Generic steps (open page, tab title, app available)
├── utilities/
│   ├── config_loader.py     # get_test_env(), get_config(), get_base_url(), get_page_path()
│   ├── testrail_tags.py     # @C/@P tags -> JUnit properties (not pytest markers)
│   ├── html_report_utils.py # Steps, checks, TestRail IDs, screenshots in pytest-html
│   └── test_utils.py        # log_step_result(), clean_text()
├── test-cases/uitap/        # TestRail import XMLs
└── tests/unit/              # Unit tests for the framework itself
    test_reports/, screenshots/   # Generated output (git-ignored)
```

Flow: `.feature` → `tests/test_*.py` (`@scenario`) → `steps/*.py` → `pages/*.py` → browser.

## Conventions

- **Tags**: `@P1` on the Feature line = TestRail project ID; `@C7` on a scenario = TestRail case ID;
  everything else (`@uitap`, `@uitap_smoke`, …) is a pytest marker and must be registered in `pytest.ini`.
- **Page Objects** own all locators. Prefer roles and visible text; never rely on element IDs
  (some UITAP pages generate them dynamically). Steps never touch raw selectors.
- **Config, not code**: URLs, page paths and expected data live in `config.json` under the product key
  (`base_url` has one value per env). Read them with `utilities/config_loader.py`.
- **Per-check reporting**: when a step checks many things, call `log_step_result()` for each so the
  HTML report shows every item, then assert once at the end with all failures.

## Adding a scenario

1. Add the scenario to `product/<name>/features/<area>.feature` (tags: markers + `@C<id>`).
2. Bind it in `product/<name>/tests/test_<area>.py` with `@scenario(...)`.
3. Implement missing steps in `product/<name>/steps/<area>_steps.py` (or `common/steps/` if generic).
4. Add locators/actions to a page object in `product/<name>/pages/` and expose it as a fixture
   in `product/<name>/conftest.py`.
5. New marker? Register it in `pytest.ini`.

## Adding a product

Create `product/<name>/` with the folders above, a `conftest.py` that defines `product_name`,
`base_url` and page-object fixtures, and a `"<name>"` block in `config.json`.
