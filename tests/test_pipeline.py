import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from pipeline import fingerprint, plan, verify
from pipeline.__main__ import load, main

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class PipelineTest(unittest.TestCase):
    def setUp(self):
        self.order = load(EXAMPLES / "order.json")
        self.evidence = load(EXAMPLES / "evidence.demo.json")
        self.bus = self.evidence["results"]["BUS"]

    def verify(self):
        return verify(self.order, self.evidence, EXAMPLES)

    def test_ambiguous_request_produces_questions_only(self):
        draft = plan(load(EXAMPLES / "lead.json"))
        self.assertEqual(draft["stage"], "clarify")
        self.assertIsNone(draft["estimate"])
        self.assertTrue(any("阈值" in action for action in draft["actions"]))

    def test_exact_cost_and_effort_limits_are_allowed(self):
        self.order.update(budget_cny=4020, available_hours=24)
        draft = plan(self.order)
        self.assertEqual(draft["stage"], "quote_review")
        self.assertEqual(draft["estimate"], {"hours": [14, 24], "cny": [2420, 4020]})

    def test_all_conflicts_reported(self):
        self.order.update(budget_cny=4019, available_hours=23, hardware="unavailable")
        draft = plan(self.order)
        self.assertEqual(draft["stage"], "renegotiate")
        self.assertEqual(len(draft["actions"]), 3)

    def test_bench_access_not_needed_for_host_only(self):
        self.order["hardware"] = "not_required"
        self.assertEqual(plan(self.order)["stage"], "renegotiate")
        self.order["acceptance"].pop()
        self.assertEqual(plan(self.order)["stage"], "quote_review")

    def test_incomplete_order_cannot_enter_verification(self):
        del self.order["scope"]
        with self.assertRaises(ValueError):
            self.verify()

    def test_invalid_numbers_rejected(self):
        for key, value in (("budget_cny", True), ("rate_cny_per_hour", 0),
                           ("expenses_cny", -1), ("available_hours", 3.5)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                plan(dict(self.order, **{key: value}))

    def test_reversed_estimate_rejected(self):
        self.order["tasks"][0]["high_h"] = 1
        with self.assertRaises(ValueError):
            plan(self.order)

    def test_duplicate_test_id_rejected(self):
        self.order["acceptance"][1]["id"] = "RX"
        with self.assertRaises(ValueError):
            plan(self.order)

    def test_demo_remains_distinguishable(self):
        self.assertEqual(self.verify()["stage"], "demo_review")
        self.evidence["kind"] = "submission"
        self.assertEqual(self.verify()["stage"], "delivery_review")

    def test_changed_contract_requires_review(self):
        self.order["acceptance"][0]["limit"] = 99
        with self.assertRaisesRegex(ValueError, "版本不匹配"):
            self.verify()

    def test_key_order_does_not_invalidate_evidence(self):
        reordered = dict(reversed(self.order.items()))
        self.assertEqual(fingerprint(reordered), fingerprint(self.order))

    def test_host_and_sil_cannot_replace_bench(self):
        for method in ("host", "sil"):
            self.bus["method"] = method
            self.assertEqual(self.verify()["stage"], "rework")

    def test_missing_results_and_unexpected_results(self):
        del self.evidence["results"]["BUS"]
        self.assertEqual(self.verify()["stage"], "rework")
        self.evidence["results"]["OTHER"] = self.bus
        with self.assertRaises(ValueError):
            self.verify()

    def test_bad_measurements_and_units(self):
        for value in (9999, 10001, True, float("nan"), float("inf"), "10000"):
            self.bus["value"] = value
            self.assertEqual(self.verify()["stage"], "rework")
        self.bus.update(value=10000, unit="次")
        self.assertEqual(self.verify()["stage"], "rework")

    def test_inclusive_thresholds(self):
        for op, good, bad in [(">=", 9999, 9998), ("<=", 9999, 10000)]:
            self.order["acceptance"][1].update(op=op, limit=9999)
            self.evidence["order_sha256"] = fingerprint(self.order)
            self.bus["value"] = good
            self.assertEqual(self.verify()["stage"], "demo_review")
            self.bus["value"] = bad
            self.assertEqual(self.verify()["stage"], "rework")

    def test_hash_mismatch(self):
        self.bus["sha256"] = "0" * 64
        self.assertEqual(self.verify()["stage"], "rework")

    def test_file_cannot_escape_evidence_directory(self):
        for path in ("../examples/logs/bus.txt", str(EXAMPLES / "logs/bus.txt"), "missing.txt"):
            self.bus["file"] = path
            self.assertEqual(self.verify()["stage"], "rework")

    def test_duplicate_json_keys_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "duplicate.json"
            path.write_text('{"id":"old","id":"new"}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "重复"):
                load(path)

    def test_cli_exit_codes(self):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(main(["plan", str(EXAMPLES / "order.json"), "--json"]), 0)
            self.assertEqual(main(["plan", str(EXAMPLES / "lead.json")]), 1)
            self.assertEqual(main(["verify", str(EXAMPLES / "order.json"),
                                   str(EXAMPLES / "evidence.demo.json")]), 0)
            self.assertEqual(main(["plan", str(EXAMPLES / "missing.json")]), 2)
