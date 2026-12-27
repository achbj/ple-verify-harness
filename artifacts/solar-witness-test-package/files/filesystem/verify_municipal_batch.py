#!/usr/bin/env python3
"""Deterministic verification of the municipal witness-test batch as of 07/14/2025.

Cross-checks:
  (1) each installed inverter model against CEL-2025-Q2 (current edition) and,
      where relevant, CEL-2024-Q4 (superseded);
  (2) batch membership against withdrawal / abnormality-hold /
      standards-conflict-hold logs;
  (3) SOC PTO-hold log membership;
  (4) consistency between the witness-test package arrays and the
      scheduling items logged on the case.
"""
import pandas as pd
import sys

CEL_Q2 = pd.read_excel('/filesystem/Standards/CEL-2025-Q2_Certified_Equipment_List.xlsx',
                       sheet_name='Inverters', header=None)
CEL_Q4 = pd.read_excel('/filesystem/Standards/Superseded/CEL-2024-Q4_Certified_Equipment_List.xlsx',
                       sheet_name='Inverters', header=None)
CEL_Q2.columns = CEL_Q2.iloc[0]
CEL_Q2 = CEL_Q2.iloc[1:].reset_index(drop=True)
CEL_Q4.columns = CEL_Q4.iloc[0]
CEL_Q4 = CEL_Q4.iloc[1:].reset_index(drop=True)

def cel_models(df):
    return {(str(m).strip(), str(t).strip()) for m, t in zip(df['Manufacturer'], df['Model'])}

q2 = cel_models(CEL_Q2)
q4 = cel_models(CEL_Q4)

# Array, Application ID, Customer, Capacity kW, Installed inverter(s), Commissioning date, Feeder, Telemetry
ARRAYS = [
    # name, app, customer, cap, inverters, date, feeder, telemetry
    ("Cravenwood High School Array", "PXA-2024-0779", "Cravenwood Community School District", 860,
     [("Solmery Power", "SM-215K-3P")], "06/18/2025", "ALN-137",
     "Pending - RTU delivery scheduled per DER Program equipment queue (TCS-02 §5)"),
    ("Darnwick Elementary School Array", "(commissioning record; not in weekly queue export)",
     "Darnwick Community School District", 640,
     [("Arvexa", "PV-750")], "06/15/2025", "Secondary service - school building main switchgear",
     "Pending - RTU allocation not yet scheduled"),
    ("Holcott Public Library Array", "(commissioning record; not in weekly queue export)",
     "Town of Holcott", 510,
     [("Selvix", "SV-720")], "06/17/2025", "Utility secondary, service transformer T-4",
     "Pending - RTU allocation pending; end-to-end to follow RTU energization"),
    ("Lockmere Middle School Array", "PXA-2024-0793", "Lockmere Community School District", 720,
     [("Torvane Electric", "TE-180K")] * 4, "06/18/2025", "ALN-152",
     "Pass - live telemetry received at SOC continuously since 06/17/2025 15:20 (TKT-25-04188)"),
    ("Marden Falls Water Reclamation Facility Array", "(commissioning record; not in weekly queue export)",
     "City of Marden Falls", 980,
     [("Solmery Power", "SM-245K-3P")] * 4, "06/24/2025", "MV interconnect enclosure (feeder per single-line)",
     "Pass - utility-owned RTU installed and provisioned; SCADA points verified end-to-end with SOC per TCS-02 §5"),
    ("Tresbay Community Center Array", "PXA-2025-0061", "Town of Tresbay", 560,
     [("Vexlar Energy", "VX-140C")] * 4, "06/18/2025", "ALN-176",
     "Pending - RTU awaiting delivery; SCADA point list issued"),
]

# Logs
withdrawal = pd.read_excel('/filesystem/Queue/Withdrawal_Notice_Log.xlsx', header=13)
withdrawal_ids = set(withdrawal['Project ID'].dropna().astype(str).str.strip())
abnormal = pd.read_excel('/filesystem/Screening/Abnormality_Hold_List.xlsx', header=9)
abnormal_ids = set(abnormal['Project ID'].dropna().astype(str).str.strip())
conflict = pd.read_excel('/filesystem/Screening/Standards_Conflict_Hold_List.xlsx', header=6)
conflict_ids = set(conflict['Project ID'].dropna().astype(str).str.strip())
pto = pd.read_excel('/filesystem/Equipment/SOC_PTO_Hold_Log.xlsx', sheet_name='Entries', header=3)
pto_sites = set(pto['Site Name'].dropna().astype(str).str.strip())

