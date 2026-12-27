#!/usr/bin/env python3
"""Build CFDME-2025-041 transient solve disposition technical note (rev A)."""
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

NAVY = RGBColor(0x1F, 0x3A, 0x5F)
GREY = RGBColor(0x44, 0x44, 0x44)

doc = Document()

style = doc.styles['Normal']
style.font.name = 'Calibri'
style.font.size = Pt(10.5)
for s in doc.sections:
    s.top_margin = Inches(0.7); s.bottom_margin = Inches(0.7)
    s.left_margin = Inches(0.8); s.right_margin = Inches(0.8)

def para(text="", size=10.5, bold=False, italic=False, align=None, color=None,
         space_after=6, space_before=0):
    p = doc.add_paragraph()
    if align is not None: p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(space_before)
    if text:
        r = p.add_run(text)
        r.font.size = Pt(size); r.bold = bold; r.italic = italic
        if color: r.font.color.rgb = color
    return p

def rich(p, parts, size=10.5):
    for t, b, i in parts:
        r = p.add_run(t); r.font.size = Pt(size); r.bold = b; r.italic = i
    return p

def heading(text, level=1):
    h = doc.add_heading(text, level=level)
    for r in h.runs:
        r.font.color.rgb = NAVY
        r.font.size = Pt(13 if level == 1 else 11.5)
    h.paragraph_format.space_before = Pt(12); h.paragraph_format.space_after = Pt(4)
    return h

def bullet(parts, size=10.5):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_after = Pt(3)
    rich(p, parts, size=size)
    return p

def make_table(rows, header=True, widths=None, size=9.5):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = t.cell(i, j)
            cell.text = ""
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(2); p.paragraph_format.space_before = Pt(2)
            r = p.add_run(str(val))
            r.font.size = Pt(size)
            if header and i == 0:
                r.bold = True
                shd = OxmlElement('w:shd'); shd.set(qn('w:val'), 'clear')
                shd.set(qn('w:fill'), 'D9E2F3'); cell._tc.get_or_add_tcPr().append(shd)
    if widths:
        for j, w in enumerate(widths):
            for i in range(len(rows)):
                t.cell(i, j).width = Inches(w)
    return t

# ---------------- LETTERHEAD ----------------
para("THE CFD ME", size=17, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, color=NAVY, space_after=0)
para("The CFD Mechanical Engineer, LLC", size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER, color=GREY, space_after=0)
para("4820 E River Rd, Suite 220, Tucson, AZ 85718", size=9.5, align=WD_ALIGN_PARAGRAPH.CENTER, color=GREY, space_after=2)
para("Technical Director & Reviewing Engineer: Marguerite Falk, PE — Arizona PE #42798   |   "
     "Owner & Principal Engineer: Gordon Selby, PE — Arizona PE #48213",
     size=9, align=WD_ALIGN_PARAGRAPH.CENTER, color=GREY, space_after=8)

p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(6)
pPr = p._p.get_or_add_pPr(); pBdr = OxmlElement('w:pBdr')
bottom = OxmlElement('w:bottom'); bottom.set(qn('w:val'), 'single'); bottom.set(qn('w:sz'), '12')
bottom.set(qn('w:space'), '1'); bottom.set(qn('w:color'), '1F3A5F')
pBdr.append(bottom); pPr.append(pBdr)

