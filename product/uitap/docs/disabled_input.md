# Disabled Input challenge tests

Page: <http://www.uitestingplayground.com/disabledinput> (`/disabledinput`)

## What the challenge is

The page has an edit field (placeholder "Change me...") and a button
**Enable Edit Field with 5 seconds delay**. Clicking the button disables the field and enables it
again after 5 seconds. A test has to wait for the field to become enabled before typing, rather
than sleeping for a fixed time.

A status line under the button shows what happened:

| When | Status |
|---|---|
| Page loads | `---` |
| Button clicked | `Input Disabled...` |
| 5 seconds later | `Input Enabled...` |
| Text typed and focus leaves the field | `Value changed to: <text>` |

## Scenario

Feature file: [features/disabled_input.feature](../features/disabled_input.feature)

**User enters text as soon as the edit field becomes enabled**. Markers: `uitap`,
`uitap_disabled_input`, `uitap_smoke`.

1. The site is available. Open **Home**, click the **Disabled Input** challenge, and land on `/disabledinput`.
2. The page shows the expected texts, and the edit field is enabled.
3. Click the button. The field becomes disabled, and the status is `Input Disabled...`.
4. Wait for the field to become enabled. The status is `Input Enabled...`.
5. Type a random place name and leave the field. The field holds that text, and the status is
   `Value changed to: <text>`.

## How the test waits and types

- **No fixed delay:** the test uses Playwright's `to_be_enabled()` check, which retries until the
  field is enabled. It allows up to 10 seconds (`ENABLE_TIMEOUT_MS` in the page object) for the
  site's 5-second delay.
- **Real typing:** the text is typed key by key, then **Tab** moves focus out of the field. The
  page only updates the status when the field's change event fires, which happens when focus leaves.

## Test data

Expected data lives in `config.json` under `uitap.disabled_input`:

- `texts`: the page texts checked by "the Disabled Input page should show the expected texts".
- `place_names`: one is picked at random to type into the field.

## Running

```bash
.venv/bin/pytest -m uitap_disabled_input                        # run the test
.venv/bin/pytest -m uitap_disabled_input --headed --slowmo 1000 # watch it at human speed
```

## Files

| File | Purpose |
|---|---|
| [features/disabled_input.feature](../features/disabled_input.feature) | Gherkin scenario |
| [tests/test_disabled_input.py](../tests/test_disabled_input.py) | `@scenario` binding |
| [steps/disabled_input_steps.py](../steps/disabled_input_steps.py) | Step definitions |
| [pages/disabled_input_page.py](../pages/disabled_input_page.py) | Page object: edit field, button, status line |
