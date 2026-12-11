#!/usr/bin/env python3
"""Export open service requests from a paginated API to open_requests.csv."""

import csv
import os
import sys
import tempfile

START_PATH = "/requests"
OUTPUT_FILE = "open_requests.csv"

MOCK_RESPONSES = {
    "/requests": (
        200,
        {
            "items": [
                {"id": "R1", "title": "Check meter", "status": "open"},
                {"id": "R2", "title": "Close ticket", "status": "closed"},
            ],
            "next": "/requests?page=2",
        },
    ),
    "/requests?page=2": (
        200,
        {
            "items": [
                {"id": "R1", "title": "Updated title", "status": "open"},
                {"id": "R3", "title": "Review pump, then log", "status": "open"},
            ],
            "next": None,
        },
    ),
}


class FetchError(Exception):
    """A page could not be fetched, so the export must not be written."""


def mock_get(path):
    """Stand-in for GET <path>: returns (status_code, json_body)."""
    return MOCK_RESPONSES.get(path, (404, {"error": "not found"}))


def fetch_open_requests(get, start_path=START_PATH):
    """Follow `next` from start_path and return the open requests.

    Records are deduplicated by id, keeping the first open occurrence, in the
    order they were first seen. Raises FetchError on any non-200 page.
    """
    rows = []
    seen_ids = set()
    visited = set()
    path = start_path

    while path is not None:
        if path in visited:
            raise FetchError(f"pagination loop: {path} was already fetched")
        visited.add(path)

        status, body = get(path)
        if status != 200:
            raise FetchError(f"GET {path} returned HTTP {status}")

        for item in body["items"]:
            if item["status"] != "open" or item["id"] in seen_ids:
                continue
            seen_ids.add(item["id"])
            rows.append((item["id"], item["title"]))

        path = body["next"]

    return rows


def write_csv(rows, out_path):
    """Write rows to out_path, replacing it only once the file is complete."""
    directory = os.path.dirname(os.path.abspath(out_path))
    fd, tmp_path = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(["id", "title"])
            writer.writerows(rows)
        os.replace(tmp_path, out_path)
    except BaseException:
        os.unlink(tmp_path)
        raise


def main(get=mock_get, out_path=OUTPUT_FILE):
    try:
        rows = fetch_open_requests(get)
    except FetchError as err:
        print(f"Error: {err}. {out_path} was not changed.", file=sys.stderr)
        return 1

    write_csv(rows, out_path)
    print(f"Wrote {len(rows)} open request(s) to {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
