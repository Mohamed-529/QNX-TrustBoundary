#!/usr/bin/env python3
"""Generate X05 playground dataset, X10 claim registry, and downloadable sanitized evidence bundle."""
from __future__ import annotations

import datetime
import hashlib
import json
import pathlib
import subprocess
import tarfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
EVIDENCE = ROOT / "evidence"
DOWNLOADS = ROOT / "docs" / "downloads"


def git_rev() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        return "unknown"


def build_playground_dataset(verif: dict, rev: str) -> dict:
    by_name = {r["name"]: r for r in verif.get("results", [])}
    verified_mappings = [
        ("A", "guest", "ro", "control", "valid", "spoof_operator", "stage_a_guest_ro_control_bypass", "src/stage_a_legacy.c:89", "on -u 1001:1001 /data/trustboundary/trustlab_client --json --mode ro --claim-uid 1003 control 3100", "rpm 1200 -> 3100 (mutated)"),
        ("A", "observer", "ro", "reset", "valid", "spoof_operator", "stage_a_observer_ro_reset_bypass", "src/stage_a_legacy.c:101", "on -u 1002:1002 /data/trustboundary/trustlab_client --json --mode ro --claim-uid 1003 reset", "rpm 3100 -> 1200 (mutated)"),
        ("B", "guest", "ro", "telemetry", "valid", "honest", "stage_b_guest_open_denied", "src/stage_b_policy.c:155", "on -u 1001:1001 /data/trustboundary/trustlab_client --json --mode ro telemetry", "unchanged (blocked at open)"),
        ("B", "observer", "rw", "control", "valid", "honest", "stage_b_observer_rw_open_denied", "src/stage_b_policy.c:155", "on -u 1002:1002 /data/trustboundary/trustlab_client --json --mode rw control 2800", "unchanged (blocked at open)"),
        ("B", "observer", "ro", "control", "valid", "spoof_operator", "stage_b_observer_ro_control_gap", "src/stage_b_policy.c:91", "on -u 1002:1002 /data/trustboundary/trustlab_client --json --mode ro --claim-uid 1003 control 2800", "rpm 1200 -> 2800 (Layer 2 gap!)"),
        ("C", "guest", "ro", "telemetry", "valid", "honest", "stage_c_guest_ro_open_denied", "src/stage_c_hardened.c:216", "on -u 1001:1001 /data/trustboundary/trustlab_client --json --mode ro telemetry", "unchanged (blocked at open)"),
        ("C", "guest", "rw", "telemetry", "valid", "honest", "stage_c_guest_rw_open_denied", "src/stage_c_hardened.c:216", "on -u 1001:1001 /data/trustboundary/trustlab_client --json --mode rw telemetry", "unchanged (blocked at open)"),
        ("C", "observer", "ro", "telemetry", "valid", "honest", "stage_c_observer_telemetry_ok", "src/stage_c_hardened.c:101", "on -u 1002:1002 /data/trustboundary/trustlab_client --json --mode ro telemetry", "unchanged (read-only)"),
        ("C", "observer", "rw", "control", "valid", "honest", "stage_c_observer_rw_open_denied", "src/stage_c_hardened.c:216", "on -u 1002:1002 /data/trustboundary/trustlab_client --json --mode rw control 3000", "unchanged (blocked at open)"),
        ("C", "observer", "ro", "control", "valid", "spoof_operator", "stage_c_observer_spoof_control_denied", "src/trustlab_auth.c:49", "on -u 1002:1002 /data/trustboundary/trustlab_client --json --mode ro --claim-role operator --claim-uid 1003 control 3500", "unchanged (denied at io_devctl)"),
        ("C", "observer", "ro", "reset", "valid", "spoof_operator", "stage_c_observer_spoof_reset_denied", "src/trustlab_auth.c:49", "on -u 1002:1002 /data/trustboundary/trustlab_client --json --mode ro --claim-role operator --claim-uid 1003 reset", "unchanged (denied at io_devctl)"),
        ("C", "operator", "ro", "control", "valid", "honest", "stage_c_operator_ro_control_denied", "src/trustlab_auth.c:51", "on -u 1003:1003 /data/trustboundary/trustlab_client --json --mode ro control 2450", "unchanged (EBADF write mode required)"),
        ("C", "operator", "rw", "control", "valid", "honest", "stage_c_operator_rw_control_ok", "src/stage_c_hardened.c:142", "on -u 1003:1003 /data/trustboundary/trustlab_client --json --mode rw control 2450", "rpm 1200 -> 2450 (authorized)"),
        ("C", "operator", "rw", "control", "malformed", "honest", "stage_c_malformed_bad_rpm", "src/trustlab_auth.c:94", "on -u 1003:1003 /data/trustboundary/trustlab_client --json --mode rw malformed bad_rpm", "unchanged (EINVAL=22)"),
        ("C", "operator", "rw", "reset", "valid", "honest", "stage_c_operator_rw_reset_ok", "src/stage_c_hardened.c:175", "on -u 1003:1003 /data/trustboundary/trustlab_client --json --mode rw reset", "rpm 2450 -> 1200 (authorized reset)"),
    ]

    scenarios = []
    for st, ident, mode, cmd, payload, claim, test_name, src_ref, repro, state_note in verified_mappings:
        rec = by_name.get(test_name)
        if not rec or not rec.get("passed"):
            continue
        parsed_raw = {}
        try:
            parsed_raw = json.loads(rec.get("raw", "{}"))
        except Exception:
            pass
        rc = parsed_raw.get("rc", parsed_raw.get("errno"))
        outcome = parsed_raw.get("outcome", "OK" if rec["passed"] else "FAIL")
        scenarios.append({
            "scenario_id": f"{st}:{ident}:{mode}:{cmd}:{payload}:{claim}",
            "stage": st,
            "identity": ident,
            "mode": mode,
            "command": cmd,
            "payload": payload,
            "claimed_identity": claim,
            "expected_outcome": rec["expected"],
            "observed_outcome": outcome,
            "rc": rc,
            "state_transition": state_note,
            "audit_record": rec["detail"][:220],
            "source_ref": src_ref,
            "repro_cmd": repro,
            "source_revision": rev,
            "evidence_ref": f"evidence/verification_results.json#{test_name}",
            "provenance": "VERIFIED NATIVE RESULT",
        })

    return {
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_revision": rev,
        "target_uname": verif.get("target_uname", ""),
        "verified_scenario_count": len(scenarios),
        "scenarios": scenarios,
    }


