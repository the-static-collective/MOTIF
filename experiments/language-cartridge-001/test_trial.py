import copy
from hashlib import sha256
import unittest
from unittest import mock

import trial


class TrialTests(unittest.TestCase):
    def snapshot(self):
        return {"kind": "epub", "id": sha256(trial.chapter_epub()).hexdigest(),
                "sections": [{"label": "Section 1", "passages": [trial.EXCERPT]}]}

    def test_wrong_edition_or_changed_excerpt_stops_review(self):
        snap = self.snapshot()
        snap["id"] = "a" * 64
        with self.assertRaises(ValueError):
            trial.reviewed_packet(snap)
        snap = self.snapshot()
        snap["sections"][0]["passages"][0] += " altered"
        with self.assertRaises(ValueError):
            trial.reviewed_packet(snap)

    def test_conflict_does_not_enable_target(self):
        snap = self.snapshot()
        packet = trial.native.read_packet(trial.reviewed_packet(snap))
        opposition = copy.deepcopy(packet["claims"][0])
        opposition["sign"] = "NO"
        raw = trial.native.build(snap["id"], packet["claims"] + [opposition])
        receipt = trial.evaluate(snap, raw, trial.runtime())
        self.assertEqual(receipt["book_verdict"], "BOTH")
        self.assertEqual(receipt["with_cartridge"]["status"], "ABSTAINED")

    def test_no_runtime_preserves_read_not_tested(self):
        snap = self.snapshot()
        receipt = trial.evaluate(snap, trial.reviewed_packet(snap), None)
        self.assertEqual(receipt["book_verdict"], "SUPPORTED")
        self.assertEqual(receipt["runtime"]["status"], "READ_NOT_TESTED")
        self.assertEqual(receipt["with_cartridge"]["status"], "NOT_RUN")

    @unittest.skipUnless(trial.runtime(), "Install Lua 5.3/5.4 or texlua to run the trial")
    def test_failed_runtime_probes_do_not_enable_target(self):
        snap = self.snapshot()
        with mock.patch.object(trial, "run", return_value=[99, 99, 99]):
            receipt = trial.evaluate(snap, trial.reviewed_packet(snap), trial.runtime())
        self.assertEqual(receipt["runtime"]["status"], "MISMATCH")
        self.assertEqual(receipt["with_cartridge"]["status"], "ABSTAINED")

    @unittest.skipUnless(trial.runtime(), "Install Lua 5.3/5.4 or texlua to run the trial")
    def test_held_out_results_with_real_lua(self):
        snap = self.snapshot()
        receipt = trial.evaluate(snap, trial.reviewed_packet(snap), trial.runtime())
        self.assertEqual(receipt["no_cartridge"]["status"], "ABSTAINED")
        self.assertEqual(receipt["runtime"]["observed"], [1, 0, 3])
        self.assertEqual(receipt["with_cartridge"]["passed"], 6)
        self.assertEqual(receipt["exclusive_stop_control"]["passed"], 3)

    def test_data_cannot_become_lua_syntax(self):
        cases = trial.tasks()
        cases[0]["rows"][0] = "os.execute('anything')"
        with self.assertRaises(ValueError):
            trial.program(cases, True)