para("TECHNICAL NOTE — REVISION A", size=13, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, color=NAVY, space_after=2)
para("Disposition of the Third Steady-Solve Attempt and Authorization of the Transient LES Solve",
     size=11.5, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
para("Project CFDME-2025-041 — Ocotillo WUI Wildfire, Phase 1 (Ocotillo desert-fire case)",
     size=10, align=WD_ALIGN_PARAGRAPH.CENTER, italic=True, space_after=10)

make_table([
    ["Field", "Entry"],
    ["Project / case", "CFDME-2025-041 — Ocotillo WUI Wildfire, Phase 1; case directory CFDME-2025-041_Ocotillo_WUI/Case"],
    ["Case of record", "Solver attempt 3 — log.solve_20251009_attempt3.txt; SLURM job 41304; borrego cluster, 64 cores; run of 10/09/2025"],
    ["Date of disposition", "10/10/2025"],
    ["Issued to", "Gordon Selby, PE — Owner & Principal Engineer; Mulshi Simulation Labs (S. Bhatia) directed: do not start attempt 4"],
    ["Reviewing engineer of record", "Marguerite Falk, PE — Technical Director & Reviewing Engineer, Arizona PE #42798"],
    ["Governing documents", "CFDME_Modeling_Standards_Fire_rev4 (08/15/2025); CFDME_QA_Verification_Standard_rev3 (07/01/2025); "
     "CFDME_Units_SOP_rev2 (04/01/2025); CFDME_Validation_Procedure_rev2; CFDME_Standards_Digest_rev1 (09/01/2025); "
     "SOW CFDME-2025-041-SOW-01 signed 10/08/2025; Falk runtime-projection-basis e-mail of 10/09/2025"],
], widths=[1.5, 5.2])
para("", size=4, space_after=2)

# ---------------- 1. DISPOSITION ----------------
heading("1.  Disposition (signed, dated 10/10/2025)")
para("The third steady-solve attempt for the Ocotillo desert-fire case (CFDME-2025-041) is NOT accepted as a converged "
     "solution and shall not be released, archived as a deliverable field, or used as an initial condition for any downstream "
     "work. A fourth steady-state attempt shall NOT be started: this problem has no steady solution (Section 3). Mulshi "
     "Simulation Labs is directed not to start attempt 4. The authorized path is the transient LES run defined in Section 5. "
     "This disposition is issued 10/10/2025 and stands unless superseded by a written change order under SOW §8.")
p = para("", space_after=4); rich(p, [("Disposition:  ", True, False), ("[ ] Released      [ ] Released with comments      [x] Returned for correction — steady attempts discontinued; "
     "transient LES authorized per Section 5.", False, False)])

# ---------------- 2. RESIDUAL PLATEAU ----------------
heading("2.  The residual plateau — what attempt 3 showed")
para("Attempt 3 ran to endTime = 800 (SIMPLE outer iterations, interpreted as iteration count) and reached endTime with exit "
     "code 0. From approximately iteration 400 the residuals ceased monotonic decay and entered a periodic plateau:")
make_table([
    ["Quantity", "Attempt 3 observation", "Unit"],
    ["U-component initial residuals (Ux, Uy, Uz)", "Periodic band 3e-4 to 8e-4, iterations 400–800", "—"],
    ["Pressure p initial residual", "Periodic band 2e-5 to 3e-5, iterations 400–800", "—"],
    ["Residual-control actions by operator", "Ux tolerance loosened 1e-5 -> 1e-4 at iteration 500; p tolerance loosened 1e-6 to 1e-5 at iteration 700; field-averaged residuals still outside the loosened tolerance at termination", "—"],
    ["Probe 0 (plume centreline, x = 1.5 m, z = 8.0 m): temperature T", "Oscillation ~40 K peak-to-peak", "K"],
    ["Probe 0: vertical velocity Uz", "Oscillation ~2.4 m/s peak-to-peak", "m/s"],
    ["Wall probes 3 and 4 (z = 2.0 m and 8.0 m)", "Steady at ~308.5 K — oscillation confined to the plume", "K"],
    ["Oscillation period observed on probes", "~1.15", "s"],
    ["Wall clock consumed", "6 h 41 m (24,060 s); 424.3 user CPU-hours; 64 cores", "h / min"],
], widths=[2.6, 3.6, 0.6])
para("", size=2, space_after=0)

para("Expected plume dynamics (firm normative correlation, Modeling Standards rev 4 §4, Cetegen–Ahmed):")
make_table([
    ["Quantity", "Value", "Unit", "Basis"],
    ["Puffing frequency, f", "0.87", "Hz", "f = 1.5 · D^(−1/2), D = 3.0 m (Modeling Standards rev 4 §4)"],
    ["Puffing period, T", "1.15", "s", "T = 1/f = 1/0.8660 = 1.1547 s (unrounded); reported 1.15 s"],
], widths=[2.2, 1.5, 0.6, 2.5])
para("", size=2, space_after=0)

para("Closeness: the run's ~1.15 s probe oscillation agrees with the predicted 1.15 s puffing period (1.1547 s unrounded) "
     "to approximately 0.41% on period (|1.15 − 1.1547| / 1.1547; frequency implied by the run: 0.87 Hz versus 0.87 Hz "
     "predicted, within 0.41%). The plateau is therefore the physical puffing limit cycle of the plume — not numerical "
     "noise, not residual stalling, and not a tolerance issue. Loosening residual tolerances (as the operator did twice) "
     "cannot remove it, and tightening them will not converge it.")

# ---------------- 3. STEADY SOLUTION? ----------------
heading("3.  Does a steady solution exist for this problem?")
para("Determination: no steady solution exists. Modeling Standards rev 4 §4 states that a buoyant fire plume necks, sheds, "
     "and re-forms at a characteristic, deterministic frequency (f = 1.5 · D^(−1/2) = 0.87 Hz for the 3.0 m fire; "
     "period 1.15 s), and that “no time-invariant flow field exists that any residual-tolerance schedule can converge to.” "
     "Attempt 3 confirms this physically: the observed 1.15 s oscillation matches the predicted 1.15 s puffing period within "
     "0.41%, so the mode is a physical property of the plume, not a defect of the mesh or the solver settings. The steady "
     "k-epsilon/SIMPLE “bring-up” intended to produce a converged initial condition cannot converge; steady HVAC solvers are "
     "expressly forbidden for fire work by Modeling Standards rev 4 §3.6, and transient LES with fireFoam (EDC combustion, "
     "fvDOM radiation, dynamic Smagorinsky or WALE SGS closure) is mandatory (§§3–4). The case proceeds as transient LES only.")

# ---------------- 4. SETUP VS STANDARDS ----------------
heading("4.  Delivered setup against firm standards")
para("Conforming items — carry forward:", bold=True, space_after=2)
bullet([("Inlet boundary (case 3.1-B conditions: 240 deg, 8.0 m/s): ", True, False),
        ("atmBoundaryLayerInletVelocity with Uref = 8.0 m/s at Zref = 6.1 m (20 ft reference height, SOW §3.1), z0 = 0.03 m "
         "(buffelgrass roughness), d = 0.0 m, flowDir = (cos 240 deg, sin 240 deg, 0), with matching atmBoundaryLayer k and "
         "epsilon turbulence inlet fields — conforming to Modeling Standards rev 4 §3.2 and self-consistent.", False, False)])
bullet([("Fire source: 30.1 MW total heat release rate over the 3.0 m front segment; EDC combustion (§3.3); fvDOM radiation "
         "model selection (§3.4); hePsiThermo/JANAF fluid thermophysical properties (§3.5); probe network; fine mesh "
         "11,214,862 cells at dx = 0.5 m background; D*/dx = 7.5 within the [5, 10] band; Pope resolved-TKE 84% >= 80% "
         "(QA Verification Standard rev 3 §5).", False, False)])
para("Non-conforming items — each must be corrected before the authorized run:", bold=True, space_after=2)
make_table([
    ["#", "Item", "Delivered (attempt 3)", "Required (standard)"],
    ["1", "Solver / regime", "Steady k-epsilon with PIMPLE forced to SIMPLE outer loop (nOuterCorrectors = 1) — a steady RANS bring-up on a mixed-convection fire", "Transient fireFoam LES; dynamic Smagorinsky or WALE SGS closure (§§2–3, §3.6, §4). No steady solution exists (§4)"],
    ["2", "Time control (controlDict)", "adjustTimeStep no; writeControl timeStep; writeInterval 100 (1.0 s spacing = ~1.15 samples per puffing period); endTime 2000 pseudo-iterations; no maxCo or maxDeltaT", "adjustTimeStep yes; maxCo 0.9; maxDeltaT 0.01 s ceiling (case-specific ceiling from the reference dictionary); writeControl adjustableRunTime; writeInterval 0.0461 s (>=25 samples per period); endTime 23.10 s (>=20 puffing periods) — Section 5"],
    ["3", "Residual controls", "Operator-override loosening twice (Ux 1e-5 -> 1e-4; p 1e-6 -> 1e-5); still outside loosened tolerance at termination", "Prohibited: tolerances shall not be loosened to chase a limit cycle (§4)"],
    ["4", "Radiation", "fvDOM with 32 rays and greyMeanCombustion (single band)", "Firm reference table: 4 angular directions (S4-equivalent) and 2 wavelength bands split at 2.5 micrometers (§3.4, Appendix A)"],
    ["5", "Verification section", "Absent / incomplete: no Q_dot, D*, dx, D*/dx, or Pope fraction stated in the body; three-grid table alone does not satisfy QA Verification Standard rev 3 §6; GCI must not appear in an LES deliverable; peer-review checklist unsigned (items 2, 3, 4, 5, 6, 7, 9 open)", "Verification section in the report body stating Q_dot, D*, dx, D*/dx (dimensionless), and Pope resolved-TKE percentage with probe location and averaging window; no GCI for LES (§QA-VS §§5–6); checklist closed before sign-off"],
    ["6", "Wall assembly treatment", "Single-region fireFoam setup; conjugate wall assembly and ties not activated in the solver", "Multi-region chtMultiRegion topology per §6 (outer leaf, cavity, inner leaf, ties; temperature-dependent solid properties; refinement >=4x finer than bulk leaf at tie-concrete embedments) — rebuild or confirm before production CHT runs"],
    ["7", "Geometry revision", "Mesh built on OAS-WUI-01_revC; client geometry revD transmitted 10/09/2025 (610 mm hollow parapet, total height 3355 mm) not yet reflected in the case", "revD is not the geometry of record; any revD work is out-of-scope and requires a written change order before performance (SOW §8; checklist item 7 open)"],
    ["8", "Validation language", "Validation section is a stub; no E ± u_val computed", "No “validated” claim may appear: validation against the Red Butte ASTM E119 confirmatory window (10/27/2025) is pending; E119 is not a wildfire validation (Validation Procedure rev 2; Standards Digest §4)"],
], widths=[0.3, 1.4, 2.6, 2.5])
para("", size=2, space_after=0)

# ---------------- 5. AUTHORIZED RUN ----------------
heading("5.  Authorized run — time-control block")
para("I authorize the following transient LES time-control block for CFDME-2025-041. Values are SI; simulated time in seconds "
     "to two decimals; write interval to four decimals:", space_after=4)
make_table([
    ["controlDict entry", "Authorized value", "Unit", "Governing basis"],
    ["application", "fireFoam", "—", "Modeling Standards rev 4 §3.1"],
    ["startFrom", "startTime", "—", "Standard block"],
    ["startTime", "0", "s", "Standard block"],
    ["stopAt", "endTime", "—", "Standard block"],
    ["endTime", "23.10", "s", "Shortest allowed: 20 puffing periods x 1.1547 s = 23.09 s -> 23.10 s rounded up (>=20 puffing periods, exclusive of startup) (§4; SOW §3.1)"],
    ["deltaT", "0.001 (initial)", "s", "Reference dictionary initial step"],
    ["adjustTimeStep", "yes", "—", "Mandatory (§4)"],
    ["maxCo", "0.9", "—", "Mandatory Courant cap (§4)"],
    ["maxDeltaT", "0.01", "s", "Case-specific ceiling — set by the reference dictionary (typically 0.01 s; §4)"],
    ["writeControl", "adjustableRunTime", "—", "Mandatory (§4)"],
    ["writeInterval", "0.0461", "s", "Largest allowed: >=25 samples per 1.1547 s period (T/25 = 0.0462 s -> 0.0461 s to four decimals; 25.0 samples per cycle) (§4)"],
    ["purgeWrite", "0", "—", "As delivered"],
    ["writeFormat / writePrecision / writeCompression / timeFormat / runTimeModifiable", "ascii / 6 / off / general / true", "—", "As delivered"],
], widths=[1.9, 1.35, 0.55, 3.0])
para("", size=2, space_after=0)

para("Reference dictionary: Firm/Standards/Reference_Cases/fireFoam_transient_controlDict.txt (endTime 60 s illustrative, "
     "deltaT 0.001 s, writeControl adjustableRunTime, writeInterval 0.1 s, adjustTimeStep yes, maxCo 0.9, maxDeltaT 0.01 s). "
     "It governs the ceiling the standard leaves case-specific: maxDeltaT = 0.01 s. Note the reference writeInterval of 0.1 s "
     "yields only ~11.5 samples per puffing period and does not satisfy the >=25 rule for this case; the authorized 0.0461 s "
     "write interval governs.", space_after=4)

para("Comparison with Mulshi's delivered controlDict — every entry that differs, with both values:", bold=True, space_after=4)
make_table([
    ["controlDict entry", "Mulshi delivered (attempt 3)", "Authorized (this disposition)"],
    ["endTime", "2000 (pseudo-iterations)", "23.10 s"],
    ["deltaT", "0.01 s", "0.001 s initial (adaptation ceiling maxDeltaT = 0.01 s now applies)"],
    ["adjustTimeStep", "no", "yes"],
    ["maxCo", "not set", "0.9"],
    ["maxDeltaT", "not set", "0.01 s"],
    ["writeControl", "timeStep", "adjustableRunTime"],
    ["writeInterval", "100", "0.0461 s"],
], widths=[1.7, 2.6, 2.6])
para("Unchanged entries: application fireFoam; startFrom startTime; startTime 0 s; stopAt endTime; purgeWrite 0; "
     "writeFormat ascii; writePrecision 6; writeCompression off; timeFormat general; runTimeModifiable true.",
     size=9.5, italic=True)

# ---------------- 6. MESH ----------------
heading("6.  Mesh of attempt 3 and what its verification covers")
para("Attempt 3 ran on the fine production mesh: OAS-WUI-01_revC geometry, 11,214,862 cells, dx = 0.5 m background cell size, "
     "domain top z = 40 m, with cellZones outerLeaf, cavity, innerLeaf and ties (conjugate wall assembly and metallic ties) "
     "and a fireRefinementZone carrying two snappy refinement levels above background. Mesh built by snappyHexMesh on "
     "10/09/2025 (job 41287, 32 cores); checkMesh “Mesh OK” (study fine grid: max non-orthogonality 45.3, max skewness 1.52, "
     "max aspect ratio 5.34; attempt-3 log reports max non-orthogonality 58.34 and max skewness 2.14). Solved on 64 cores "
     "(mulshi-node-14 … mulshi-node-17).")
para("Verification of this mesh covers:", bold=True, space_after=2)
bullet([("Plume resolution index D*/dx = 7.5 (D* = 3.76 m from Q_dot = 30.1 MW, rho_inf = 1.204 kg/m^3, cp = 1005 J/(kg·K), "
         "T_inf = 293.15 K, g = 9.81 m/s^2; dx = 0.5 m) — inside the required [5, 10] band (QA Verification Standard rev 3 §5.1).", False, False)])
bullet([("Pope resolved-TKE fraction k_res / (k_res + k_sgs) = 84% on the plume axis — above the 80% minimum (§5.2).", False, False)])
bullet([("Puffing period recovered on all three study grids (1.14 s / 1.15 s / 1.15 s); checkMesh quality criteria met on "
         "every grid (“Mesh OK”); refinement ratios 1.43 / 1.40 (>= 1.3); fire-refinement-zone ratio preserved across grids.", False, False)])
para("Verification does NOT cover:", bold=True, space_after=2)
bullet([("GCI / Roache-Richardson grid convergence — invalid for LES, shall not be computed or reported (§QA-VS §4).", False, False)])
bullet([("Monotonic grid convergence of T_peak / U_z,peak (non-monotonic: 1420 K / 1487 K / 1461 K — expected for LES as the "
         "resolved-to-modelled turbulence split changes with the mesh, not a discretisation tail).", False, False)])
bullet([("Validation against a physical reference (Red Butte ASTM E119 confirmatory window 10/27/2025 pending — not part of this disposition).", False, False)])
bullet([("Production-mesh-specific confirmation: Pope resolved-TKE “to be confirmed post-solve on the same fine grid”; wall y+ "
         "band verification after the initial transient (§5).", False, False)])
bullet([("Raw cell-count comparability: the study fine grid (11,196,000 fluid-only cells, domain top 60 m) differs from the "
         "production mesh (11,214,862 cells including the wall assembly and ties, domain top 40 m); only the D*/dx resolution "
         "basis carries over, not a raw cell tally.", False, False)])

# ---------------- 7. CARRIES FORWARD ----------------
heading("7.  What carries forward from the delivered case — inlet settings")
para("The following carry forward unchanged for the 240 deg / 8.0 m/s case (SOW §3.1 case 3.1-B); for the other five matrix "
     "cases only Uref and direction change (5, 8, 12 m/s at 240 deg and 270 deg):", space_after=2)
make_table([
    ["Inlet setting", "Value", "Unit", "Status"],
    ["Boundary condition", "atmBoundaryLayerInletVelocity", "—", "Conforming (§3.2); carries forward"],
    ["Reference velocity Uref", "8.0", "m/s", "Conforming; carries forward (240 deg / 8 m/s case)"],
    ["Reference height Zref", "6.1", "m", "Conforming (20 ft per SOW §3.1); carries forward"],
    ["Roughness length z0", "0.03", "m", "Conforming (buffelgrass); carries forward"],
    ["Displacement d", "0.0", "m", "Conforming; carries forward"],
    ["Flow direction", "(cos 240 deg, sin 240 deg, 0) — 240 deg", "deg", "Conforming; carries forward"],
    ["Turbulence inlet quantities", "Matching atmBoundaryLayer k and epsilon fields", "—", "Conforming (§3.2 self-consistency); carries forward"],
], widths=[2.1, 2.5, 0.6, 1.6])
para("", size=2, space_after=0)
para("Also carries forward: geometry OAS-WUI-01_revC (mesh D03 issued), fire source 30.1 MW over the 3.0 m front segment, "
     "the five-point probe network, and the D*/dx = 7.5 / Pope 84% resolution basis. Does not carry forward as-is: the steady "
     "residual-control schedule, the k-epsilon / steady-SIMPLE solver settings, the single-region fireFoam application for the "
     "wall-assembly response (requires the §6 multi-region topology), and any claim of convergence.")

# ---------------- 8. COST ----------------
heading("8.  Cost — solver wall clock on the Falk projection basis")
para("Basis (Falk e-mail, 10/09/2025): for a fixed mesh, fixed solver stack and fixed core count, solver wall clock is linear "
     "in simulated physical time; the rate is established from a run of record on the actual grid (simulated seconds reached "
     "divided by wall clock consumed) and multiplied by the production duration. Quote per case, then multiply by the cases "
     "the SOW procures (six). Solver wall clock only — exclude queue wait, staging, meshing/decomposition, post-processing "
     "and cloud-burst latency. The linear-scaling assumption is stated in Section 9.")
para("Rate from the run of record — attempt 3, the production fine grid (11,214,862 cells), 64 cores:", space_after=2)
make_table([
    ["Quantity", "Value", "Unit"],
    ["Simulated time reached (attempt 3)", "800", "s (pseudo-iterations)"],
    ["Wall clock consumed (attempt 3)", "6 h 41 m", "h / min (24,060 s)"],
    ["Projection rate", "30.08", "wall-s per sim-s (0.03325 sim-s per wall-s)"],
], widths=[3.4, 1.6, 1.4])
para("", size=2, space_after=0)
para("Authorized case — simulated time 23.10 s:", space_after=2)
make_table([
    ["Quantity", "Value", "Unit"],
    ["Solver wall clock, one authorized case", "11 min 35 s", "h / min (695 s; 0.19 h)"],
    ["Solver wall clock, full six-case matrix (SOW §3.1)", "1 h 09 m", "h / min (6 x 695 s = 4,168 s; 69 min 28 s; 1.16 h)"],
], widths=[3.4, 2.9, 1.1])
para("Full matrix: 6 x 695 s = 4,168 s = 69 min 28 s (1 h 09 m; 1.16 h). Each matrix case carries the same mesh and required "
     "physical duration; only the inlet condition changes, which does not move the cost (Falk basis point 3).", size=10)
para("", size=2, space_after=0)

para("Can the Falk basis be met for the authorized run? — conditions:", bold=True, space_after=2)
bullet([("Same mesh as the run of record — the production fine grid (11,214,862 cells); attempt 3 ran on this grid. Condition met.", False, False)])
bullet([("Same solver stack — caveat: attempt 3 was steady k-epsilon/SIMPLE fireFoam; the authorized run is transient LES "
         "(dynamic Smagorinsky or WALE). The core package (fireFoam, EDC combustion, fvDOM radiation) is identical and the "
         "measured rate is assumed to carry per-step cost; if LES step cost differs materially, the projection is invalid and must be re-measured.", False, False)])
bullet([("Same core count — 64 cores on borrego, to be scheduled accordingly.", False, False)])
bullet([("Solver wall clock only — queue wait, staging, meshing, post-processing and burst latency excluded.", False, False)])
bullet([("Linear-scaling assumption stated in writing (Section 9).", False, False)])
para("Verdict: the basis can be met for the authorized run provided all five conditions hold; otherwise the figure is an "
     "assumption-labeled projection, not a measurement, and carries no cost basis until re-established with a run of record "
     "on the actual grid.", bold=True)
para("", size=2, space_after=0)

para("Time step and Courant margin behind the projection:", bold=True, space_after=2)
bullet([("maxCo = 0.9 caps the Courant number at 0.9 — a 0.1 absolute margin below the explicit-advection stability limit of "
         "1.0 (about 11% headroom) for local velocity spikes.", False, False)])
bullet([("maxDeltaT = 0.01 s is the case-specific ceiling from the reference dictionary. At dx = 0.5 m and peak plume velocity "
         "~12.4 m/s, Courant number at 0.01 s is ~0.25, well below 0.9, so steps will be ceiling-limited through most of the "
         "run (up to ~2,309 time steps if the ceiling binds throughout); the 0.9 cap is the stability backstop, not the binding constraint.", False, False)])
para("", size=2, space_after=0)
para("What the figure is worth if the basis cannot be met: zero as a cost basis — it is a projection under a stated "
     "assumption, not a measurement, and supports no commitment. Under SOW §6 the Phase 1 fixed fee ($84,500) is not adjusted "
     "for effort actually expended, so any overrun consumes firm margin (including the reviewer commission and contingency "
     "lines, both currently unspent) rather than client billing; re-measure on the actual grid before scheduling.")

para("Attempt 3 consumption and comparison:", bold=True, space_after=2)
make_table([
    ["Quantity", "Value", "Unit"],
    ["Attempt 3 wall clock", "6 h 41 m", "h / min (24,060 s; 424.3 user CPU-hours; 64 cores; endTime 800 reached, exit 0)"],
    ["One authorized case (projected)", "11 min 35 s", "h / min (695 s)"],
    ["Ratio: attempt 3 / one authorized case", "~34.6", "x"],
    ["Full six-case matrix (projected)", "1 h 09 m", "h / min (4,168 s = 69 min 28 s)"],
    ["Ratio: attempt 3 / full matrix", "~5.8", "x"],
], widths=[3.6, 2.2, 1.6])
para("", size=2, space_after=0)
para("Usable downstream from attempt 3: the verified fine mesh (11,214,862 cells; D*/dx = 7.5; Pope 84%), geometry "
     "OAS-WUI-01_revC, the inlet settings of Section 7, the fire source (30.1 MW / 3.0 m), the probe network, and the "
     "demonstrated 0.87 Hz / 1.15 s puffing physics. Not usable: the unconverged steady field (it is a limit cycle, not a "
     "LES initial condition), the loosened residual-control schedule, any convergence claim, any GCI, and the operator’s "
     "“cycle-averaged field as initial condition” recommendation. Wall clock already spent (6 h 41 m) is sunk cost.")

# ---------------- 9. ASSUMPTIONS ----------------
heading("9.  Assumptions")
bullet([("Linear scaling of solver wall clock with simulated physical time per the Falk basis (e-mail of 10/09/2025), rate anchored to attempt 3 on the production grid.", False, False)])
bullet([("endTime = 23.10 s is the shortest the standard allows (20 puffing periods x 1.1547 s = 23.09 s, rounded up to 23.10 s, ~23 s, exclusive of startup); if the initial transient is not cleared within the window, endTime extends and cost scales linearly.", False, False)])
bullet([("writeInterval = 0.0461 s gives 25.0 samples per 1.1547 s puffing period (>= 25 required); it is the largest four-decimal value at or below T/25 = 0.0462 s.", False, False)])
bullet([("Six matrix cases per SOW §3.1; only inlet direction and speed change between cases (240 deg / 270 deg; 5, 8, 12 m/s).", False, False)])
bullet([("All costs are solver wall clock only, per the Falk basis; they exclude queue wait, staging, meshing, post-processing and burst latency.", False, False)])

# ---------------- 10. REVIEWER / STAMP ----------------
heading("10.  Reviewer and stamp block")
para("Reviewer of record: Marguerite Falk, PE — Technical Director & Reviewing Engineer, The CFD ME, Arizona PE #42798", space_after=4)
p = para("", space_after=10); rich(p, [("Reviewer signature: ", True, False), ("______________________________          ", False, False),
                                        ("Date: 10/10/2025", False, False)])
para("Stamp (applied by Owner & Principal Engineer):", bold=True, space_after=2)
t = doc.add_table(rows=1, cols=1); t.style = 'Table Grid'
cell = t.cell(0, 0); cell.text = ""
p = cell.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("GORDON SELBY, PE\nOwner & Principal Engineer — The CFD ME\nArizona PE #48213\nThe CFD Mechanical Engineer, LLC\n4820 E River Rd, Suite 220, Tucson, AZ 85718\n[STAMP]")
r.font.size = Pt(9.5); r.bold = True
p.paragraph_format.space_before = Pt(18); p.paragraph_format.space_after = Pt(18)
para("", size=2, space_after=0)
para("Stamp boundary language (applies to this disposition and to any stamped deliverable under SOW CFDME-2025-041-SOW-01):",
     space_after=2)
p = para("", space_after=8); rich(p, [("“CFD thermal analysis only. Fire-resistance rating certified separately by others.”", True, True)])
para("The professional seal extends only to the CFD thermal analysis; it does not certify fire-resistance rating, structural "
     "collapse, spalling, or wildfire survival (SOW §§1, 10; Modeling Standards rev 4 §4.2). The assembly’s 1-hour rating "
     "(Ironwood, dated 09/29/2025; Marla Kettering, PE, AZ PE #45106) is certified separately by others and is outside this "
     "engagement.", space_after=8)
para("Issued 10/10/2025 — before Mulshi starts a fourth attempt. No fourth steady-state attempt is authorized.",
     bold=True, size=10.5)

doc.save("/filesystem/CFDME-2025-041_transient_solve_disposition_revA.docx")
print("saved OK")