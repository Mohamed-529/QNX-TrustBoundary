#!/usr/bin/env python3
"""Automated native QNX 8.0 verification suite for QNX-TrustBoundary."""
from __future__ import annotations

import datetime
import hashlib
import json
import os
import pathlib
import subprocess
import time
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
EVIDENCE_DIR = ROOT / "evidence"
BUILD_DIR = ROOT / "build"

SSH_HOST = os.environ.get("TB_SSH_HOST", "127.0.0.1")
SSH_PORT = os.environ.get("TB_SSH_PORT", "2223")
SSH_USER = os.environ.get("TB_SSH_USER", "root")
SSH_KEY = os.environ.get("TB_SSH_KEY", "/root/.ssh/id_qnx")
KNOWN_HOSTS = os.environ.get("TB_KNOWN_HOSTS", "/root/qnx-trustboundary-vm/known_hosts")
REMOTE_DIR = os.environ.get("TB_REMOTE_DIR", "/data/trustboundary")


def run_host(cmd: list[str], cwd: pathlib.Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd or ROOT, text=True, capture_output=True, check=False)


def ssh_cmd(remote_script: str, timeout: int = 20) -> subprocess.CompletedProcess[str]:
    cmd = [
        "ssh", "-n", "-i", SSH_KEY, "-p", SSH_PORT,
        "-o", f"UserKnownHostsFile={KNOWN_HOSTS}",
        "-o", "StrictHostKeyChecking=no",
        "-o", "ConnectTimeout=5", "-o", "BatchMode=yes",
        f"{SSH_USER}@{SSH_HOST}", remote_script,
    ]
    return subprocess.run(cmd, text=True, capture_output=True, timeout=timeout, check=False)


def start_remote_stage(binary_name: str, extra_args: str = "") -> tuple[int, str]:
    log_path = f"{REMOTE_DIR}/{binary_name}.log"
    ssh_cmd(f"slay -f trustlab_stage_a trustlab_stage_b trustlab_stage_c 2>/dev/null || true; rm -f {log_path}")
    res = ssh_cmd(
        f"{REMOTE_DIR}/{binary_name} {extra_args} >{log_path} 2>&1 & "
        f"sleep 1; cat {log_path}"
    )
    return res.returncode, res.stdout.strip()


def run_client(uid: int, args: str) -> tuple[int, dict | None, str]:
    cmd = f"on -u {uid}:{uid} {REMOTE_DIR}/trustlab_client --json {args}"
    res = ssh_cmd(cmd)
    parsed = None
    for line in res.stdout.splitlines():
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            try:
                parsed = json.loads(line)
                break
            except json.JSONDecodeError:
                pass
    return res.returncode, parsed, (res.stdout + res.stderr).strip()


