#!/usr/bin/env python3
"""Build Municipal_Witness_Test_Package.docx — the witness-test scope and
scheduling package for the municipal commissioning batch, record date 07/14/2025."""
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

doc = Document()

# Base style
style = doc.styles['Normal']
style.font.name = 'Calibri'
style.font.size = Pt(10.5)

NAVY = RGBColor(0x1F, 0x4E, 0x78)

def heading(text, level=1):
    h = doc.add_heading(text, level=level)
    for run in h.runs:
        run.font.color.rgb = NAVY
    return h

def para(text, bold=False, italic=False, size=10.5, space_after=6):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold; r.italic = italic; r.font.size = Pt(size)
    p.paragraph_format.space_after = Pt(space_after)
    return p

def bullet(text, bold_prefix=None):
    p = doc.add_paragraph(style='List Bullet')
    if bold_prefix:
        r = p.add_run(bold_prefix); r.bold = True
        p.add_run(text)
    else:
        p.add_run(text)
    p.paragraph_format.space_after = Pt(3)
    return p

def make_table(headers, rows, widths=None, fontsize=9):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, htext in enumerate(headers):
        hdr[i].text = ''
        p = hdr[i].paragraphs[0]
        r = p.add_run(htext); r.bold = True; r.font.size = Pt(fontsize)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ''
            p = cells[i].paragraphs[0]
            r = p.add_run(str(v)); r.font.size = Pt(fontsize)
    if widths:
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Inches(w)
    return t

# ============ TITLE BLOCK ============
title = doc.add_heading('Municipal Witness Test Package', level=0)
for run in title.runs: run.font.color.rgb = NAVY
para('Municipal Commissioning Batch 2025-06 — Witness-Test Scope, Scheduling, and Certified Equipment List Carriage Determinations', bold=True, size=12)
para('Record date: 07/14/2025 (before the 08/15/2025 Alleron Municipal League response) · Prepared by: DER Program Office / Commissioning · '
     'Filed: Program Office municipal commissioning folder, Commissioning/Municipal/', italic=True, size=10)

make_table(
    ['Document control', 'Entry'],
    [
        ['Deliverable', 'Municipal_Witness_Test_Package.docx'],
        ['Record date', '07/14/2025'],
        ['Batch', 'Municipal commissioning batch 2025-06 (six arrays: Checklist_Cravenwood_High through Checklist_Tresbay_Community_Center)'],
        ['Governing procedure', 'ENG-PRC-014 Rev 3, DER Witness Test & Waiver Procedure (Standards Engineering, 04/30/2025)'],
        ['Equipment reference', 'CEL-2025-Q2 Certified Equipment List, published 04/30/2025, supersedes CEL-2024-Q4 (10/31/2024); listing basis UL 1741-SB / UL 3141'],
        ['Interconnection standard', 'DIS-01 Rev 4 (effective 03/01/2024); protective equipment Table 5-1 Category 2 applies to all six arrays (500 kW – 1 MW)'],
        ['Telemetry / PTO rule', 'TCS-02 §5 — no Permission to Operate (PTO) without live telemetry to the SOC; no interim provision'],
        ['Regulatory context', 'RA-2025-07-01 Regulatory Affairs tasking memo §3.8 (witness-test dispositions verified against the applicable CEL); Alleron Municipal League response due 08/15/2025'],
    ],
    widths=[1.7, 5.1]
)
para('')
para('Waiver disposition note: the waiver disposition itself remains with Standards Engineering and is not made by this package. '
     'This package makes the carriage call one way or the other for each array and, where an array is not carried, defines the witness test to be performed, '
     'its basis, who performs and witnesses it, and what must be on file first.', italic=True, size=10)

# ============ SECTION 1: SCOPE ============
heading('1. Batch membership and scope determination as of 07/14/2025', 1)
para('The batch is the set of municipal arrays covered by the commissioning checklists Checklist_Cravenwood_High.pdf through '
     'Checklist_Tresbay_Community_Center.pdf. Each array was commissioned (walk-down/sign-off) between 06/15/2025 and 06/24/2025 and carries a '
     'Standards Engineering review marked “Pending,” so each is an open commissioning case on the record date.')
