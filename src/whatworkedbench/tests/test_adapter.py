"""Set WHATWORKEDBENCH_ARCHIVE to the pinned tar.gz for integration tests."""

import io
import json
import os
import runpy
import sys
import tempfile
import unittest
from http.client import IncompleteRead
from pathlib import Path
from unittest.mock import patch

from whatworkedbench.adapter import WhatWorkedBenchAdapter, budget_for, download_archive

ARCHIVE = os.environ.get("WHATWORKEDBENCH_ARCHIVE")


class GenerationTests(unittest.TestCase):
    def test_budget(self):
        for dim, family, expected in [
            (4, "classification", 8),
            (6, "classification", 20),
            (6, "beat_detection", 32),
            (6, "graph_link_prediction", 32),
        ]:
            self.assertEqual(
                budget_for({"dimensions": dim, "family": family}), expected
            )

    def test_retry_interrupted_download(self):
        responses = [IncompleteRead(b"truncated"), io.BytesIO(b"complete")]
        with (
            patch("whatworkedbench.adapter.urlopen", side_effect=responses),
            patch("time.sleep"),
        ):
            self.assertEqual(download_archive(), b"complete")

    def test_rejects_unpinned_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / "untrusted.tar.gz"
            archive.write_bytes(b"test")
            with self.assertRaisesRegex(ValueError, "checksum"):
                WhatWorkedBenchAdapter(Path(tmp), archive=archive).run()


@unittest.skipUnless(ARCHIVE, "requires WHATWORKEDBENCH_ARCHIVE")
class EpisodeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.root = Path(tmp.name)
        WhatWorkedBenchAdapter(cls.root, archive=Path(ARCHIVE), split="parity").run()
        cls.broker = cls.root / "spambase/environment/broker"
        with (
            patch.object(sys, "path", [str(cls.broker), *sys.path]),
            patch.dict(sys.modules),
        ):
            cls.Session = runpy.run_path(str(cls.broker / "server.py"))["Session"]

    def setUp(self):
        self.session = self.Session(
            self.root / self._testMethodName, self.broker / "reference.json", 8
        )
        self.action = self.session.dispatch

    def test_parity_set(self):
        for name, budget in [
            ("spambase", 8),
            ("scifact-d6", 20),
            ("graph-lesmis-d6", 32),
        ]:
            env = self.root / name / "environment"
            self.assertEqual(int((env / "broker/budget").read_text()), budget)
            self.assertIn("broker/", (env / ".dockerignore").read_text().splitlines())
            self.assertNotIn("truth", json.loads((env / "public.json").read_text()))

    def test_atomic_measurement_budget(self):
        start = self.action("status")
        self.assertEqual(set(start["observations"]), {"0000", "1111"})
        self.assertEqual(
            self.action("observe", ["0000", "0001", "0001"])["credits_remaining"], 7
        )
        with self.assertRaises(ValueError):
            self.action("observe", [f"{i:04b}" for i in range(2, 10)])
        self.assertEqual(self.action("status")["credits_remaining"], 7)
        self.assertEqual(self.action("score"), {"submitted": False})

    def test_calculation_limit(self):
        for _ in range(20):
            self.action("calculate")
        with self.assertRaises(ValueError):
            self.action("calculate")

    def test_sealed_submission(self):
        with self.assertRaises(ValueError):
            self.action("submit", {"0000": 0})
        self.action("submit", {f"{i:04b}": 0 for i in range(16)})
        result = self.action("score")["metrics"]
        self.assertNotIn("prediction_table", result)
        self.assertLess(result["effect_recovery"], 1)
        for action in ["submit", "observe", "calculate"]:
            with self.assertRaises(ValueError):
                self.action(action)
