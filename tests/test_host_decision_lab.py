#!/usr/bin/env python3
"""Host tests verifying X05 playground dataset consistency, X10 claim registry, and sanitized bundle."""
from __future__ import annotations

import json
import pathlib
import tarfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "evidence"


class TestDecisionLabAndClaims(unittest.TestCase):
    def test_playground_verified_scenarios_match_native_results(self) -> None:
        verif = json.loads((EVIDENCE / "verification_results.json").read_text(encoding="utf-8"))
        pg = json.loads((EVIDENCE / "playground_dataset.json").read_text(encoding="utf-8"))
        passed_names = {r["name"] for r in verif["results"] if r["passed"]}
        self.assertGreaterEqual(len(pg["scenarios"]), 12)
        for s in pg["scenarios"]:
            self.assertEqual(s["provenance"], "VERIFIED NATIVE RESULT")
            test_name = s["evidence_ref"].split("#", 1)[1]
            self.assertIn(test_name, passed_names, f"Scenario {s['scenario_id']} references unpassed test {test_name}")

    def test_claim_registry_links_resolve(self) -> None:
        cr = json.loads((EVIDENCE / "claim_registry.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(cr["total_claims"], 15)
        for c in cr["claims"]:
            src = ROOT / c["source_code"]
            self.assertTrue(src.exists(), f"Missing claim source: {c['source_code']}")
            ev_path = ROOT / c["evidence_ref"].split("#", 1)[0]
            if c["id"] != "C15":
                self.assertTrue(ev_path.exists(), f"Missing claim evidence: {ev_path}")

    def test_sanitized_bundle_excludes_prohibited_files(self) -> None:
        bundle = ROOT / "docs" / "downloads" / "qnx-trustboundary-evidence-bundle.tar.gz"
        self.assertTrue(bundle.exists())
        with tarfile.open(bundle, "r:gz") as tf:
            names = tf.getnames()
            self.assertGreaterEqual(len(names), 10)
            for n in names:
                self.assertFalse(n.endswith((".key", ".pem", ".qcow2", ".raw", ".bin", ".kev")))


if __name__ == "__main__":
    unittest.main()
