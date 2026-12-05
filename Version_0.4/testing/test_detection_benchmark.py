"""Accounting and dataset invariants for the Phase 6 benchmark."""

from collections import Counter
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from testing import detection_benchmark as bench


def case(expected, detected):
    return {"expected": expected, "detected": detected, "seconds": 0.5,
            "error": "timeout" if detected is None else None}


class BenchmarkTests(unittest.TestCase):
    def test_confusion_matrix_and_rates(self):
        rows = ([case(True, True)] * 3 + [case(False, False)] * 4
                + [case(False, True)] * 2 + [case(True, False), case(False, None)])
        m = bench.metrics(rows)
        self.assertEqual([m[k] for k in ("tp", "tn", "fp", "fn", "processing_errors")],
                         [3, 4, 2, 1, 1])
        self.assertEqual(m["attempted"], 11)
        self.assertEqual(m["accuracy"], 7/11)
        self.assertEqual(m["precision"], 3/5)
        self.assertEqual(m["recall"], 3/4)
        self.assertEqual(m["specificity"], 4/6)
        self.assertEqual(m["false_positive_rate"], 2/6)
        self.assertEqual(m["false_negative_rate"], 1/4)
        self.assertEqual(m["seconds"], 5.5)

    def test_threshold_inclusive_without_rounding(self):
        good, error = case(True, True), case(False, None)
        self.assertTrue(bench.passes(bench.metrics([good]*90 + [error]*10)))
        self.assertFalse(bench.passes(bench.metrics([good]*8999 + [error]*1001)))
        self.assertFalse(bench.passes(bench.metrics([])))
        self.assertIsNone(bench.metrics([error])["recall"])

    def test_manifest(self):
        names = [r["name"] for r in bench.recipes()]
        self.assertEqual(len(set(names)), 50)
        self.assertEqual(Counter(Path(n).suffix for n in names),
                         {".png": 10, ".jpeg": 10, ".wav": 10, ".mp3": 10, ".mp4": 10})

    @patch.object(bench, "recipes", return_value=[{"name": "test.png"}])
    @patch.object(bench, "source", return_value=b"clean")
    def test_failed_embed_and_false_positive_preserve_labels(self, source, recipes):
        system = Mock()
        system.detect.return_value = {"detected": True}
        system.embed.side_effect = ValueError("cannot embed")
        result = bench.run(system, Path("."), True)
        stats = result["primary"]["overall"]
        self.assertEqual(stats["attempted"], 2)
        self.assertEqual(stats["fp"], 1)
        self.assertEqual(stats["processing_errors"], 1)
        self.assertEqual(stats["accuracy"], 0)
        self.assertEqual(result["robustness"]["overall"]["processing_errors"], 1)
        self.assertFalse(result["ac04_pass"])

    @patch.object(bench, "recipes", return_value=[{"name": "test.png"}])
    @patch.object(bench, "source", side_effect=OSError("missing"))
    def test_missing_source_counts_both_cases(self, source, recipes):
        result = bench.run(Mock(), Path("."), False)
        self.assertEqual(result["primary"]["overall"]["processing_errors"], 2)
        self.assertNotIn("robustness", result)

    def test_detector_error_or_non_boolean_is_not_a_negative(self):
        system = Mock()
        system.detect.side_effect = [TimeoutError(), {"detected": "false"}]
        for expected in (True, False):
            row, _ = bench.attempt(system, "test.png", expected, lambda: b"file", "source")
            self.assertIsNone(row["detected"])
            self.assertIn("detect:", row["error"])
            self.assertEqual(bench.metrics([row])["accuracy"], 0)

    def test_http_round_trip_under_prefix(self):
        import httpx
        from fastapi import FastAPI
        from tempfile import TemporaryDirectory
        from system_service.api import create_app
        from testing.http_server import serve

        with TemporaryDirectory() as directory:
            root = Path(directory)
            app = FastAPI()
            app.mount("/pod/system", create_app(root / "test.sqlite3"))
            with serve(app) as url, httpx.Client(base_url=url + "/pod/system", trust_env=False) as client:
                system = bench.HttpSystem(client)
                recipe = next(r for r in bench.recipes() if r["name"].endswith(".png"))
                data = bench.source(recipe, root)
                name = recipe["name"]
                self.assertFalse(system.detect(data, name)["detected"])
                marked = system.embed(data, name, bench.PAYLOAD)
                self.assertTrue(system.detect(marked, name)["detected"])
