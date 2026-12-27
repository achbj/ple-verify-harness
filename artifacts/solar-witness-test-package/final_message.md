All verification is complete. The package is built, filed, and validated.

## Summary of work

**Record date fixed at 07/14/2025** (before the 08/15/2025 League response), per Regulatory Affairs memo RA-2025-07-01 §3.8 and ENG-PRC-014 Rev 3.

**Batch scope — all six arrays in scope:** Cravenwood High (PXA-2024-0779, 860 kW), Darnwick Elementary (640 kW), Holcott Library (510 kW), Lockmere Middle (PXA-2024-0793, 720 kW), Marden Falls WRF (980 kW), Tresbay Community Center (PXA-2025-0061, 560 kW). Verified absent from the Withdrawal Notice Log, Abnormality Hold List, Standards Conflict Hold List, and SOC PTO-Hold Log; all commissioned 06/15–06/24/2025 with Standards Engineering review pending. All six are Alleron Municipal League members; the 08/15/2025 League response does not change this record.

**Certified Equipment List carriage calls (CEL-2025-Q2, published 04/30/2025; current edition governs per ENG-PRC-014 §3 — superseded listings confer no eligibility):**

| Array | Installed inverter | Call |
|---|---|---|
| Cravenwood High | Solmery SM-215K-3P | **CARRIED** — waiver eligible |
| Lockmere Middle | Torvane TE-180K (4×) | **CARRIED** — waiver eligible |
| Marden Falls WRF | Solmery SM-245K-3P (4×) | **CARRIED** — waiver eligible |
| Tresbay Community Center | Vexlar VX-140C (4×) | **CARRIED** — waiver eligible |
| Darnwick Elementary | Arvexa PV-750 | **NOT CARRIED** — witness test required |
| Holcott Library | Selvix SV-720 | **NOT CARRIED** — listed only on superseded CEL-2024-Q4; witness test required |

**Witness-test package issued for Darnwick and Holcott:** IEEE 1547.1 protective-function trip tests (27/59/81U/81O), anti-islanding test, and voltage/frequency ride-through verification per DIS-01 Rev 4 §6 / Table 5-1 Category 2; performed by the customer/commissioning agent (test plan, calibrated instrumentation, qualified operators); witnessed and disposed by an Alleniom witness engineer; scheduled by the commissioning coordinator; file-first items per ENG-PRC-014 §4.3 (checklist marked “witness test required” with CEL-2025-Q2 edition ID and non-listing, test plan, instrument IDs, operator names, certificate of conformance/factory test report or gap documentation, scheduling correspondence). Tests not deferrable past PTO; PTO also requires live telemetry per TCS-02 §5 (pending on both arrays). Waiver disposition expressly left with Standards Engineering.

**SOC release list (07/14/2025):** Lockmere Middle and Marden Falls WRF (telemetry live — releasable once Standards Engineering signs the waiver disposition). Cravenwood and Tresbay (RTU pending) and Darnwick/Holcott (witness test + telemetry pending) are not releasable yet.

**Case tracking:** Scheduling items SI-DAR-01 and SI-HOL-01 logged and the batch determination recorded on the case (new “Municipal Case Log 2025-06” sheet in the 07/14/2025 Active Queue export; original sheets untouched). Case closed — consistent: package arrays {Darnwick, Holcott} agree with standing scheduling items {SI-DAR-01, SI-HOL-01}; 2 = 2, no variance.

**Verification:** standalone check script `verify_municipal_batch.py` — 29 checks, 0 failed (determinations cross-checked against CEL-2025-Q2/CEL-2024-Q4, hold/withdrawal logs, SOC PTO log, and package/scheduling-item agreement).

**Deliverable:** `/filesystem/Commissioning/Municipal/Municipal_Witness_Test_Package.docx` (8 pages when rendered; opens cleanly in LibreOffice), filed in the Program Office's municipal commissioning folder with every determination, basis, and carriage call documented inside it.