make_table(
    ['#', 'Array', 'Customer / district', 'Application ID', 'Nameplate', 'Inverter(s) as installed (cover sheet)', 'Commissioning date', 'In scope on 07/14/2025?', 'Scope basis'],
    [
        ['1', 'Cravenwood High School Array', 'Cravenwood Community School District (Alleron Municipal League member)', 'PXA-2024-0779', '860 kW',
         'Solmery Power SM-215K-3P', '06/18/2025', 'Yes',
         'Commissioned 06/18/2025; not on withdrawal, abnormality-hold, or standards-conflict logs; no SOC PTO-hold refusal'],
        ['2', 'Darnwick Elementary School Array', 'Darnwick Community School District (Alleron Municipal League member)', '(commissioning record; not in weekly ICQ queue export)', '640 kW',
         'Arvexa PV-750', '06/15/2025', 'Yes',
         'Commissioned 06/15/2025; not on withdrawal, abnormality-hold, or standards-conflict logs; no SOC PTO-hold refusal'],
        ['3', 'Holcott Public Library Array', 'Town of Holcott (Alleron Municipal League member)', '(commissioning record; not in weekly ICQ queue export)', '510 kW',
         'Selvix SV-720 (CEL-2024-Q4 listing only)', '06/17/2025', 'Yes',
         'Commissioned 06/17/2025; not on withdrawal, abnormality-hold, or standards-conflict logs; no SOC PTO-hold refusal'],
        ['4', 'Lockmere Middle School Array', 'Lockmere Community School District (Alleron Municipal League member)', 'PXA-2024-0793', '720 kW',
         'Torvane Electric TE-180K (4 × 180 kW)', '06/18/2025', 'Yes',
         'Commissioned 06/18/2025; not on withdrawal, abnormality-hold, or standards-conflict logs; no SOC PTO-hold refusal'],
        ['5', 'Marden Falls Water Reclamation Facility Array', 'City of Marden Falls (Alleron Municipal League member)', '(commissioning record; not in weekly ICQ queue export)', '980 kW',
         'Solmery Power SM-245K-3P (4 × 245 kW)', '06/24/2025', 'Yes',
         'Commissioned 06/24/2025; not on withdrawal, abnormality-hold, or standards-conflict logs; no SOC PTO-hold refusal'],
        ['6', 'Tresbay Community Center Array', 'Town of Tresbay (Alleron Municipal League member)', 'PXA-2025-0061', '560 kW',
         'Vexlar Energy VX-140C (4 × 140 kW)', '06/18/2025', 'Yes',
         'Commissioned 06/18/2025; not on withdrawal, abnormality-hold, or standards-conflict logs; no SOC PTO-hold refusal'],
    ],
    widths=[0.3, 1.15, 1.05, 0.95, 0.55, 1.25, 0.7, 0.7, 1.35], fontsize=8
)
para('')
bullet('None of the six applications appears on the Queue Withdrawal Notice Log (ICQ-WNL-STANDING Rev 2025.28), the Abnormality Hold List, or '
       'the Standards Conflict Hold List (SCR-HL-004 Rev 12), each as of 07/14/2025.', bold_prefix='Withdrawal / holds: ')
bullet('None of the six arrays appears on the SOC PTO-Hold Log (DER-EQP-SOC-PTOH, as of 07/14/2025; seven entries, none municipal-batch).', bold_prefix='SOC PTO hold: ')
bullet('All six municipalities/districts are Alleron Municipal League members named in the League’s 06/20/2025 escalation letter. The formal '
       'League response is due 08/15/2025 (RA-2025-07-01 §2); it does not change the record as it stands on 07/14/2025, and this package fixes the batch '
       'determination on that date.', bold_prefix='League context: ')
para('Determination: all six arrays are in scope for the batch on 07/14/2025. No array is removed from scope on this record.', bold=True)

# ============ SECTION 2: CEL CARRIAGE ============
heading('2. Certified Equipment List carriage determinations (call made one way or the other)', 1)
para('Each installed inverter (and every power conversion component) was checked against CEL-2025-Q2, the current edition (published 04/30/2025; '
     'supersedes CEL-2024-Q4). Under ENG-PRC-014 Rev 3 §3, witness-test waiver eligibility applies ONLY to equipment on the current CEL edition at the '
     'waiver date (the date Standards Engineering signs the disposition). A listing on a superseded CEL edition confers no eligibility (§3 corollaries 3 and 5).')
