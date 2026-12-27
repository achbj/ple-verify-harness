Complete. The critical finding has been resolved and the deliverable is verified and checkpointed.

## Final Summary

**Deliverable:** `/filesystem/CFDME-2025-041_transient_solve_disposition_revA.docx` — 8-page Word technical note on CFD ME letterhead (Tucson, AZ; Falk PE #42798 / Selby PE #48213), signed disposition block dated **10/10/2025**, reviewer signature block, Gordon Selby stamp block, and the stamp boundary language ("CFD thermal analysis only. Fire-resistance rating certified separately by others.").

**Disposition:** Attempt 3 (SLURM job 41304, 6 h 41 m, 64 cores, endTime 800) is **returned for correction — not accepted**. Mulshi is directed **not to start attempt 4**. Residuals plateau periodically (Ux 3e-4–8e-4, p 2e-5–3e-5 from ~iter 400; tolerances loosened twice by operator override).

**Residual plateau physics:**
- Predicted plume puffing (Cetegen–Ahmed, Modeling Standards rev 4 §4): **f = 0.87 Hz**, period **T = 1.15 s** (unrounded 1.1547 s)
- Run showed: **~1.15 s** probe oscillation (~40 K peak-to-peak T, ~2.4 m/s Uz at probe 0)
- Closeness: **≈0.41%** on period — this is the physical puffing limit cycle, not numerical noise; no steady solution exists (§4 states no time-invariant field any residual schedule can converge to). Transient fireFoam LES is mandatory.

**Setup vs standards:** inlet (atmBoundaryLayerInletVelocity, Uref 8.0 m/s @ Zref 6.1 m, z0 0.03 m, d 0.0, 240° flowDir, matching k/ε) conforms and carries forward. 8 non-conforming items itemized with required fixes (steady k-ε/SIMPLE → transient LES; all 7 controlDict entries wrong → corrected block; residual-control loosening prohibited; radiation 32 rays/grey → 4 directions S4 + 2 bands @ 2.5 µm; no compliant verification body section — D*/dx 7.5 ∈ [5,10], Pope 84% ≥ 80%, no GCI for LES; CHT multi-region topology; revD geometry is out-of-scope change order; no "validated" claim — validation stub, Red Butte window 10/27/2025 pending).

**Authorized time-control block (largest write interval / shortest end time the standard allows):**
| Entry | Authorized value |
|---|---|
| endTime | 23.10 s (20 periods × 1.1547 s = 23.09 s, rounded up) |
| writeInterval | 0.0461 s (largest 4-dp ≤ T/25 = 0.0462; 25.0 samples/cycle ≥ 25) |
| adjustTimeStep | yes; maxCo 0.9; maxDeltaT 0.01 s (reference-dictionary ceiling); writeControl adjustableRunTime |

Full differing-entry vs Mulshi table with both values included; mesh (11,214,862 cells, dx 0.5 m, OAS-WUI-01_revC) and its verification coverage/limits documented; inlet settings carried forward listed.

**Cost (Falk projection basis, rate 30.08 wall-s/sim-s from attempt 3 on the production grid):**
- One authorized case: **11 min 35 s** (695 s; 0.19 h)
- Full six-case SOW §3.1 matrix: **1 h 09 m** (4,168 s; 1.16 h)
- Basis can be met if all five conditions hold (same grid/stack caveat/64 cores/wall-clock-only/assumption stated); otherwise worth **zero** as a cost basis (assumption-labeled projection, not a measurement; fixed fee $84,500 not effort-adjusted per SOW §6).
- Courant margin: maxCo 0.9 = 0.1 below Co = 1.0 limit (~11% headroom); at dx 0.5 m / 12.4 m/s, Co at 0.01 s ≈ 0.25 → ceiling-limited (~2,309 steps max), 0.9 is the stability backstop.
- Attempt 3 consumed **6 h 41 m** ≈ **34.6×** one authorized case and ≈ **5.8×** the full matrix; usable downstream: mesh, geometry revC, inlet settings, fire source, probe network, demonstrated 0.87 Hz/1.15 s physics — not the unconverged field or any convergence claim.

**Verification:** standalone `verify_disposition.py` — **36/36 checks PASS, 0 FAIL**. Incumbent checkpointed (`checkpoint_incumbent #1`, objective 4168 s minimized). Cost cannot be improved without breaking hard constraints: endTime and writeInterval already sit at the standard's mandated floor/ceiling, and the rate is fixed by the run of record. No further optimization is possible within constraints — v1 is the verified feasible incumbent.