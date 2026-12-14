#!/usr/bin/env python3
"""Host-side repository hygiene, C source safety, link, and site-parity tests."""
from __future__ import annotations

import pathlib
import re
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent


class TestHostHygiene(unittest.TestCase):
    def test_no_unsafe_c_functions_and_balanced_clientinfo(self) -> None:
        c_files = (
            list((ROOT / "src").glob("*.c"))
            + list((ROOT / "clients").glob("*.c"))
            + list((ROOT / "template").glob("*.c"))
            + list((ROOT / "challenge" / "solution").glob("*.c"))
        )
        self.assertGreaterEqual(len(c_files), 6)
        unsafe = re.compile(r"\b(strcpy|strcat|sprintf|vsprintf|gets)\s*\(")
        for cf in c_files:
            txt = cf.read_text(encoding="utf-8")
            self.assertIsNone(unsafe.search(txt), f"Unsafe C call in {cf.name}")
            no_comments = re.sub(r"/\*.*?\*/|//.*", "", txt, flags=re.S)
            if "ConnectClientInfoExt(" in no_comments:
                self.assertIn("ClientInfoExtFree(", txt, f"Missing ClientInfoExtFree in {cf.name}")

    def test_secpol_files_use_valid_mount_point_syntax(self) -> None:
        pols = list((ROOT / "policies").glob("*.secpol")) + list((ROOT / "template").glob("*.secpol"))
        self.assertGreaterEqual(len(pols), 3)
        for p in pols:
            txt = p.read_text(encoding="utf-8")
            self.assertIn("mount_point ", txt, f"Missing mount_point in {p.name}")
            self.assertIn(";", txt, f"Missing semicolon in {p.name}")

    def test_site_build_matches_canonical_markdown(self) -> None:
        res = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "build_site.py"), "--check"],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_svgs_valid_xml_with_accessibility_tags(self) -> None:
        svgs = list((ROOT / "docs" / "assets").glob("*.svg"))
        self.assertGreaterEqual(len(svgs), 6)
        for s in svgs:
            tree = ET.fromstring(s.read_text(encoding="utf-8"))
            tags = {el.tag.split("}")[-1] for el in tree.iter()}
            self.assertIn("title", tags, f"Missing <title> in {s.name}")
            self.assertIn("desc", tags, f"Missing <desc> in {s.name}")

    def test_docs_no_external_cdns_and_relative_links_exist(self) -> None:
        for html_file in (ROOT / "docs").glob("*.html"):
            txt = html_file.read_text(encoding="utf-8")
            self.assertNotRegex(txt, r"https?://(cdn\.|fonts\.googleapis|fonts\.gstatic)")
            for m in re.finditer(r'(?:src|href)="([^"]+)"', txt):
                tgt = m.group(1)
                if tgt.startswith(("http://", "https://", "#")):
                    continue
                self.assertTrue((html_file.parent / tgt).exists(), f"Broken docs link {tgt} in {html_file.name}")

    def test_no_secrets_or_proprietary_binaries_in_repo(self) -> None:
        lic_re = re.compile(r"\b[A-Z0-9]{4}(?:-[A-Z0-9]{4}){4}\b")
        sec_re = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}")
        bad_ext = (".kev", ".ifs", ".raw", ".qcow2", ".vmdk", ".iso", ".pem", ".key", ".pfx")
        for p in ROOT.rglob("*"):
            if not p.is_file() or "build" in p.parts or ".git" in p.parts:
                continue
            self.assertFalse(p.name.endswith(bad_ext), f"Prohibited file: {p}")
            if p.suffix in (".c", ".h", ".md", ".py", ".sh", ".yml", ".html", ".svg", ".json", ".secpol", ".txt"):
                t = p.read_text(encoding="utf-8", errors="ignore")
                self.assertEqual(lic_re.findall(t), [], f"License key pattern in {p}")
                self.assertEqual(sec_re.findall(t), [], f"Secret pattern in {p}")

    def test_evidence_manifest_sha256_valid(self) -> None:
        import hashlib
        manifest = ROOT / "evidence" / "MANIFEST.sha256"
        self.assertTrue(manifest.exists())
        lines = [ln.strip() for ln in manifest.read_text(encoding="utf-8").splitlines() if ln.strip()]
        self.assertGreaterEqual(len(lines), 15)
        for ln in lines:
            expected_hash, rel_path = ln.split("  ", 1)
            target = ROOT / rel_path
            self.assertTrue(target.exists(), f"Missing manifest file: {rel_path}")
            actual_hash = hashlib.sha256(target.read_bytes()).hexdigest()
            self.assertEqual(actual_hash, expected_hash, f"Hash mismatch for {rel_path}")


if __name__ == "__main__":
    unittest.main()