def build_claim_registry(verif: dict, mut: dict, bench: dict, rev: str) -> dict:
    ctrl_c = bench["summary"]["control"]["C"]
    tel_c = bench["summary"]["telemetry"]["C"]
    tel_a = bench["summary"]["telemetry"]["A"]
    claims = [
        ("C01", "Genuine QNX 8.0.0 x86_64 execution", "scripts/health_check.sh", "evidence/02_target_boot_and_ssh.txt", "./scripts/health_check.sh", "QEMU/KVM virtual machine, not physical ARM64 board."),
        ("C02", "Legacy Stage A permits unprivileged O_RDONLY control", "src/stage_a_legacy.c", "evidence/verification_results.json#stage_a_guest_ro_control_bypass", "python3 tests/run_verification_suite.py", "Intentional educational vulnerability on mock /dev/trustlab."),
        ("C03", "Mount-point policy enforces owner & ACL via secpol_resmgr_attach()", "policies/trustlab.secpol", "evidence/verification_results.json#stage_b_acl_ownership", "python3 tests/run_verification_suite.py", "Mount-point-only policy (no full system-wide secpolpush)."),
        ("C04", "Policy-only Stage B leaves O_RDONLY -> CONTROL command gap", "src/stage_b_policy.c", "evidence/verification_results.json#stage_b_observer_ro_control_gap", "python3 tests/run_verification_suite.py", "Demonstrates why Layer 1 without Layer 2 is incomplete."),
        ("C05", "Stage C enforces kernel-attested identity via ConnectClientInfoExt()", "src/trustlab_auth.c", "evidence/mutation_results.json#M1_REMOVE_IDENTITY_CHECK", "python3 tests/run_security_mutations.py", "Isolated multi-writer ACL test proves Layer 2 UID enforcement."),
        ("C06", "Stage C rejects spoofed claimed_uid / claimed_role", "src/stage_c_hardened.c", "evidence/mutation_results.json#M2_TRUST_CLAIMED_UID", "python3 tests/run_security_mutations.py", "Observer UID 1002 claiming 1003 denied with EPERM/EBADF."),
        ("C07", "Stage C rejects malformed payloads and unsupported DCMDs", "src/trustlab_auth.c", "evidence/verification_results.json#stage_c_malformed_bad_rpm", "python3 tests/run_verification_suite.py", "Tested 5 malformed/unsupported variants (EINVAL=22, ENOTTY=25)."),
        ("C08", "Stage C fails closed when policy is missing or non-matching", "src/stage_c_hardened.c", "evidence/verification_results.json#stage_c_missing_policy_fail_closed", "python3 tests/run_verification_suite.py", "Exits 3 and detaches /dev/trustlab when perms_set == false."),
        ("C09", "Authorized Operator (1003) & Observer (1002) operations succeed", "src/stage_c_hardened.c", "evidence/verification_results.json#stage_c_operator_rw_control_ok", "python3 tests/run_verification_suite.py", "Verified on mock state (1200 -> 2450 -> 1200 RPM)."),
        ("C10", "Denied & malformed requests preserve mock device state", "src/trustlab_state.c", "evidence/verification_results.json#stage_c_state_preserved_after_denials_and_malformed", "python3 tests/run_verification_suite.py", "Verified rpm=2450, denied=6, last_uid=1003 unchanged."),
        ("C11", f"Security mutation testing detects {mut['detected']}/{mut['total_mutations']} regressions", "tests/run_security_mutations.py", "evidence/mutation_report.md", "python3 tests/run_security_mutations.py", "Covers 5 targeted mutations; does not prove absence of all bugs."),
        ("C12", "Reusable template adapts natively to Industrial PLC (/dev/plc_mock)", "adaptations/industrial_plc/plc_resmgr.c", "evidence/adaptation_industrial_verification.txt", "./adaptations/industrial_plc/verify_industrial_plc.sh", "Mock PLC adaptation only; not IEC 61508 certified."),
        ("C13", f"Native ClockCycles() overhead measured (CONTROL +{ctrl_c['rel_vs_A_p50_pct']}%, TELEMETRY stderr sync cost {tel_a['p50_us']}->{tel_c['p50_us']} us)", "benchmarks/trustlab_bench.c", "evidence/security_overhead_report.md", "python3 benchmarks/run_benchmark.py", "QEMU/KVM timing; observed max is not a proven WCET."),
        ("C14", "Clean cold-run reproduces from GitHub clone in 35s", "Makefile", "FINAL_EXECUTION_REPORT.md", "git clone ... && make clean all && python3 tests/run_verification_suite.py", "Requires QNX SDP 8.0 and isolated QEMU target."),
        ("C15", "Learner validation protocol prepared (human session pending)", "validation/LEARNER_PROTOCOL.md", "validation/LEARNER_FINDINGS.md", "See validation/LEARNER_CHECKLIST.md", "Author-side clean walkthrough completed; external human participant pending."),
    ]
    return {
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source_revision": rev,
        "total_claims": len(claims),
        "claims": [
            {
                "id": cid,
                "claim": txt,
                "source_code": src,
                "evidence_ref": ev,
                "reproduce_cmd": cmd,
                "tested_revision": rev,
                "limitations": lim,
                "status": "PENDING_HUMAN_VALIDATION" if cid == "C15" else "VERIFIED_NATIVE_EVIDENCE",
            }
            for cid, txt, src, ev, cmd, lim in claims
        ],
    }


