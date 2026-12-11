import contextlib
import io
import os
import tempfile
import unittest

import export_open_requests as exp


def make_get(responses):
    return lambda path: responses.get(path, (404, {}))


class ExportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp_dir = tmp.name
        self.out_path = os.path.join(tmp.name, "open_requests.csv")

    def run_main(self, get):
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), contextlib.redirect_stdout(io.StringIO()):
            code = exp.main(get=get, out_path=self.out_path)
        return code, stderr.getvalue()

    def read_output(self):
        with open(self.out_path, encoding="utf-8", newline="") as f:
            return f.read()

    def test_mock_data_produces_expected_csv(self):
        code, _ = self.run_main(exp.mock_get)
        self.assertEqual(code, 0)
        self.assertEqual(
            self.read_output(),
            'id,title\nR1,Check meter\nR3,"Review pump, then log"\n',
        )

    def test_page_2_http_503_reports_failure_and_leaves_existing_csv_untouched(self):
        with open(self.out_path, "w", encoding="utf-8") as f:
            f.write("id,title\nOLD,Yesterday's export\n")
        responses = dict(exp.MOCK_RESPONSES)
        responses["/requests?page=2"] = (503, {"error": "service unavailable"})

        code, stderr = self.run_main(make_get(responses))

        self.assertNotEqual(code, 0)
        self.assertIn("/requests?page=2", stderr)
        self.assertIn("503", stderr)
        self.assertEqual(self.read_output(), "id,title\nOLD,Yesterday's export\n")
        self.assertEqual(os.listdir(self.tmp_dir), ["open_requests.csv"])

    def test_non_200_creates_no_csv_when_none_existed(self):
        code, _ = self.run_main(make_get({"/requests": (503, {})}))
        self.assertNotEqual(code, 0)
        self.assertFalse(os.path.exists(self.out_path))

    def test_closed_then_open_keeps_the_open_record(self):
        get = make_get({
            "/requests": (200, {
                "items": [
                    {"id": "A", "title": "Closed first", "status": "closed"},
                    {"id": "B", "title": "Other", "status": "open"},
                    {"id": "A", "title": "Open later", "status": "open"},
                ],
                "next": None,
            }),
        })
        self.assertEqual(
            exp.fetch_open_requests(get),
            [("B", "Other"), ("A", "Open later")],
        )

    def test_status_must_match_open_exactly(self):
        get = make_get({
            "/requests": (200, {
                "items": [
                    {"id": "A", "title": "Caps", "status": "Open"},
                    {"id": "B", "title": "Space", "status": "open "},
                    {"id": "C", "title": "Exact", "status": "open"},
                ],
                "next": None,
            }),
        })
        self.assertEqual(exp.fetch_open_requests(get), [("C", "Exact")])

    def test_pagination_loop_fails_instead_of_hanging(self):
        get = make_get({"/requests": (200, {"items": [], "next": "/requests"})})
        with self.assertRaises(exp.FetchError):
            exp.fetch_open_requests(get)


if __name__ == "__main__":
    unittest.main()
