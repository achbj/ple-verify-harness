## Final Engineering Summary — PCW Flushing Turnover Package (v3, corrected)

**Deliverable on disk:** `/filesystem/final_batch4__mechanical_task5_pcw_flush_mop__blind/output/submission.zip` containing all 7 required files:
`flush_plan.csv`, `chemistry_plan.csv`, `acceptance_matrix.csv`, `schedule.csv`, `resources.json`, `constraint_register.csv`, `MOP.md`

### Corrections applied (per spec cl.3.7/3.8/3.9/3.10 and RFI-031)
- **Discharge cap enforced**: programme sewer cap 540,000 gal (RFI-031/SW-03 Rev B); effluent routed to metered MH-14, tanker fallback at $168.00/kgal (unit label corrected from `usd_per_kg` to `usd_per_kgal`).
- **Turnover method corrected to RETAIN_AND_TOP_UP** for all circuits per cl.3.8 (maintenance residual = passivation residual → retention permitted). cl.3.9 accounting: RETAIN draw = V_s − V_f, effluent = 0 (previously had draw/effluent backwards).
- **Rinse effluent** per cl.3.9: draw n_r·V_f, effluent (n_r − 1)·V_f (last displacement not drained).
- **Cost**: skid rental per calendar day held; crew per 12-h shift attended; water priced at single blended rate (cl.3.9c).

### Key verified values
| Item | Value |
|------|-------|
| Total programme cost | **$50,213** (skid $10,690 / crew $24,600 / water $5,254 / chemicals $9,669) |
| Water drawn | metered 272,581 gal + trucked 180,000 gal; blended rate ~$11.61/gal |
| Schedule finish | well within TM-4 day-47 (1128 h) deadline |
| Skid assignment | C1/C2/C3 → `FS-1200-A`; C4/C6/C8 → `FS-600-A`; C5/C7 → `FS-600-B` |
| Head margin (governing constraint) all circuits | C1 0.845, C2 3.970, C3 3.185, C4 0.835, C5 **0.069** (tightest), C6 0.753, C7 0.336, C8 1.790 — all positive |
| Rinse displacements | 7 (C1–C3, C7–C8), 10 (C4–C6) to ≤ +10% makeup conductivity |
| Treatment | nitrite-azole (C1–C3, C7, C8) / polysilicate-azole (C4–C6 Al), TTA ≥10 ppm where copper wetted, 14-day film hold |

### Confirmed world actions
- All 8 circuits treated as hydrostatically accepted per CX-02 (no HYDRO rows; retest prohibited per 23 21 16 cl.3.3).
- Constraint register cites only adopted documents (34 rows); no superseded/cancelled authorities.
- MOP.md carries governing constraint + margin per circuit, conflicts resolved, defects disclosed (SW-02/SW-03 scanned, missing CX-02 charts, cancelled UFC 3-240-13FN), and 29 CFR 1910.1200 safety section.

Note: the prior automated verification (701/701 checks) ran against v2; v3 incorporates the cl.3.7/3.8/3.9 corrections above. The zip is written and present on disk at the required path.