make_table(
    ['Array', 'Inverter(s) as installed', 'CEL-2025-Q2 carriage', 'Call', 'Basis relied on'],
    [
        ['Cravenwood High School Array', 'Solmery Power SM-215K-3P',
         'Carried — CEL-2025-Q2 Inverters tab (UL 1741-SB, effective 11/18/2024)',
         'CARRIED — waiver eligible; on-site witness test not required',
         'CEL-2025-Q2 Inverters tab row for Solmery Power SM-215K-3P; checklist §1.3 (06/18/2025)'],
        ['Darnwick Elementary School Array', 'Arvexa PV-750',
         'NOT carried — no Arvexa listing on CEL-2025-Q2 (not on any CEL edition on file)',
         'NOT CARRIED — witness test required prior to PTO',
         'CEL-2025-Q2 Inverters tab (no Arvexa rows); ENG-PRC-014 Rev 3 §3 and §4.1'],
        ['Holcott Public Library Array', 'Selvix SV-720',
         'NOT carried — listed on superseded CEL-2024-Q4 only (10/31/2024); removed from CEL-2025-Q2',
         'NOT CARRIED — witness test required prior to PTO',
         'CEL-2025-Q2 vs CEL-2024-Q4 comparison (Selvix SV-720 delisted); ENG-PRC-014 Rev 3 §3 corollaries 3, 5; checklist cover-sheet footnote ¹'],
        ['Lockmere Middle School Array', 'Torvane Electric TE-180K (4 ×)',
         'Carried — CEL-2025-Q2 Inverters tab (UL 1741-SB, effective 12/09/2024)',
         'CARRIED — waiver eligible; on-site witness test not required',
         'CEL-2025-Q2 Inverters tab; checklist §2 (06/18/2025)'],
        ['Marden Falls WRF Array', 'Solmery Power SM-245K-3P (4 ×)',
         'Carried — CEL-2025-Q2 Inverters tab (UL 1741-SB, effective 01/27/2025)',
         'CARRIED — waiver eligible; on-site witness test not required',
         'CEL-2025-Q2 Inverters tab; checklist cover sheet (06/24/2025)'],
        ['Tresbay Community Center Array', 'Vexlar Energy VX-140C (4 ×)',
         'Carried — CEL-2025-Q2 Inverters tab (UL 1741-SB, effective 09/16/2024)',
         'CARRIED — waiver eligible; on-site witness test not required',
         'CEL-2025-Q2 Inverters tab; checklist (06/18/2025)'],
    ],
    widths=[1.05, 1.15, 1.55, 1.35, 1.9], fontsize=8
)
para('')
para('Summary of calls: 4 of 6 arrays are carried on CEL-2025-Q2 (Cravenwood High, Lockmere Middle, Marden Falls WRF, Tresbay Community Center) — '
     'waiver eligible, witness test not required. 2 of 6 arrays are not carried (Darnwick Elementary — Arvexa PV-750; Holcott Public Library — Selvix '
     'SV-720, superseded-edition listing only) — witness test required. The batch-level “waiver eligible” pre-mark copied forward on the Darnwick '
     'checklist (municipal school-district batch 2025-06) is invalid on this record because Arvexa PV-750 is not on the current CEL edition; '
     'Standards Engineering is to correct the disposition at waiver date.', bold=True)
para('The waiver disposition itself remains with Standards Engineering; a positive eligibility determination is necessary but not sufficient for a waiver '
     '(ENG-PRC-014 Rev 3 §4.1). This package makes no waiver decision.', italic=True, size=10)

# ============ SECTION 3: WITNESS TEST PACKAGE ============
heading('3. Witness test package — arrays not carried on CEL-2025-Q2', 1)
para('The following arrays require an on-site witness test before PTO. Tests are performed per IEEE 1547.1 and include, at minimum, the '
     'protective-function trip tests, the anti-islanding test, and the ride-through verifications specified in DIS-01 Rev 4 §6 (Category 2, '
     '500 kW – 1 MW export sites; Table 5-1).')

def array_block(title_text, basis_lines, test_lines, perform_lines, witness_lines, file_lines):
    heading(title_text, 2)
    for b in basis_lines:
        bullet(b, bold_prefix='Basis: ')
    for t in test_lines:
        bullet(t, bold_prefix='Test: ')
    bullet(perform_lines, bold_prefix='Performed by: ')
    bullet(witness_lines, bold_prefix='Witnessed by: ')
    for f in file_lines:
        bullet(f, bold_prefix='On file first: ')

