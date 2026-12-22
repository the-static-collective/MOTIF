import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest import mock

import revisit
import trial


class RevisitTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "study.json"
        self.snapshot = {"kind": "epub", "id": sha256(trial.chapter_epub()).hexdigest(),
                         "sections": [{"label": "Section 1", "passages": [trial.EXCERPT]}]}

    @unittest.skipUnless(trial.runtime(), "Local Lua required")
    def test_two_passes_preserve_first_rule_and_reuse_same_edition(self):
        runner = trial.runtime()
        first = revisit.advance(self.path, self.snapshot, runner)
        old = json.loads(self.path.read_text())
        self.assertEqual(first["status"], "ADDED")
        self.assertEqual(len(old["rules"]), 1)
        second = revisit.advance(self.path, self.snapshot, runner)
        saved = json.loads(self.path.read_text())
        self.assertEqual(len(saved["rules"]), 2)
        self.assertEqual(saved["rules"][0], old["rules"][0])
        self.assertEqual(saved["rules"][0]["receipt"]["with_cartridge"]["passed"], 6)
        self.assertEqual(second["rule"]["receipt"]["with_cartridge"]["passed"], 6)
        self.assertEqual(second["rule"]["receipt"]["unit_step_control"]["passed"], 2)
        self.assertEqual(saved["source_book_id"], self.snapshot["id"])
        before = self.path.stat().st_mtime_ns
        self.assertEqual(revisit.advance(self.path, self.snapshot, runner)["status"], "NO_NEW_RULE")
        self.assertEqual(self.path.stat().st_mtime_ns, before)

    @unittest.skipUnless(trial.runtime(), "Local Lua required")
    def test_changed_source_and_tampered_receipt_stop_without_writing(self):
        runner = trial.runtime()
        revisit.advance(self.path, self.snapshot, runner)
        duplicate = dict(self.snapshot, id="f" * 64)
        original = self.path.read_bytes()
        with self.assertRaises(ValueError):
            revisit.advance(self.path, duplicate, runner)
        self.assertEqual(self.path.read_bytes(), original)
        tampered = json.loads(original)
        tampered["rules"][0]["receipt"]["with_cartridge"]["passed"] = 5
        self.path.write_text(json.dumps(tampered))
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            revisit.advance(self.path, self.snapshot, runner)
        self.assertEqual(self.path.read_bytes(), before)

    @unittest.skipUnless(trial.runtime(), "Local Lua required")
    def test_failed_second_rule_leaves_first_on_disk(self):
        runner = trial.runtime()
        revisit.advance(self.path, self.snapshot, runner)
        before = self.path.read_bytes()
        with mock.patch.object(revisit, "stride_receipt", return_value={}):
            with self.assertRaises(ValueError):
                revisit.advance(self.path, self.snapshot, runner)
        self.assertEqual(self.path.read_bytes(), before)

    def test_no_lua_does_not_record_unverified_knowledge(self):
        self.assertEqual(revisit.advance(self.path, self.snapshot, None)["status"], "READ_NOT_TESTED")
        self.assertFalse(self.path.exists())

    def test_stride_must_be_positive_integer_data(self):
        for step in [0, -2, True, "print(1)"]:
            with self.subTest(step=step), self.assertRaises(ValueError):
                revisit.stride_program([dict(revisit.stride_cases()[0], step=step)], True)
