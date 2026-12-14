# Independent Learner Validation Protocol (X07)

## Purpose
Verify that a consenting developer unfamiliar with **QNX-TrustBoundary** can follow the public tutorial without undocumented author assistance and accurately explain the two-layer QNX 8.0 security boundary afterward.

## Participant Rules & Privacy
- Obtain explicit informed consent before recording timing or assessment results.
- Store only anonymized metrics (no names, emails, machine hostnames, or credentials).
- Do not coach the participant through undocumented steps; if assistance is needed, record the exact step and reason as a tutorial defect.

## Metrics Recorded
1. Prior QNX experience (`none` / `basic` / `intermediate` / `advanced`).
2. Time to complete prerequisites (excluding initial QNX SDP 8.0 download).
3. Time to first successful native execution (`health_check.sh` + Stage A).
4. Time to reproduce the vulnerable behavior (Module 2).
5. Time to complete the hardened implementation (Modules 3–5).
6. Total completion time.
7. Number of undocumented steps encountered.
8. Number of assistance requests.
9. Confusing explanations or error messages.
10. Pre-learning vs. post-learning assessment scores (`validation/KNOWLEDGE_ASSESSMENT.md`).
11. Learner challenge (`DCMD_TRUSTLAB_SELF_TEST`) outcome.
