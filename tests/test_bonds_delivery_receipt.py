import unittest

from scripts.bonds.delivery_receipt import EXPECTED_PHOTOS, build_receipt


RUN_ID = "9001"
REPOSITORY = "dobsilva08/bonds-reports"
DATE = "2026-12-11"


def photo(key, message_id, run_id=RUN_ID):
    return {
        "method": "sendPhoto",
        "report_key": key,
        "message_id": message_id,
        "run_id": run_id,
        "repository": REPOSITORY,
        "date_brt": DATE,
    }


def executive(message_id, run_id=RUN_ID):
    return {
        "method": "sendMessage",
        "report_key": "executive",
        "message_id": message_id,
        "run_id": run_id,
        "repository": REPOSITORY,
        "date_brt": DATE,
    }


class BondsReceiptTests(unittest.TestCase):
    def test_six_photos_and_executive_with_ids_are_delivered(self):
        records = [photo(name, i + 100) for i, name in enumerate(EXPECTED_PHOTOS)]
        records.append(executive(200))
        receipt = build_receipt(records, RUN_ID, REPOSITORY, DATE)
        self.assertEqual(receipt["status"], "DELIVERED")
        self.assertEqual(receipt["delivered_components"], 7)
        self.assertEqual(len(receipt["photo_message_ids"]), 6)
        self.assertEqual(receipt["executive_message_ids"], [200])
        self.assertEqual(receipt["missing_components"], [])

    def test_missing_message_id_does_not_count_as_delivered(self):
        records = [photo(name, i + 100) for i, name in enumerate(EXPECTED_PHOTOS)]
        records.append(executive(None))
        receipt = build_receipt(records, RUN_ID, REPOSITORY, DATE)
        self.assertEqual(receipt["status"], "PARTIAL")
        self.assertEqual(receipt["delivered_components"], 6)
        self.assertIn("executive", receipt["missing_components"])

    def test_preflight_and_unknown_photo_keys_are_not_counted(self):
        records = [
            {"method": "sendMessage", "report_key": "preflight", "message_id": 50,
             "run_id": RUN_ID, "repository": REPOSITORY, "date_brt": DATE},
            photo("not-a-report.png", 51),
        ]
        receipt = build_receipt(records, RUN_ID, REPOSITORY, DATE)
        self.assertEqual(receipt["status"], "FAILED")
        self.assertEqual(receipt["delivered_components"], 0)

    def test_duplicate_photo_does_not_inflate_component_count(self):
        records = [photo(EXPECTED_PHOTOS[0], 100), photo(EXPECTED_PHOTOS[0], 101), executive(200)]
        receipt = build_receipt(records, RUN_ID, REPOSITORY, DATE)
        self.assertEqual(receipt["delivered_components"], 2)
        self.assertEqual(len(receipt["photo_message_ids"]), 1)
        self.assertEqual(receipt["status"], "PARTIAL")

    def test_other_run_records_are_ignored(self):
        records = [photo(name, i + 100, run_id="old-run") for i, name in enumerate(EXPECTED_PHOTOS)]
        records.append(executive(200, run_id="old-run"))
        receipt = build_receipt(records, RUN_ID, REPOSITORY, DATE)
        self.assertEqual(receipt["status"], "FAILED")
        self.assertEqual(receipt["delivery_evidence"], [])


if __name__ == "__main__":
    unittest.main()
