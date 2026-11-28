# File Upload challenge tests

Page: <http://www.uitestingplayground.com/upload> (`/upload`)

## What the challenge is

The page has an upload widget inside an iframe (the Playground). The widget's file input is hidden.
You attach a file by dragging it onto the dashed box or by clicking **Browse files** inside the box.
The box says it supports `.PDF`, `.DOCX`, `.PPTX`, `.TXT` and `.XLSX`, up to 15 MB per file.

When a file is attached, the box shows the file name and the message **"1 file(s) selected"**.

## Scenarios

Feature file: [features/file_upload.feature](../features/file_upload.feature)

All scenarios start the same way (Background): the site is available, open **Home**, click the
**File Upload** challenge, and land on `/upload`.

| Scenario | Marker | Checks | Result today |
|---|---|---|---|
| User uploads a PDF file using the Browse files button | `uitap_smoke` | Page texts, upload box visible, select `sample.pdf`, file name and "1 file(s) selected" shown | Pass |
| User uploads a `<file type>` file using the Browse files button (DOCX, PPTX, TXT, XLSX) | `uitap_file_upload_other_types` | Upload box visible, select the sample file, file name and "1 file(s) selected" shown | Pass |
| Upload of an unsupported `<file type>` file is rejected (PNG, JPG, CSV) | `uitap_file_upload_unsupported` | Select the file, file name and "1 file(s) selected" are **not** shown | Expected failure (`xfail`) |

All scenarios also carry the feature-level markers `uitap` and `uitap_file_upload`.

## How the test handles the file dialog

Playwright waits for the file chooser that **Browse files** opens and sets the file directly, so
no OS file dialog appears and the test doesn't depend on files on anyone's Desktop. Clicking
elsewhere in the dashed box does not open a chooser, so the test clicks the **Browse files** button.

## Known site gap: no file type check

The site accepts any file type. A PNG, JPG or CSV is listed with "1 file(s) selected" just like a
supported file. The `accept` filter on the input only limits what the OS file dialog shows.

The unsupported-type scenario is therefore marked
`@pytest.mark.xfail(strict=True)` in [tests/test_file_upload.py](../tests/test_file_upload.py):

- Today it reports **XFAIL**, and the suite stays green.
- If the site starts rejecting unsupported files, the test passes, strict mode turns that into a
  failure, and the marker should be removed.
- To see it as a plain failure, run with `--runxfail` or delete the marker.

## Test data

Expected data lives in `config.json` under `uitap.file_upload`:

- `texts`: the page texts checked by "the File Upload page should show the expected texts".
- `sample_files`: one supported sample file per type.
- `unsupported_files`: one unsupported sample file per type.

The files are in [test-data/uitap/](../../../test-data/uitap/). They are small, real files that
open in their usual apps:

| Supported | Unsupported |
|---|---|
| `sample.pdf`, `sample.docx`, `sample.pptx`, `sample.txt`, `sample.xlsx` | `sample.png`, `sample.jpg`, `sample.csv` |

To test another type, add a file to `test-data/uitap/`, add it to the right list in `config.json`,
and add a row to the scenario's `Examples` table.

## Running

```bash
.venv/bin/pytest -m uitap_file_upload                      # all File Upload tests
.venv/bin/pytest -m uitap_file_upload_other_types          # DOCX, PPTX, TXT, XLSX only
.venv/bin/pytest -m uitap_file_upload_unsupported -rx      # unsupported types, with the xfail reason
.venv/bin/pytest -m uitap_file_upload --headed --slowmo 1000   # watch it at human speed
```

## Files

| File | Purpose |
|---|---|
| [features/file_upload.feature](../features/file_upload.feature) | Gherkin scenarios |
| [tests/test_file_upload.py](../tests/test_file_upload.py) | `@scenario` bindings and the `xfail` marker |
| [steps/file_upload_steps.py](../steps/file_upload_steps.py) | Step definitions |
| [pages/file_upload_page.py](../pages/file_upload_page.py) | Page object: iframe, upload box, Browse files, file chooser |
