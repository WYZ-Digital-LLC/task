# Open service requests export

`export_open_requests.py` reads a paginated `GET /requests` API and writes the open requests to `open_requests.csv`.

The API is currently a mock: a local function in the script that returns a status code and JSON for each path.

## What it does

- Starts at `/requests` and follows each page's `next` path until it is `null`.
- Keeps only records whose `status` is exactly `open`.
- Removes duplicates by `id`, keeping the first open occurrence.
- Preserves the order in which records were first seen.
- Writes `open_requests.csv` with the columns `id,title`.

If any page returns a non-200 status, the script prints the failing path and status, exits with code 1, and leaves any existing `open_requests.csv` unchanged.

## Requirements

- Python 3 (standard library only, nothing to install).

## Run the script

From this folder:

```
python3 export_open_requests.py
```

Expected terminal output:

```
Wrote 2 open request(s) to open_requests.csv
```

Expected contents of `open_requests.csv`:

```
id,title
R1,Check meter
R3,"Review pump, then log"
```

## Run the tests

```
python3 -m unittest -v
```

Expected result: 6 tests run and the last line is `OK`.

The two main checks are:

| Test | What it confirms |
|---|---|
| `test_mock_data_produces_expected_csv` | The CSV matches the expected contents above. |
| `test_page_2_http_503_reports_failure_and_leaves_existing_csv_untouched` | When page 2 returns HTTP 503, the script exits nonzero, names the path and status, and does not change an existing CSV. |

The tests write to a temporary folder, so they never modify the real `open_requests.csv`.

## Files

| File | Purpose |
|---|---|
| `export_open_requests.py` | The script, including the mock API. |
| `test_export_open_requests.py` | Automated tests. |
| `open_requests.csv` | The output, created when the script runs. |
