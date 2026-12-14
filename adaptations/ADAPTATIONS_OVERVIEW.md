# Real-World Transferability Pack (X08)

> **Safety & Certification Disclaimer:** All four adaptations below are **educational mock designs** illustrating how the QNX-TrustBoundary two-layer pattern (`secpol_resmgr_attach()` + `ConnectClientInfoExt()` + `ocb->ioflag` + payload validation) transfers across embedded domains. They are **not** certified for ISO 26262, IEC 62304, IEC 61508, or production deployment on physical hardware.

| Domain | Verification Status | Mock Device | Read-Only Role (UID 1002) | Privileged Role (UID 1003) |
|---|---|---|---|---|
| **Industrial Automation** | **NATIVELY VERIFIED ON QNX 8.0** (`adaptations/industrial_plc/`) | `/dev/plc_mock` | `DCMD_PLC_STATUS` (line pressure & valve %) | `DCMD_PLC_SET_VALVE` (`0..100%`) |
| **Automotive** | Illustrative Design | `/dev/diag_gw_mock` | `DCMD_DIAG_READ_DTC` (fault codes) | `DCMD_DIAG_WRITE_CALIB` (calibration profile) |
| **Medical Systems** | Illustrative Design | `/dev/monitor_mock` | `DCMD_MED_READ_VITALS` (telemetry stream) | `DCMD_MED_SET_ALARM_BOUNDS` (alarm thresholds) |
| **Robotics** | Illustrative Design | `/dev/joint_ctrl_mock` | `DCMD_ROBOT_READ_ENCODER` (joint state) | `DCMD_ROBOT_ZERO_HOME` (maintenance homing) |

---

## 1. Industrial Automation (Natively Verified — `adaptations/industrial_plc/`)
- **Problem Scenario:** A SCADA telemetry daemon needs continuous read-only status from a mock PLC valve controller (`/dev/plc_mock`), while valve actuation must be restricted to the authorized PLC operator service.
- **Interface:** `DCMD_PLC_STATUS` (`__DIOF`) and `DCMD_PLC_SET_VALVE` (`__DIOTF`, `valve_pct` in `0..100`).
- **Mount-Point Policy:** `mount_point 1003:1003 { rw------- u:1002:r } /dev/plc_mock;`
- **Command Auth:** `DCMD_PLC_SET_VALVE` enforces `(ocb->ioflag & _IO_FLAG_WR) != 0` and `caller.euid == 1003`.
- **Threat Assumptions:** Compromised SCADA reader (`1002`) or unprivileged guest (`1001`) attempting unauthorized valve actuation.
- **Native Evidence:** `evidence/adaptation_industrial_verification.txt` (`6/6` positive and negative checks on QNX 8.0).

## 2. Automotive (Illustrative)
- **Problem Scenario:** Separate OBD/diagnostic telemetry (`DCMD_DIAG_READ_DTC`) from privileged ECU mock configuration (`DCMD_DIAG_WRITE_CALIB`) on `/dev/diag_gw_mock`.
- **Mount-Point Policy:** `mount_point 1003:1003 { rw------- u:1002:r } /dev/diag_gw_mock;`
- **Command Auth:** `READ_DTC` permits `1002`/`1003` (`_IO_FLAG_RD`); `WRITE_CALIB` requires `1003` + `_IO_FLAG_WR` + CRC/version bounds.
- **Positive/Negative Tests:** `1002` reads DTCs (`EOK`), `1002` `WRITE_CALIB` over `O_RDONLY` (`EBADF`/`EPERM`), `1001` `open()` (`EACCES`).
- **Limitations:** Illustrative only; real automotive ECUs require full system-wide MAC, secure boot, and ISO 26262 safety analysis.

## 3. Medical Systems (Illustrative)
- **Problem Scenario:** Separate nursing-station monitoring (`DCMD_MED_READ_VITALS`) from restricted device alarm configuration (`DCMD_MED_SET_ALARM_BOUNDS`) on `/dev/monitor_mock`.
- **Mount-Point Policy:** `mount_point 1003:1003 { rw------- u:1002:r } /dev/monitor_mock;`
- **Command Auth:** `READ_VITALS` permits `1002`/`1003` (`_IO_FLAG_RD`); `SET_ALARM_BOUNDS` requires `1003` + `_IO_FLAG_WR` + physiological min<max range validation.
- **Positive/Negative Tests:** `1002` reads vitals (`EOK`), `1002` modifies alarm bounds (`EBADF`/`EPERM`), `1003` inverted bounds (`EINVAL`).
- **Limitations:** Illustrative only; clinical devices require IEC 62304 lifecycle controls and regulatory validation.

## 4. Robotics (Illustrative)
- **Problem Scenario:** Separate high-rate encoder/sensor telemetry (`DCMD_ROBOT_READ_ENCODER`) from privileged maintenance homing (`DCMD_ROBOT_ZERO_HOME`) on `/dev/joint_ctrl_mock`.
- **Mount-Point Policy:** `mount_point 1003:1003 { rw------- u:1002:r } /dev/joint_ctrl_mock;`
- **Command Auth:** `READ_ENCODER` permits `1002`/`1003` (`_IO_FLAG_RD`, no synchronous stderr logging on hot path); `ZERO_HOME` requires `1003` + `_IO_FLAG_WR` + idle-state precondition.
- **Positive/Negative Tests:** `1002` reads encoders (`EOK`), `1002` triggers `ZERO_HOME` (`EBADF`/`EPERM`), `1003` triggers `ZERO_HOME` (`EOK`).
- **Limitations:** Illustrative only; physical manipulators require hardware e-stop interlocks and ISO 10218 safety-rated control.
