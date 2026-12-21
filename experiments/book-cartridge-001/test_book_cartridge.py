import json
import unittest
from hashlib import sha256

from book_cartridge import HOLD, build, check_and_read, read_packet


def fp(text):
    return sha256(text.encode()).hexdigest()


class BookCartridgeTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = {"id": "a"*64, "kind": "pdf", "sections": [
            {"label":"Page 1","passages":["The morning keeper says the gate was locked."]},
            {"label":"Page 2","passages":["The afternoon account denies the gate was locked."]},
        ]}
        self.claims = [
            {"term":"The gate was locked","kind":"relationship","sign":"YES","source":{"section":0,"passage":0,"digest":fp(self.snapshot["sections"][0]["passages"][0])}},
            {"term":"The gate was locked","kind":"relationship","sign":"NO","source":{"section":1,"passage":0,"digest":fp(self.snapshot["sections"][1]["passages"][0])}},
        ]

    def test_real_motif_report_keeps_both_sides(self):
        packet = build(self.snapshot["id"], self.claims)
        self.assertNotIn("morning keeper", packet)
        record = check_and_read(packet,self.snapshot,"relationship","The gate was locked")
        self.assertEqual(record["four_value"],"BOTH")
        self.assertEqual(record["yes"][0]["label"],"Page 1")
        self.assertEqual(record["no"][0]["label"],"Page 2")
        self.assertFalse(record["real_world_authority"])
        self.assertEqual(check_and_read(packet,self.snapshot,"relationship","Mara opened it")["four_value"],"UNDETERMINED")

    def test_changed_snapshot_and_claims_hold(self):
        raw = build(self.snapshot["id"], self.claims)
        self.snapshot["sections"][1]["passages"][0] = "Different words."
        with self.assertRaises(HOLD):
            check_and_read(raw,self.snapshot,"relationship","The gate was locked")
        packet = json.loads(raw)
        packet["claims"][0]["sign"] = "YES" if packet["claims"][0]["sign"] == "NO" else "NO"
        with self.assertRaises(HOLD):
            read_packet(json.dumps(packet))

    def test_limits_and_no_authority_fields(self):
        self.claims[0]["execute"] = True
        with self.assertRaises(HOLD):
            build(self.snapshot["id"],self.claims)


if __name__ == "__main__":
    unittest.main()