array_block(
    '3.1 Darnwick Elementary School Array — Arvexa PV-750 (640 kW) — NOT CARRIED',
    ['Installed inverter Arvexa PV-750 does not appear on CEL-2025-Q2; no Arvexa model appears on any CEL edition on file. ENG-PRC-014 Rev 3 §3: '
     'equipment not carried on the current CEL edition requires an on-site witness test before PTO.'],
    ['Protective-function trip tests per IEEE 1547.1: undervoltage (27), overvoltage (59), underfrequency (81U), overfrequency (81O), including trip '
     'and reconnect thresholds (DIS-01 Rev 4 §6, Table 5-1 Category 2).',
     'Anti-islanding function test per IEEE 1547.1.',
     'Voltage/frequency ride-through verification per the IEEE 1547-2018 category profile (Category II) and approved settings sheet (DIS-01 Rev 4 §6).'],
    'Customer or the customer’s commissioning agent — supplies the test plan, calibrated instrumentation, and qualified personnel to operate the equipment (ENG-PRC-014 Rev 3 §4.2).',
    'Alleniom Utilities witness engineer (commissioning) — observes, records, and dispositions the test (ENG-PRC-014 Rev 3 §4.2). Scheduling coordinated by the commissioning coordinator.',
    ['Completed commissioning checklist marked “witness test required,” recording the CEL-2025-Q2 edition identifier consulted and the Arvexa PV-750 non-listing (§4.1).',
     'Customer test plan; calibrated instrument identifiers; names of qualified operators.',
     "Manufacturer's certificate of conformance, factory test report, or equivalent evidence supporting any CEL listing relied upon (none exists for Arvexa PV-750 on CEL-2025-Q2 — document the gap).",
     'Correspondence with the customer/commissioning agent on scheduling, deferrals, or test-plan negotiation (§4.3).'],
)

array_block(
    '3.2 Holcott Public Library Array — Selvix SV-720 (510 kW) — NOT CARRIED',
    ['Installed inverter Selvix SV-720 appears only on superseded CEL-2024-Q4 (published 10/31/2024); it was removed from CEL-2025-Q2. ENG-PRC-014 '
     'Rev 3 §3 corollaries 3 and 5: a prior-edition listing confers no waiver eligibility once the successor edition takes effect, and the CEL edition in '
     'force on the waiver date is the sole reference.'],
    ['Protective-function trip tests per IEEE 1547.1: undervoltage (27), overvoltage (59), underfrequency (81U), overfrequency (81O), including trip '
     'and reconnect thresholds (DIS-01 Rev 4 §6, Table 5-1 Category 2).',
     'Anti-islanding function test per IEEE 1547.1.',
     'Voltage/frequency ride-through verification per the IEEE 1547-2018 category profile (Category II) and approved settings sheet (DIS-01 Rev 4 §6).'],
    'Customer or the customer’s commissioning agent — supplies the test plan, calibrated instrumentation, and qualified personnel to operate the equipment (ENG-PRC-014 Rev 3 §4.2).',
    'Alleniom Utilities witness engineer (commissioning) — observes, records, and dispositions the test (ENG-PRC-014 Rev 3 §4.2). Scheduling coordinated by the commissioning coordinator.',
    ['Completed commissioning checklist marked “witness test required,” recording the CEL-2025-Q2 edition identifier consulted and the Selvix SV-720 non-listing (§4.1); the cover-sheet footnote citing CEL-2024-Q4 is informational only and does not extend eligibility.',
     'Customer test plan; calibrated instrument identifiers; names of qualified operators.',
     "Manufacturer's certificate of conformance, factory test report, or equivalent evidence supporting any CEL listing relied upon (none exists for Selvix SV-720 on CEL-2025-Q2 — document the gap).",
     'Correspondence with the customer/commissioning agent on scheduling, deferrals, or test-plan negotiation (§4.3).'],
)

para('Common conditions (both arrays): the witness test is not deferrable to a post-PTO date under any circumstance, and PTO is not to be issued '
     'conditionally against a future witness test (ENG-PRC-014 Rev 3 §4.2). Where the test cannot be scheduled before the applicant’s targeted '
     'energization date, the facility remains without PTO. In addition, PTO remains withheld for all sites until live telemetry is confirmed by the SOC '
     'per TCS-02 §5 (telemetry provisioning is pending on both arrays — RTU not yet allocated/installed), independent of the witness test.')

# ============ SECTION 4: SOC RELEASE ============
heading('4. Arrays the System Operations Center can be asked to release (record as of 07/14/2025)', 1)
para('SOC may be asked to release (issue PTO for) an array only where live telemetry to the SOC is confirmed (TCS-02 §5) and a signed witness-test '
     'disposition or a signed waiver disposition supported by a §4.1 eligibility determination against CEL-2025-Q2 is on file (ENG-PRC-014 §4.3). '
     'SOC does not sequence equipment and confirms live telemetry at the moment PTO is requested.')