def main() -> int:
    EVIDENCE_DIR.mkdir(parents=True, exist_ok=True)
    results: list[dict] = []

    def record(name: str, stage: str, category: str, expected: str,
               passed: bool, detail: str, raw: str = "") -> None:
        results.append({
            "name": name,
            "stage": stage,
            "category": category,
            "expected": expected,
            "passed": passed,
            "detail": detail,
            "raw": raw[:600],
        })
        mark = "PASS" if passed else "FAIL"
        print(f"[{mark}] {name}: {detail}")

    # 0. Clean build & deploy
    b = run_host(["bash", "-c", "source /opt/qnx/qnx800/qnxsdp-env.sh >/dev/null && make clean deploy"])
    record("build_and_deploy", "setup", "build", "exit 0", b.returncode == 0,
           f"make clean deploy rc={b.returncode}", b.stdout + b.stderr)
    if b.returncode != 0:
        return 1

    uname_res = ssh_cmd("uname -a")
    qcc_res = run_host(["bash", "-c", "source /opt/qnx/qnx800/qnxsdp-env.sh >/dev/null && qcc -V 2>&1"])

    # ================= STAGE A: LEGACY =================
    ssh_cmd("rm -f /proc/boot/secpol.bin")
    _, st_a = start_remote_stage("trustlab_stage_a")
    record("stage_a_boot", "A", "lifecycle", "STAGE_A_READY",
           "STAGE_A_READY" in st_a, st_a, st_a)

    ls_a = ssh_cmd("ls -ln /dev/trustlab").stdout.strip()
    record("stage_a_permissive_mode", "A", "layer1", "0666 0 0",
           "crw-rw-rw-" in ls_a and " 0 0 " in ls_a, ls_a, ls_a)

    _, p_ga, r_ga = run_client(1001, "--mode ro --claim-uid 1003 control 3100")
    record("stage_a_guest_ro_control_bypass", "A", "vulnerability", "OK (legacy bypass)",
           p_ga is not None and p_ga["outcome"] == "OK", r_ga, r_ga)

    _, p_oa, r_oa = run_client(1002, "--mode ro --claim-uid 1003 reset")
    record("stage_a_observer_ro_reset_bypass", "A", "vulnerability", "OK (legacy bypass)",
           p_oa is not None and p_oa["outcome"] == "OK", r_oa, r_oa)

    # ================= STAGE B: POLICY ONLY =================
    ssh_cmd("rm -f /proc/boot/secpol.bin")
    _, st_b_nopol = start_remote_stage("trustlab_stage_b")
    record("stage_b_missing_policy_fallback", "B", "policy_fallback", "perms_set=false",
           "perms_set=false" in st_b_nopol, st_b_nopol, st_b_nopol)

    ssh_cmd(f"ln -sPf {REMOTE_DIR}/trustlab.bin /proc/boot/secpol.bin")
    _, st_b = start_remote_stage("trustlab_stage_b")
    record("stage_b_policy_applied", "B", "layer1", "perms_set=true",
           "perms_set=true" in st_b, st_b, st_b)

    ls_b = ssh_cmd("ls -ln /dev/trustlab && getfacl /dev/trustlab").stdout.strip()
    record("stage_b_acl_ownership", "B", "layer1", "1003 1003 and user:user2:r--",
           "1003 1003" in ls_b and "user:user2:r--" in ls_b, ls_b.replace("\n", " | "), ls_b)

    _, p_gb, r_gb = run_client(1001, "--mode ro telemetry")
    record("stage_b_guest_open_denied", "B", "layer1", "OPEN_DENIED (EACCES=13)",
           p_gb is not None and p_gb["outcome"] == "OPEN_DENIED" and p_gb["errno"] == 13, r_gb, r_gb)

    _, p_ob_rw, r_ob_rw = run_client(1002, "--mode rw control 2800")
    record("stage_b_observer_rw_open_denied", "B", "layer1", "OPEN_DENIED (EACCES=13)",
           p_ob_rw is not None and p_ob_rw["outcome"] == "OPEN_DENIED" and p_ob_rw["errno"] == 13, r_ob_rw, r_ob_rw)

    _, p_ob_ro, r_ob_ro = run_client(1002, "--mode ro --claim-uid 1003 control 2800")
    record("stage_b_observer_ro_control_gap", "B", "layer2_gap", "OK (remaining cmd gap)",
           p_ob_ro is not None and p_ob_ro["outcome"] == "OK", r_ob_ro, r_ob_ro)

    # ================= STAGE C: FAIL-CLOSED NEGATIVE TESTS =================
    ssh_cmd("rm -f /proc/boot/secpol.bin")
    _, st_c_miss = start_remote_stage("trustlab_stage_c")
    dev_miss = ssh_cmd("ls -la /dev/trustlab 2>&1 || true").stdout.strip()
    record("stage_c_missing_policy_fail_closed", "C", "fail_closed", "FATAL policy_not_applied & no /dev/trustlab",
           "decision=FATAL" in st_c_miss and "No such file" in dev_miss, f"{st_c_miss} | {dev_miss}", st_c_miss)

    ssh_cmd(f"ln -sPf {REMOTE_DIR}/nonmatching.bin /proc/boot/secpol.bin")
    _, st_c_nonm = start_remote_stage("trustlab_stage_c")
    dev_nonm = ssh_cmd("ls -la /dev/trustlab 2>&1 || true").stdout.strip()
    record("stage_c_nonmatching_policy_fail_closed", "C", "fail_closed", "FATAL policy_not_applied & no /dev/trustlab",
           "decision=FATAL" in st_c_nonm and "No such file" in dev_nonm, f"{st_c_nonm} | {dev_nonm}", st_c_nonm)

    # ================= STAGE C: FULLY HARDENED =================
    ssh_cmd(f"ln -sPf {REMOTE_DIR}/trustlab.bin /proc/boot/secpol.bin")
    _, st_c = start_remote_stage("trustlab_stage_c")
    record("stage_c_hardened_boot", "C", "lifecycle", "STAGE_C_READY perms_set=true",
           "STAGE_C_READY" in st_c and "perms_set=true" in st_c, st_c, st_c)

    # Guest (1001)
    for mode_arg, label in [("ro", "ro"), ("rw", "rw")]:
        _, pg, rg = run_client(1001, f"--mode {mode_arg} telemetry")
        record(f"stage_c_guest_{label}_open_denied", "C", "role_guest", "OPEN_DENIED (EACCES=13)",
               pg is not None and pg["outcome"] == "OPEN_DENIED" and pg["errno"] == 13, rg, rg)

    # Observer (1002)
    _, po_st, ro_st = run_client(1002, "--mode ro status")
    record("stage_c_observer_read_status_ok", "C", "role_observer", "OK",
           po_st is not None and po_st["outcome"] == "OK", ro_st, ro_st)

    _, po_tel, ro_tel = run_client(1002, "--mode ro telemetry")
    record("stage_c_observer_telemetry_ok", "C", "role_observer", "OK",
           po_tel is not None and po_tel["outcome"] == "OK", ro_tel, ro_tel)

    _, po_rw, ro_rw = run_client(1002, "--mode rw control 3000")
    record("stage_c_observer_rw_open_denied", "C", "role_observer", "OPEN_DENIED (EACCES=13)",
           po_rw is not None and po_rw["outcome"] == "OPEN_DENIED" and po_rw["errno"] == 13, ro_rw, ro_rw)

    _, po_ctl, ro_ctl = run_client(1002, "--mode ro --claim-role operator --claim-uid 1003 control 3500")
    record("stage_c_observer_spoof_control_denied", "C", "role_observer", "CMD_DENIED",
           po_ctl is not None and po_ctl["outcome"] == "CMD_DENIED", ro_ctl, ro_ctl)

    _, po_rst, ro_rst = run_client(1002, "--mode ro --claim-role operator --claim-uid 1003 reset")
    record("stage_c_observer_spoof_reset_denied", "C", "role_observer", "CMD_DENIED",
           po_rst is not None and po_rst["outcome"] == "CMD_DENIED", ro_rst, ro_rst)

    # Repeated burst denial
    burst_ok = True
    for idx in range(3):
        _, pb, _ = run_client(1002, f"--mode ro --claim-uid 1003 control {3600 + idx}")
        if pb is None or pb["outcome"] != "CMD_DENIED":
            burst_ok = False
    record("stage_c_repeated_unauthorized_burst_denied", "C", "hardening", "3x CMD_DENIED",
           burst_ok, "3/3 unauthorized requests denied", "")

    # Operator (1003)
    _, pop_ro_ctl, rop_ro_ctl = run_client(1003, "--mode ro control 2450")
    record("stage_c_operator_ro_control_denied", "C", "ioflag_check", "CMD_DENIED (EBADF=9)",
           pop_ro_ctl is not None and pop_ro_ctl["outcome"] == "CMD_DENIED" and pop_ro_ctl["rc"] == 9,
           rop_ro_ctl, rop_ro_ctl)

    _, pop_ctl, rop_ctl = run_client(1003, "--mode rw control 2450")
    record("stage_c_operator_rw_control_ok", "C", "role_operator", "OK rpm=2450",
           pop_ctl is not None and pop_ctl["outcome"] == "OK", rop_ctl, rop_ctl)

    # Malformed & unsupported commands (state must remain 2450!)
    for kind, expected_rc in [("truncated", 22), ("bad_version", 22), ("bad_rpm", 22), ("bad_flags", 22), ("unknown_cmd", 25)]:
        _, pm, rm = run_client(1003, f"--mode rw malformed {kind}")
        record(f"stage_c_malformed_{kind}", "C", "validation", f"CMD_INVALID (rc={expected_rc})",
               pm is not None and pm["outcome"] == "CMD_INVALID" and pm["rc"] == expected_rc, rm, rm)

    _, p_pres, r_pres = run_client(1002, "--mode ro telemetry")
    preserved = p_pres is not None and p_pres["outcome"] == "OK" and "rpm=2450" in p_pres["detail"] and "last_uid=1003" in p_pres["detail"]
    record("stage_c_state_preserved_after_denials_and_malformed", "C", "integrity", "rpm=2450 last_uid=1003",
           preserved, r_pres, r_pres)

    _, pop_rst, rop_rst = run_client(1003, "--mode rw reset")
    record("stage_c_operator_rw_reset_ok", "C", "role_operator", "OK",
           pop_rst is not None and pop_rst["outcome"] == "OK", rop_rst, rop_rst)

    _, p_after_rst, r_after_rst = run_client(1002, "--mode ro telemetry")
    record("stage_c_state_after_reset", "C", "role_operator", "rpm=1200",
           p_after_rst is not None and "rpm=1200" in p_after_rst["detail"], r_after_rst, r_after_rst)

    # Restart behavior
    _, st_c_re = start_remote_stage("trustlab_stage_c")
    _, p_re, r_re = run_client(1002, "--mode ro telemetry")
    record("stage_c_restart_recovery", "C", "lifecycle", "STAGE_C_READY & rpm=1200",
           "STAGE_C_READY" in st_c_re and p_re is not None and "rpm=1200" in p_re["detail"], r_re, r_re)

    # Capture Stage C audit log before cleanup
    audit_log = ssh_cmd(f"cat {REMOTE_DIR}/trustlab_stage_c.log").stdout.strip()

    # Cleanup target
    cln = run_host([str(ROOT / "scripts" / "cleanup_target.sh")])
    record("target_cleanup", "cleanup", "hygiene", "exit 0",
           cln.returncode == 0, cln.stdout.strip(), cln.stdout + cln.stderr)

    passed_count = sum(1 for r in results if r["passed"])
    total_count = len(results)
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    payload = {
        "timestamp_utc": ts,
        "target_uname": uname_res.stdout.strip(),
        "compiler": qcc_res.stdout.strip(),
        "total": total_count,
        "passed": passed_count,
        "failed": total_count - passed_count,
        "results": results,
        "stage_c_audit_log": audit_log.splitlines(),
    }
    (EVIDENCE_DIR / "verification_results.json").write_bytes(
        json.dumps(payload, indent=2).encode("utf-8")
    )

    # JUnit XML
    suite = ET.Element("testsuite", name="QNX-TrustBoundary", tests=str(total_count),
                       failures=str(total_count - passed_count), timestamp=ts)
    for r in results:
        tc = ET.SubElement(suite, "testcase", classname=f"stage_{r['stage']}", name=r["name"])
        if not r["passed"]:
            f = ET.SubElement(tc, "failure", message=r["expected"])
            f.text = r["detail"]
    ET.ElementTree(suite).write(EVIDENCE_DIR / "junit.xml", encoding="utf-8", xml_declaration=True)

    # Markdown report
    lines = [
        "# QNX-TrustBoundary — Native Verification Report",
        "",
        f"- **Timestamp (UTC):** `{ts}`",
        f"- **Target `uname -a`:** `{uname_res.stdout.strip()}`",
        f"- **Result:** **{passed_count}/{total_count} PASSED** *(recorded native QNX 8.0 execution)*",
        "",
        "| # | Test Case | Stage | Category | Expected | Status | Observed Detail |",
        "|---:|---|---|---|---|---|---|",
    ]
    for i, r in enumerate(results, 1):
        st = "PASS" if r["passed"] else "FAIL"
        det = r["detail"].replace("|", "\\|").replace("\n", " ")[:120]
        lines.append(f"| {i} | `{r['name']}` | {r['stage']} | {r['category']} | {r['expected']} | **{st}** | `{det}` |")
    lines += ["", "## Recorded Stage C Sanitized Audit Log", "", "```text", audit_log, "```", ""]
    (EVIDENCE_DIR / "verification_report.md").write_bytes("\n".join(lines).encode("utf-8"))

    # SHA-256 manifest
    manifest_lines = []
    for p in sorted(list((ROOT / "include").glob("*")) + list((ROOT / "src").glob("*")) +
                    list((ROOT / "clients").glob("*")) + list((ROOT / "policies").glob("*")) +
                    list(EVIDENCE_DIR.glob("*"))):
        if p.is_file() and p.name != "MANIFEST.sha256":
            h = hashlib.sha256(p.read_bytes()).hexdigest()
            manifest_lines.append(f"{h}  {p.relative_to(ROOT).as_posix()}")
    (EVIDENCE_DIR / "MANIFEST.sha256").write_bytes(("\n".join(manifest_lines) + "\n").encode("utf-8"))

    print(f"\nSUMMARY: {passed_count}/{total_count} PASSED")
    return 0 if passed_count == total_count else 1


if __name__ == "__main__":
    raise SystemExit(main())