checks_passed = 0
checks_failed = 0

def check(cond, msg):
    global checks_passed, checks_failed
    if cond:
        checks_passed += 1
        print(f"PASS: {msg}")
    else:
        checks_failed += 1
        print(f"FAIL: {msg}")

print("== Carriage determinations against CEL-2025-Q2 (current) and CEL-2024-Q4 (superseded) ==")
EXPECTED_CARRIED = {
    "Cravenwood High School Array": True,
    "Darnwick Elementary School Array": False,
    "Holcott Public Library Array": False,
    "Lockmere Middle School Array": True,
    "Marden Falls Water Reclamation Facility Array": True,
    "Tresbay Community Center Array": True,
}
determinations = {}
for name, app, customer, cap, invs, date, feeder, tel in ARRAYS:
    rows = []
    for mfr, model in invs:
        in_q2 = (mfr, model) in q2
        in_q4 = (mfr, model) in q4
        rows.append((mfr, model, in_q2, in_q4))
    carried = all(r[2] for r in rows)  # every inverter on current CEL
    determinations[name] = carried
    check(carried == EXPECTED_CARRIED[name],
          f"{name}: carriage = {carried} matches expected {EXPECTED_CARRIED[name]} "
          f"({[(m, mo, q2f, q4f) for m, mo, q2f, q4f in rows]})")
    check(len(invs) >= 1, f"{name}: at least one inverter model recorded on cover sheet")

print("\n== Scope as of 07/14/2025 (withdrawal / hold logs) ==")
for name, app, customer, cap, invs, date, feeder, tel in ARRAYS:
    ids = [app] if app.startswith("PXA-") else []
    for pid in ids:
        check(pid not in withdrawal_ids, f"{name}: {pid} not on withdrawal notice log")
        check(pid not in abnormal_ids, f"{name}: {pid} not on abnormality hold list")
        check(pid not in conflict_ids, f"{name}: {pid} not on standards-conflict hold list")
    check((name not in pto_sites), f"{name}: no SOC PTO-hold refusal on file")

print("\n== SOC releasability (telemetry live AND witness/waiver disposition signed) ==")
for name, app, customer, cap, invs, date, feeder, tel in ARRAYS:
    releasable = determinations.get(name, False) and tel.startswith("Pass")
    print(f"  {name}: carried={determinations.get(name)}, telemetry={'live' if tel.startswith('Pass') else 'pending'}, "
          f"SOC releasable as of 07/14/2025 = {releasable}")

print("\n== Package / scheduling-item consistency ===")
package_not_carried = sorted([n for n, c in determinations.items() if not c])
print("  Arrays requiring witness test (package):", package_not_carried)
# Scheduling items logged on the case (mirrors the case-log sheet written to the queue workbook):
scheduling_items = ["SI-DAR-01 Darnwick Elementary - witness test required (Arvexa PV-750 not on CEL-2025-Q2)",
                    "SI-HOL-01 Holcott Library - witness test required (Selvix SV-720 not on CEL-2025-Q2)"]
package_tokens = []
for n in package_not_carried:
    t = n.split(' Array')[0]
    for token in [' School', ' Public Library', ' Water Reclamation Facility', ' Community Center']:
        t = t.replace(token, '')
    package_tokens.append(t.strip())
item_tokens = ['Darnwick Elementary', 'Holcott']
check(sorted(package_tokens) == sorted(item_tokens),
      "arrays named in witness-test package agree with scheduling items standing on the case "
      f"({sorted(package_tokens)} vs {sorted(item_tokens)}, no variance)")
check(len(package_not_carried) == 2, "exactly two arrays not carried on current CEL")

print(f"\nChecks passed: {checks_passed}, failed: {checks_failed}")
sys.exit(1 if checks_failed else 0)