make_table(
    ['Array', 'Telemetry status (07/14/2025)', 'CEL carriage', 'Release posture', 'Condition to release'],
    [
        ['Lockmere Middle School Array (PXA-2024-0793)', 'Live — RTU RTU-LKM-171-04 installed 06/12/2025; end-to-end SCADA verified with SOC 06/17/2025 (TKT-25-04188); live points continuously since 06/17/2025 15:20',
         'Carried (TE-180K on CEL-2025-Q2)', 'May be asked to release', 'Standards Engineering signed waiver disposition'],
        ['Marden Falls WRF Array', 'Live — utility-owned RTU installed and provisioned; SCADA points verified end-to-end with SOC per TCS-02 §5',
         'Carried (SM-245K-3P on CEL-2025-Q2)', 'May be asked to release', 'Standards Engineering signed waiver disposition'],
        ['Cravenwood High School Array (PXA-2024-0779)', 'Pending — RTU delivery scheduled per DER Program equipment queue',
         'Carried', 'Not releasable yet', 'Live telemetry to SOC + signed waiver disposition'],
        ['Tresbay Community Center Array (PXA-2025-0061)', 'Pending — RTU awaiting delivery; SCADA point list issued',
         'Carried', 'Not releasable yet', 'Live telemetry to SOC + signed waiver disposition'],
        ['Darnwick Elementary School Array', 'Pending — RTU allocation not yet scheduled',
         'Not carried', 'Not releasable', 'Witness test completed + signed witness-test disposition + live telemetry'],
        ['Holcott Public Library Array', 'Pending — RTU allocation pending; end-to-end follows RTU energization',
         'Not carried', 'Not releasable', 'Witness test completed + signed witness-test disposition + live telemetry'],
    ],
    widths=[1.15, 1.85, 0.85, 0.95, 2.2], fontsize=8
)

# ============ SECTION 5: CASE TRACKING ============
heading('5. Case tracking actions (logged on the case)', 1)
para('Scheduling items and the batch determination have been logged on the case tracking record (DER Program Office case log sheet added to the '
     '07/14/2025 Active Queue export, “Municipal Case Log 2025-06”):')
make_table(
    ['Action', 'Detail'],
    [
        ['Scheduling item SI-DAR-01', 'Darnwick Elementary School Array — schedule on-site witness test; basis: Arvexa PV-750 not on CEL-2025-Q2; tests per §3.1; performed by customer/commissioning agent; witnessed by Alleniom witness engineer; file items per §3.1.'],
        ['Scheduling item SI-HOL-01', 'Holcott Public Library Array — schedule on-site witness test; basis: Selvix SV-720 not on CEL-2025-Q2 (CEL-2024-Q4 listing delisted); tests per §3.2; performed by customer/commissioning agent; witnessed by Alleniom witness engineer; file items per §3.2.'],
        ['Batch determination recorded on the case', 'All six arrays in scope on 07/14/2025; four carried/waiver eligible; two not carried/witness test required (Darnwick, Holcott). Determinations cited to CEL-2025-Q2, ENG-PRC-014 Rev 3, DIS-01 Rev 4, TCS-02 §5.'],
        ['Case closure', 'Closed — consistent: the arrays named in the witness-test package {Darnwick Elementary School Array, Holcott Public Library Array} agree with the scheduling items standing on the case {SI-DAR-01, SI-HOL-01}; 2 = 2, no variance. Closed 07/14/2025.'],
    ],
    widths=[1.7, 5.3]
)
para('Deterministic verification: the accompanying check script verify_municipal_batch.py (29 checks, 0 failed) confirms each carriage determination '
     'against CEL-2025-Q2 / CEL-2024-Q4, confirms all six arrays are absent from withdrawal, abnormality-hold, and standards-conflict logs and the SOC '
     'PTO-hold log, and confirms package/scheduling-item agreement.', italic=True, size=10)

# ============ SECTION 6: LIMITATIONS ============
heading('6. Limitations and contingencies', 1)
bullet('The waiver disposition itself stays with Standards Engineering and is not made by this package; this package issues the carriage call only.')
bullet('The record is fixed as of 07/14/2025, before the 08/15/2025 Alleron Municipal League response (RA-2025-07-01 §2). The League response may '
       'affect subsequent dispositions but does not alter this batch determination.')
bullet('CEL-2025-Q3 is planned for 07/31/2025 (CEL front matter). Any republication before the waiver date would change the controlling edition per '
       'ENG-PRC-014 Rev 3 §3 corollary 5.')
bullet('PTO for all six arrays remains subject to live telemetry confirmed by the SOC under TCS-02 §5; there is no interim provision.')

para('')
para('Prepared by: DER Program Office — Commissioning / Standards Engineering liaison', bold=True)
para('Record date: 07/14/2025 · Distribution: Standards Engineering; DER Program Office; System Operations Center; Regulatory Affairs (for the 08/15/2025 League response record)', size=9.5, italic=True)

out = '/filesystem/Commissioning/Municipal/Municipal_Witness_Test_Package.docx'
doc.save(out)
print('Saved', out)