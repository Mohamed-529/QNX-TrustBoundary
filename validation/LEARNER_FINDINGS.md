# Learner Validation Findings (X07)

**Validation Classification:** **Automated / author-side reproducibility validation — independent human learner validation pending.**  
**Last Updated (UTC):** `2026-12-14T07:55:33Z`

> **Honesty Statement:** No external human developer has yet completed a timed, unassisted session using `validation/LEARNER_PROTOCOL.md`. No human participant quotes, ratings, or testimonials are fabricated or claimed here.

## Clean-Session Reproducibility Walkthrough (Author-Side Cold-Run)
- **Environment:** Fresh clone `git clone --depth 1 https://github.com/Mohamed-529/QNX-TrustBoundary.git /tmp/coldrun-trustboundary` on WSL2 Ubuntu-24.04 + isolated disposable QNX 8.0 target (`127.0.0.1:2223`).
- **Measured Timings:**
  - Clone: `1s`
  - Clean native build (`make clean all`): `1s` (`0` warnings)
  - Full 34-case native QNX 8.0 suite: `26s` (`34/34 PASSED`)
  - Learner challenge reference solution (`DCMD_TRUSTLAB_SELF_TEST`): `5s` (`6/6 PASSED`)
  - Host hygiene, stats & decision-lab tests: `<1s`
  - Target cleanup: `1s`
  - **Total scripted cold-run time:** `35s`

## Friction Points Identified & Fixed
1. **Executable Permissions on Fresh Linux/WSL Clone (`dd4430b`):** Scripts initially committed from Windows NTFS had mode `100644`, causing `Permission denied` on `./scripts/cleanup_target.sh`. Fixed via `git update-index --chmod=+x` across all `.sh` and runner `.py` files and re-verified on a fresh clone.
2. **Site Title Overwrite on Mobile (`c88e0ce`):** `scripts/build_site.py` matched `# file: /dev/trustlab` inside Module 3's code block as an H1 title. Fixed to parse `# ` only before Module 0.
3. **QNX `devctl()` Error Translation (`ENOSYS` -> `ENOTTY=25`):** Documented explicitly in Module 7 troubleshooting and handled in `clients/trustlab_client.c`.

## Remaining Action for Full X07 Closure
- Recruit one consenting developer unfamiliar with `QNX-TrustBoundary` to execute `validation/LEARNER_CHECKLIST.md` and record anonymized pre/post scores from `validation/KNOWLEDGE_ASSESSMENT.md`.
