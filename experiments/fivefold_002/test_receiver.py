import json
import unittest

from fivefold_receiver import (
    CAPACITIES, STATES, donor_packet, operations, simulate, world,
    artifact_digest, Receiver, HOLD, verify_packet, checked_apply, F,
)


class FivefoldReceiverTests(unittest.TestCase):
    def test_transfer_matches_expected_wire_digest(self):
        for seed in ("broken-device", "lost-record", "new-recipient"):
            r = simulate(seed, admit_plan_only=True)
            self.assertEqual(r["disposition"], "SIMULATED_PLAN_ONLY")
            self.assertEqual(r["trace"], list(STATES))
            self.assertEqual(r["artifact_digest"], artifact_digest(seed, list(STATES)))
            self.assertFalse(r["public_operator_admission"])

    def test_default_hold_and_missing_permission(self):
        self.assertEqual(simulate("local")["disposition"], "HOLD_LOCAL_REVIEW")
        self.assertEqual(simulate("local", admit_plan_only=True, permission=False)["disposition"],
                         "HOLD_PRECONDITION")

    def test_omissions_do_not_complete(self):
        ops = operations()
        catalog = {op.id: op for op in ops.values()}
        for missing in CAPACITIES:
            current = world("local")
            for step in CAPACITIES:
                if step == missing:
                    continue
                try:
                    current = checked_apply(current, ops[step].id, ("local",), catalog)
                except ValueError:
                    break
            self.assertNotIn(F("restartable", "local"), current)

    def test_tampered_packet_and_no_local_admission(self):
        raw = donor_packet()
        with self.assertRaises(HOLD):
            verify_packet(raw.replace("FIVEFOLD_UNVERIFIED_A", "FORGED"))
        r = Receiver("LOCAL")
        ticket = r.offer(raw)
        with self.assertRaises(HOLD):
            r.simulate_admitted(ticket, world("local"), ("local",))
        self.assertNotIn("donor-sample", raw)

    def test_repeatable_and_distinct_artifacts(self):
        a = simulate("first", admit_plan_only=True)
        b = simulate("second", admit_plan_only=True)
        self.assertEqual(a, simulate("first", admit_plan_only=True))
        self.assertNotEqual(a["artifact_digest"], b["artifact_digest"])

    def test_seed_bounds(self):
        for bad in ("", "../escape", "x"*49, True):
            with self.assertRaises(ValueError):
                simulate(bad)


if __name__ == "__main__":
    unittest.main()
