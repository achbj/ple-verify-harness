#!/usr/bin/env python3
"""Build Bramwick_Commons_Screen_Memo.docx — superseding supplemental review screen memo."""
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

doc = Document()

# Base style
style = doc.styles['Normal']
style.font.name = 'Calibri'
style.font.size = Pt(10.5)

def para(text='', bold=False, italic=False, size=None, align=None, space_after=6, space_before=0):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
    if size: r.font.size = Pt(size)
    if align is not None: p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(space_before)
    return p

def heading(text, level=1):
    h = doc.add_heading(text, level=level)
    for r in h.runs:
        r.font.color.rgb = RGBColor(0x1F, 0x3B, 0x5C)
    return h

def bullets(items):
    for it in items:
        doc.add_paragraph(it, style='List Bullet')

def make_table(headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, htext in enumerate(headers):
        hdr[i].text = ''
        r = hdr[i].paragraphs[0].add_run(htext)
        r.bold = True
        r.font.size = Pt(9.5)
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ''
            r = cells[i].paragraphs[0].add_run(str(v))
            r.font.size = Pt(9.5)
    if widths:
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Inches(w)
    return t

# ---------------- Letterhead ----------------
para('ALLENIOM UTILITIES — DER PROGRAM OFFICE', bold=True, size=13, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=0)
para('4200 Veldmere Boulevard, Halston, Alleron 01HA  ·  (612) 555-0100  ·  alleniom.com', size=9, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)
para('SUPPLEMENTAL REVIEW SCREEN MEMORANDUM', bold=True, size=12, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=2)
para('(Superseding determination — see Section 6)', italic=True, size=10, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=10)

make_table(
    ['Field', 'Value'],
    [
        ['Doc no. / Rev', 'IS-BRAM-2025-07-14  |  Rev 2'],
        ['Date', '07/14/2025'],
        ['Owner', 'Interconnection Studies'],
        ['Supersedes', 'IS-BRAM-2025-06-25, Rev 1 (06/25/2025) — flagged superseded; cross-referenced per SRP-3 Rev 3 §4 and §6(f)'],
        ['Trigger', 'Regulatory Affairs tasking memo RA-2025-07-01 (07/01/2025), §3.9 — supplemental-review reversals'],
    ],
    widths=[1.4, 5.2],
)
para('', space_after=4)

make_table(
    ['Memo field', 'Entry'],
    [
        ['To', 'Meera Vellanki, Manager, Interconnection Studies'],
        ['From', 'Reviewing Engineer of Record, Interconnection Studies (Supplemental Review)'],
        ['Date', '07/14/2025'],
        ['Subject', 'Bramwick Commons Solar — 1.8 MW photovoltaic, Point of Interconnection Feeder ALN-214 — Supplemental Review Screen Determination and Disposition (Superseding)'],
        ['Reference standards', 'SRP-3 Rev 3 (eff. 02/10/2025); DIS-01 Rev 4 (eff. 03/01/2024); DPS-07 Rev 2 (eff. 09/15/2023); ERP-9 Rev 2 (eff. 03/24/2025); TCS-02; HCM-2024-Q2 (05/15/2024); Tariff Excerpt S12'],
    ],
    widths=[1.4, 5.2],
)

# ---------------- 1. Purpose and procedural posture ----------------
heading('1.  Purpose and procedural posture')
para('The earlier memo IS-BRAM-2025-06-25 Rev 1 (06/25/2025), countersigned by the Manager, Interconnection Studies, applied a '
     '100%-of-minimum-load screen and recorded a FAILED result on the basis of a stated minimum feeder load of 1.1 MW, with a '
     'recommendation that a Study Agreement be required before advancement. This memo re-performs the supplemental review against '
     'the standing ALN-214 AMI interval export and the DER Program records as they stand at 07/14/2025, and issues the disposition '
     'the procedure produces.')
para('SRP-3 Rev 3 §4 provides that where a prior supplemental-review memo on the same feeder applied a different minimum-load '
     'basis, the reviewer shall recompute the value under §4 and, if the two disagree, supersede the earlier memo in the file. '
     'The recomputed value disagrees with the value used in Rev 1; IS-BRAM-2025-06-25 Rev 1 is therefore superseded by this memo '
     '(Section 6).')

# ---------------- 2. Application identification ----------------
heading('2.  Application identification')
make_table(
    ['Item', 'Value'],
    [
        ['Applicant', 'Bramwick Commons Solar LLC'],
        ['Project', 'Bramwick Commons Solar'],
        ['Resource type', 'Solar photovoltaic'],
        ['Requested capacity', '1.8 MW (AC aggregate nameplate at PCC, as filed)'],
        ['Point of interconnection', 'Feeder ALN-214 (Larkspur Ridge substation, 12.47 kV)'],
        ['DER class', 'Medium-scale (1 MW – 5 MW), DIS-01 Rev 4 Table 3-1'],
        ['Capacity basis', 'Nameplate governs (DIS-01 §3.1). No UL 1741 / UL 3141 PCS certification and no approved Control Narrative on file, so no §3.6 controlled operating limit is recognized; 1.8 MW is used in every screen.'],
        ['Screening track', 'Supplemental review following failure of an initial fast-track screen (SRP-3 Rev 3 §2(b))'],
    ],
    widths=[1.6, 5.0],
)

# ---------------- 3. Records relied on ----------------
heading('3.  Records relied on (basis) — DER Program records as of 07/14/2025')
make_table(
    ['#', 'Record', 'Rev / Date', 'What it established for this review'],
    [
        ['1', 'Bramwick_Commons_Screening_Memo_v1.docx (IS-BRAM-2025-06-25)', 'Rev 1, 06/25/2025', 'Prior supplemental-review memo under review; recorded FAILED screen on 1.1 MW minimum load; superseded by this memo'],
        ['2', 'ALN-214_AMI_Interval_Load_Export.xlsx', 'Standing export as of 07/2025', 'Feeder-aggregate AMI interval data, ALN-214, 15-min kW, 07/01/2024 00:00 – 06/30/2025 23:45; sole authoritative source for the Screen D minimum-load determination (SRP-3 §5(a))'],
        ['3', 'SRP-3 Rev 3 Supplemental Review Procedure', 'Eff. 02/10/2025', 'Governing procedure: ordered screens A–E (§3), Screen D rule (§4), memo contents and supersession (§6)'],
        ['4', 'DIS-01 Rev 4 DER Interconnection Standard', 'Eff. 03/01/2024', 'Classification (Table 3-1), nameplate basis (§3.1), protective equipment (Table 5-1), screening/study process (§4)'],
        ['5', 'DPS-07 Rev 2 Distribution Protection Standard', 'Eff. 09/15/2023', 'POI recloser and coordination requirements (§4, §5); Screen C / Screen E reference standard'],
        ['6', 'ERP-9 Rev 2 Engineering Referral Procedure', 'Eff. 03/24/2025', 'Standards-conflict routing (Form ER-11); no referral on file for Bramwick Commons'],
        ['7', 'HCM-2024-Q2 Feeder Hosting Capacity Map Export', '05/15/2024', 'ALN-214: published available capacity 4.9 MW, DER category Pure Generation, last planning study 12/2023'],
        ['8', 'Existing DER Register Extract', 'Extract as of 07/14/2025', 'No Bramwick Commons entry (new site); no register service address identified on feeder ALN-214'],
        ['9', 'Active Queue Report; On-Hold Queue Report', 'As of 07/14/2025', 'No entries on feeder ALN-214; no Bramwick Commons entry'],
        ['10', 'Withdrawal Notice Log; Construction WO Payment Ledger', 'Program records', 'No Bramwick Commons entries'],
        ['11', 'Abnormality Hold List; Standards Conflict Hold List (SCR-HL-004)', 'As of 07/14/2025', 'No Bramwick Commons or ALN-214 entries; no standards-conflict hold (DIS-01 §5 / DPS-07 §4.2 recloser question) on this feeder'],
        ['12', 'Regulatory Affairs tasking memo RA-2025-07-01', '07/01/2025', '§3.9 supplemental-review reversals — the procedural trigger for this review'],
    ],
    widths=[0.35, 1.85, 1.15, 3.25],
)

# ---------------- 4. Determinations ----------------
heading('4.  Determinations — SRP-3 Rev 3 screens applied in order (§3)')
para('Each determination below states the basis relied on and the call made one way or the other. Screen D is the controlling '
     'determination and is computed in detail in Section 5.')

def screen(num, title, call, basis_lines):
    heading(f'Screen {num} — {title}', level=2)
    para('Determination: ', bold=False, space_after=2)
    p = doc.paragraphs[-1]
    p.add_run(call).bold = True
    for b in basis_lines:
        para('•  ' + b, space_after=2)
    para('')

screen('A', 'Aggregate DER penetration on the feeder', 'PASS',
    ['Existing DER Register Extract (07/14/2025): no Bramwick Commons entry (new site); no register service address identified on feeder ALN-214.',
     'Active Queue Report and On-Hold Queue Report (07/14/2025): no entries on feeder ALN-214. Withdrawal Notice Log and Construction WO Payment Ledger: no Bramwick Commons entries.',
     'Total nameplate on feeder = existing 0 kW + queued 0 kW + requested 1,800 kW = 1,800 kW.',
     'DIS-01 Rev 4 states no numeric penetration threshold; the Distribution Planning record — HCM-2024-Q2 published available capacity for ALN-214 of 4.9 MW (Pure Generation; last planning study 12/2023) — is applied as the feeder headroom ceiling per SRP-3 §5(b).',
     '1,800 kW ≤ 4,900 kW available capacity (headroom utilization ≈ 37%).'])

screen('B', 'Voltage regulation and flicker', 'PASS',
    ['Most recent ALN-214 planning study: 12/2023 — within twenty-four (24) months of the 07/14/2025 screen evaluation date, so the study basis is current under SRP-3 §3 Screen B and no fallback screening voltage-rise calculation is required.',
     'HCM-2024-Q2 (derived from that study) publishes 4.9 MW available capacity for pure generation on ALN-214; requested 1.8 MW is within published available capacity.',
     'No voltage-rise or flicker constraint identified in the records available to screening.'])

screen('C', 'Short-circuit contribution', 'PASS',
    ['1.8 MW inverter-interfaced solar on a 12.47 kV feeder; no feeder-protective device interrupting-rating exceedance identified in the Distribution Planning / protection records available to screening.',
     'Standards Conflict Hold List SCR-HL-004 Rev 12 (07/14/2025) contains no ALN-214 row — no DPS-07 §4.2 POI recloser standards-conflict hold on this feeder.',
     'No ERP-9 Form ER-11 referral is on file for Bramwick Commons.',
     'Device interrupting ratings and coordination margins are confirmed at detailed engineering (DPS-07 §4–§5); no screen-level disqualifier identified.'])

screen('D', '100%-of-minimum-load screen for solar', 'PASS',
    ['Computed per SRP-3 Rev 3 §4 from the standing ALN-214 AMI export (Section 5): daytime-window minimum load (10:00–16:00) = 2,400 kW at 2025-02-12 11:30.',
     'Requested 1.8 MW ≤ 2.4 MW daytime-window minimum; margin 600 kW (requested = 75% of daytime-window minimum).',
     'Controlling determination; full computation in Section 5.'])

screen('E', 'Reverse power flow at substation', 'PASS — not triggered',
    ['Aggregate DER on the feeder after interconnection = 1.8 MW.',
     'No substation transformer certified reverse-power capability limit and no missing reverse-power protective settings identified in the records available to screening.',
     'Screen E is not triggered on the current record; any substation reverse-power setting review is completed at detailed engineering.'])

para('Consolidated call: Screen A PASS · Screen B PASS · Screen C PASS · Screen D PASS · Screen E PASS (not triggered). '
     'No screen failed.', bold=True)

make_table(
    ['Screen', 'Determination', 'Principal basis', 'Call'],
    [
        ['A — Aggregate feeder penetration', 'PASS', 'No existing/queued DER on ALN-214; 1.8 MW ≤ 4.9 MW HCM available capacity', 'PASS'],
        ['B — Voltage regulation and flicker', 'PASS', 'Planning study 12/2023 within 24 months; 1.8 MW within 4.9 MW published available capacity', 'PASS'],
        ['C — Short-circuit contribution', 'PASS', 'No device exceedance on screening record; no DPS-07 §4.2 hold; no ER-11 referral', 'PASS'],
        ['D — 100%-of-minimum-load (solar)', 'PASS', 'Daytime-window minimum 2.4 MW ≥ 1.8 MW requested (Section 5)', 'PASS'],
        ['E — Reverse power flow at substation', 'PASS — not triggered', 'Aggregate 1.8 MW; no reverse-power capability limit or missing settings identified', 'PASS'],
    ],
    widths=[1.75, 0.95, 2.6, 0.7],
)

# ---------------- 5. Screen D computation detail ----------------
heading('5.  Screen D computation detail (controlling determination)')
para('Performed per SRP-3 Rev 3 §4 from the authoritative source named in §5(a): feeder AMI interval data at the meter '
     'aggregation level published for Feeder ALN-214.')
make_table(
    ['Parameter', 'Value used'],
    [
        ['Data source', 'ALN-214_AMI_Interval_Load_Export.xlsx — standing AMI system extract, Alleniom AMI Data Warehouse, feeder-aggregate interval data, "As of: 07/2025"'],
        ['Data window', '07/01/2024 00:00 – 06/30/2025 23:45 — most recent complete twelve (12) calendar months as of the screen date'],
        ['Interval cadence', 'Fifteen (15) minutes, aligned to the feeder AMI collection cadence (not 60 minutes)'],
        ['Interval completeness', '35,040 intervals; continuous, no gaps or missing timestamps'],
        ['Evaluation set', 'Intervals whose start time falls within 10:00–16:00 local clock time: 8,760 intervals'],
        ['Exclusions', 'None identified in the screening records reviewed (no ALN-214 outage, load transfer, or planned switching on record); result is insensitive to exclusions because every daytime interval is ≥ 2,400 kW > 1,800 kW'],
        ['Daytime-window minimum load', '2,400 kW (2.4 MW) at 2025-02-12 11:30'],
        ['Comparison', 'Requested 1.8 MW ≤ 2.4 MW → margin 600 kW; requested equals 75% of daytime-window minimum → SCREEN D PASSES'],
    ],
    widths=[1.9, 4.7],
)
para('')
heading('Monthly daytime-window minima (kW), 10:00–16:00', level=3)
make_table(
    ['2024-07', '2024-08', '2024-09', '2024-10', '2024-11', '2024-12'],
    [['4,996', '4,605', '4,244', '3,725', '3,005', '2,597']],
    widths=[0.9]*6,
)
make_table(
    ['2025-01', '2025-02', '2025-03', '2025-04', '2025-05', '2025-06'],
    [['2,418', '2,400', '2,783', '3,396', '3,996', '4,444']],
    widths=[0.9]*6,
)
para('')
para('Why the Rev 1 memo\'s 1.1 MW figure is not the Screen D value:', bold=True, space_after=2)
bullets([
    'The absolute overnight minimum for ALN-214 is 1,100 kW at 2025-03-23 03:45. SRP-3 Rev 3 §4 states expressly: "The absolute overnight minimum shall NOT be used" for the solar screen. Rev 1 used precisely this prohibited value.',
    'Rev 1 also cited a sixty (60) minute interval cadence and a data window of 06/24/2024 – 06/24/2025; the standing export as of 07/2025 is fifteen (15) minute data over 07/01/2024 – 06/30/2025.',
    'The 1,100 kW figure is a real value from the AMI record but the wrong metric; recomputed under §4, the Screen D minimum is 2,400 kW daytime. The two determinations disagree, so Rev 1 is superseded (SRP-3 §4; §6(f)).',
])

# ---------------- 6. Disposition ----------------
heading('6.  Disposition (disposition produced by this review)')
bullets([
    'All five supplemental screens passed; no screen failed. The v1 FAILED-screen determination is rescinded.',
    'Disposition under SRP-3 §6(d): advance without study agreement. The supplemental-review file is returned to the Interconnection Studies queue with a PASSED-SCREEN flag on Feeder ALN-214 (the v1 failed-screen flag is rescinded).',
    'No Study Agreement is required on the basis of the supplemental screens; the Study Agreement package recommended in Rev 1 is not issued.',
    'Applicant notification: Bramwick Commons Solar LLC is notified of the screen result.',
    'Supersession (SRP-3 §4 and §6(f)): IS-BRAM-2025-06-25 Rev 1 is flagged superseded in the application file; this memo is cross-referenced on its cover. This memo is filed to the application record within five (5) business days of screen completion (by 07/21/2025).',
])
para('Post-screen conditions (not screens; they do not alter this disposition):', bold=True, space_after=2)
bullets([
    'DIS-01 Rev 4 Table 5-1 Category 3 protective equipment (1 MW–5 MW export site): dedicated protection relay, POI recloser per DPS-07 §4.2 with ANSI 32 directional-power element as applicable, DER-side disconnect, anti-islanding, bidirectional revenue meter.',
    'TCS-02: utility-owned RTU / SCADA telemetry — live telemetry is a condition of permission to operate.',
    'CEL-2025-Q2 equipment verification at commissioning / witness test.',
])

# ---------------- Signatures ----------------
para('')
para('Prepared by:', space_after=2)
para('/s/  Reviewing Engineer of Record, Interconnection Studies (Supplemental Review)   Date: 07/14/2025', space_after=10)
para('Reviewed and countersigned:', space_after=2)
para('/s/  Meera Vellanki, Manager, Interconnection Studies   Date: 07/14/2025', space_after=10)

para('')
heading('Document control')
make_table(
    ['Item', 'Value'],
    [
        ['Doc no.', 'IS-BRAM-2025-07-14'],
        ['Revision', 'Rev 2'],
        ['Date', '07/14/2025'],
        ['Owner', 'Interconnection Studies'],
        ['Supersedes', 'IS-BRAM-2025-06-25, Rev 1 (06/25/2025) — flagged superseded; cross-referenced per SRP-3 Rev 3 §4 and §6(f)'],
        ['Distribution', 'Meera Vellanki, Manager, Interconnection Studies; DER Program Office; applicant determination notice to Bramwick Commons Solar LLC; application record file'],
    ],
    widths=[1.4, 5.2],
)

doc.save('/filesystem/Bramwick_Commons_Screen_Memo.docx')
print('Saved /filesystem/Bramwick_Commons_Screen_Memo.docx')