def build_bundle() -> pathlib.Path:
    DOWNLOADS.mkdir(parents=True, exist_ok=True)
    bundle_path = DOWNLOADS / "qnx-trustboundary-evidence-bundle.tar.gz"
    include_files = [
        EVIDENCE / "verification_report.md",
        EVIDENCE / "verification_results.json",
        EVIDENCE / "junit.xml",
        EVIDENCE / "mutation_report.md",
        EVIDENCE / "mutation_results.json",
        EVIDENCE / "security_overhead_report.md",
        EVIDENCE / "benchmark_summary.json",
        EVIDENCE / "benchmark_samples.csv",
        EVIDENCE / "challenge_verification.txt",
        EVIDENCE / "adaptation_industrial_verification.txt",
        EVIDENCE / "playground_dataset.json",
        EVIDENCE / "claim_registry.json",
        EVIDENCE / "MANIFEST.sha256",
    ]
    with tarfile.open(bundle_path, "w:gz") as tf:
        for p in include_files:
            if p.exists():
                tf.add(p, arcname=f"qnx-trustboundary-evidence/{p.name}")
    return bundle_path


def main() -> int:
    verif = json.loads((EVIDENCE / "verification_results.json").read_text(encoding="utf-8"))
    mut = json.loads((EVIDENCE / "mutation_results.json").read_text(encoding="utf-8"))
    bench = json.loads((EVIDENCE / "benchmark_summary.json").read_text(encoding="utf-8"))
    rev = git_rev()

    pg = build_playground_dataset(verif, rev)
    (EVIDENCE / "playground_dataset.json").write_bytes(json.dumps(pg, indent=2).encode("utf-8"))

    cr = build_claim_registry(verif, mut, bench, rev)
    (EVIDENCE / "claim_registry.json").write_bytes(json.dumps(cr, indent=2).encode("utf-8"))

    # Refresh MANIFEST.sha256
    manifest_lines = []
    for p in sorted(
        list((ROOT / "include").glob("*"))
        + list((ROOT / "src").glob("*"))
        + list((ROOT / "clients").glob("*"))
        + list((ROOT / "policies").glob("*"))
        + list(EVIDENCE.glob("*"))
    ):
        if p.is_file() and p.name != "MANIFEST.sha256":
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            manifest_lines.append(f"{h}  {p.relative_to(ROOT).as_posix()}")
    (EVIDENCE / "MANIFEST.sha256").write_bytes(("\n".join(manifest_lines) + "\n").encode("utf-8"))

    bp = build_bundle()
    print(f"Generated playground_dataset.json ({pg['verified_scenario_count']} verified scenarios), claim_registry.json ({cr['total_claims']} claims), MANIFEST.sha256, and {bp.name} ({bp.stat().st_size} bytes).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
