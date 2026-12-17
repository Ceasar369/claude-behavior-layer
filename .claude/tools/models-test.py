#!/usr/bin/env python3
"""Check lib/models.py's catalog: the served one laid over the binary's, and a binary read once."""

import json
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, ".claude", "lib"))
import accounts  # noqa: E402
import models  # noqa: E402


class Catalog(unittest.TestCase):
    """A Claude Code binary whose catalog cannot be read, beside an older kept catalog, and one account folder."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.binary = os.path.join(self.dir, "claude-new")
        with open(self.binary, "wb") as f:
            f.write(b"no catalog in here" * 1000)
        self.file = os.path.join(self.dir, "catalog.json")
        with open(self.file, "w") as f:
            json.dump({"binary": os.path.join(self.dir, "claude-old"),
                       "models": [{"id": "claude-opus-5-5", "family": "opus", "name": "Opus 5.5", "window": 1_000_000},
                                  {"id": "claude-3-7-sonnet-20250219", "family": "sonnet", "name": "Sonnet 3.7",
                                   "window": 200_000}],
                       "latest": {"opus": "claude-opus-5-5", "sonnet": "claude-3-7-sonnet-20250219"}}, f)
        self.account = os.path.join(self.dir, "account")
        os.makedirs(os.path.join(self.account, "cache", "model-catalog"))
        models.KEPT.clear()
        self.addCleanup(models.KEPT.clear)
        for patch in (mock.patch.object(models, "FILE", self.file), mock.patch.object(models, "LOOK", 0),
                      mock.patch.object(models, "binary", return_value=self.binary),
                      mock.patch.object(accounts, "FOLDERS", (self.account,))):
            patch.start()
            self.addCleanup(patch.stop)

    def serve(self, models_: list, latest: dict) -> None:
        """The account's served catalog, as Claude Code keeps it."""
        path = os.path.join(self.account, "cache", "model-catalog", "org-1-cc.json")
        with open(path, "w") as f:
            json.dump({"version": 2, "catalog": {"surface": "cc", "config": {
                "id": "cc", "models": models_,
                "provider_alias_targets": {k: {"default": v} for k, v in latest.items()}}}}, f)

    # Guards: 1100's draws taking seconds, since each lookup read the 307 MB binary again
    def test_binary_read_once(self):
        with mock.patch.object(models, "parse", wraps=models.parse) as parsed:
            for _ in range(3):
                self.assertEqual(models.name("claude-opus-5-5"), "Opus 5.5")
            models.KEPT.clear()
            self.assertEqual(models.name("claude-opus-5-5"), "Opus 5.5")
            self.assertEqual(parsed.call_count, 1)

    # Guards: launches kept on an old model, since 2.1.339's binary holds no catalog as text
    def test_served_first(self):
        self.serve([{"id": "claude-opus-5-6", "name": "Opus 5.6", "short_name": "Opus",
                     "runtime": {"max_input_tokens": 2_000_000}}], {"opus": "claude-opus-5-6"})
        self.assertEqual(models.newest("opus"), "claude-opus-5-6")
        self.assertEqual(models.newest("claude-opus-5-5"), "claude-opus-5-6")
        self.assertEqual(models.name("claude-opus-5-6"), "Opus 5.6")
        self.assertEqual(models.window("claude-opus-5-6"), 2_000_000)
        self.assertEqual(models.name("claude-3-7-sonnet-20250219"), "Sonnet 3.7")
        self.assertEqual(dict(models.families())["sonnet"], "claude-3-7-sonnet-20250219")


if __name__ == "__main__":
    unittest.main()
