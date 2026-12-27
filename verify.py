# Copyright 2026 Google LLC and PLE Verify Harness Contributors
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Verification gates, counterfactual snapshots, world action checks, and independent review."""

from __future__ import annotations

import dataclasses
import json
import re
import shlex
from typing import Any, Awaitable, Callable

import tools

EXCEL_ERRORS = (
    "#REF!",
    "#DIV/0!",
    "#VALUE!",
    "#NAME?",
    "#N/A",
    "#NUM!",
    "#NULL!",
)

PATH_CANDIDATE_RE = re.compile(r"(/(?:app|filesystem)/[^\s\"'`,;)]+)")
DELIVERABLE_EXT_RE = re.compile(
    r"(/(?:app|filesystem)/[^\s\"'`,;)\]]+\.(?:zip|py|ifc|xlsx|docx|pdf|dxf|json|csv|md|txt|yaml|yml))"
)


def extract_requested_deliverables(instruction: str) -> list[str]:
  """Extracts explicit deliverable target paths named in the task instruction."""
  found: list[str] = []
  for match in DELIVERABLE_EXT_RE.finditer(instruction or ""):
    path = match.group(1).rstrip(".")
    # Check nearby context for delivery/output intent rather than input reads.
    start = max(0, match.start() - 100)
    ctx = (instruction or "")[start : match.start()].lower()
    if (
        "/output/" in path
        or "/submission/" in path
        or path.endswith("submission.zip")
        or any(
            k in ctx
            for k in (
                "write ",
                "deliver",
                "output ",
                "save ",
                "submit",
                "create ",
                "produce ",
                "export ",
                "generate ",
            )
        )
    ):
      if path not in found:
        found.append(path)
  return found


DISCOVER_MODIFIED_SCRIPT = r"""
import json, os, sys

marker = sys.argv[1]
explicit = json.loads(sys.argv[2])
try:
    start_mtime = os.path.getmtime(marker)
except OSError:
    start_mtime = 0.0

SKIP = {".git", "node_modules", "__pycache__", ".venv", ".apps_data", ".cache"}
roots = []
for cand in [os.getcwd(), "/filesystem", "/app/output", "/app/files"]:
    if os.path.isdir(cand):
        rp = os.path.realpath(cand)
        if rp not in [os.path.realpath(r) for r in roots]:
            roots.append(cand)

found = set(explicit)
if start_mtime > 0.0:
    for root in roots:
        for cur, dirs, names in os.walk(root):
            dirs[:] = [d for d in dirs if d not in SKIP]
            for fn in names:
                if fn.startswith(".") or fn.endswith(".pyc"):
                    continue
                p = os.path.join(cur, fn)
                try:
                    st = os.stat(p)
                except OSError:
                    continue
                if st.st_mtime >= start_mtime - 0.5:
                    found.add(p)

print(json.dumps(sorted(found)))
"""


async def discover_deliverable_files(toolbox: tools.ToolBox) -> list[str]:
  """Finds files written via write_file/edit_file OR created inside bash since task start."""
  explicit = [
      f
      for f in toolbox.state.touched_files
      if not f.startswith(tools.SCRATCH_ROOT)
  ]
  cmd = (
      f"python3 -c {shlex.quote(DISCOVER_MODIFIED_SCRIPT)}"
      f" {shlex.quote(toolbox.state.start_marker_path)}"
      f" {shlex.quote(json.dumps(explicit))}"
  )
  res = await toolbox.session.exec(cmd, timeout_sec=30)
  if res["exit_code"] == 0:
    try:
      discovered = json.loads(res["output"].strip().splitlines()[-1])
      if isinstance(discovered, list):
        return [
            p for p in discovered if isinstance(p, str) and not p.startswith(tools.SCRATCH_ROOT)
        ]
    except (ValueError, IndexError):
      pass
  return explicit


@dataclasses.dataclass
class VerificationReport:
  """Results of zero token deterministic deliverable and state checks."""

  ok: bool
  critical_issues: list[str]
  warnings: list[str]
  files_checked: list[str]

  def format_for_worker(self) -> str:
    lines = ["Deterministic pre completion verification found concrete issues:"]
    for i, issue in enumerate(self.critical_issues, 1):
      lines.append(f"{i}. [CRITICAL] {issue}")
    for w in self.warnings:
      lines.append(f"- [WARNING] {w}")
    lines.append(
        "\nFix all critical issues, verify the affected files directly, then"
        " provide your updated final summary."
    )
    return "\n".join(lines)


def _extract_paths(obj: Any) -> list[str]:
  found: list[str] = []
  if isinstance(obj, str):
    for match in PATH_CANDIDATE_RE.findall(obj):
      if match not in found:
        found.append(match)
  elif isinstance(obj, dict):
    for v in obj.values():
      for p in _extract_paths(v):
        if p not in found:
          found.append(p)
  elif isinstance(obj, list):
    for item in obj:
      for p in _extract_paths(item):
        if p not in found:
          found.append(p)
  return found


async def check_consequential_action(
    toolbox: tools.ToolBox,
    server_name: str,
    tool_name: str,
    arguments: dict[str, Any],
    tier: str,
) -> str | None:
  """Pre action readiness gate for consequential world application mutations.

  Returns an error string to block execution when a safeguard triggers, or None
  when execution is permitted.
  """
  if tier != "consequential_action":
    return None

  fp = tools.action_fingerprint(server_name, tool_name, arguments)
  existing = toolbox.state.actions.get(fp)
  if existing is not None and existing.status in ("confirmed", "uncertain"):
    return (
        f"blocked (PRE ACTION GATE fp={fp}): `{server_name}__{tool_name}` with"
        f" identical arguments already has status={existing.status}. Query"
        " application history or sent records before taking further action to"
        " avoid duplicate issuance."
    )

  # Check that any local container file paths referenced in the payload exist and are non empty.
  candidate_paths = _extract_paths(arguments)
  if candidate_paths:
    probe_script = (
        "import json, os, sys\n"
        "paths = json.loads(sys.argv[1])\n"
        "bad = []\n"
        "for p in paths:\n"
        "    if not os.path.exists(p):\n"
        "        bad.append(f'{p}: missing')\n"
        "    elif os.path.isfile(p) and os.path.getsize(p) == 0:\n"
        "        bad.append(f'{p}: empty file')\n"
        "print(json.dumps(bad))\n"
    )
    cmd = (
        f"python3 -c {shlex.quote(probe_script)}"
        f" {shlex.quote(json.dumps(candidate_paths))}"
    )
    res = await toolbox.session.exec(cmd, timeout_sec=15)
    if res["exit_code"] == 0:
      try:
        bad = json.loads(res["output"].strip().splitlines()[-1])
      except (ValueError, IndexError):
        bad = []
      if bad:
        return (
            "blocked (PRE ACTION GATE): referenced deliverable path(s) failed"
            f" readiness check before `{server_name}__{tool_name}`: "
            + "; ".join(bad)
        )
  return None


async def missing_requested_deliverables(
    toolbox: tools.ToolBox, requested: list[str]
) -> list[str]:
  """Returns requested deliverable paths that are missing, empty, or untouched starter templates."""
  if not requested:
    return []
  script = (
      "import json, os, sys\n"
      "marker, paths = sys.argv[1], json.loads(sys.argv[2])\n"
      "try:\n"
      "    start_mtime = os.path.getmtime(marker)\n"
      "except OSError:\n"
      "    start_mtime = 0.0\n"
      "missing = []\n"
      "for p in paths:\n"
      "    if not (os.path.isfile(p) and os.path.getsize(p) > 0):\n"
      "        missing.append(p)\n"
      "    elif start_mtime > 0.0 and os.path.getmtime(p) < start_mtime - 0.5:\n"
      "        missing.append(p)\n"
      "print(json.dumps(missing))\n"
  )
  cmd = (
      f"python3 -c {shlex.quote(script)}"
      f" {shlex.quote(toolbox.state.start_marker_path)}"
      f" {shlex.quote(json.dumps(requested))}"
  )
  res = await toolbox.session.exec(cmd, timeout_sec=15)
  if res["exit_code"] == 0:
    try:
      out = json.loads(res["output"].strip().splitlines()[-1])
      if isinstance(out, list):
        return [p for p in out if isinstance(p, str)]
    except (ValueError, IndexError):
      pass
  return list(requested)


async def snapshot_counterfactual(
    toolbox: tools.ToolBox, label: str = "v1"
) -> dict[str, Any]:
  """Saves a counterfactual copy of modified deliverables on first completion proposal."""
  snap_dir = f"{tools.SCRATCH_ROOT}/counterfactual_{label}"
  files = await discover_deliverable_files(toolbox)
  script = r"""
import json, os, shutil, sys

snap_dir = sys.argv[1]
files = json.loads(sys.argv[2])
max_total = 50 * 1024 * 1024
os.makedirs(snap_dir, exist_ok=True)
copied, skipped, total = [], [], 0
for p in files:
    if not os.path.isfile(p):
        skipped.append({"path": p, "reason": "missing"})
        continue
    sz = os.path.getsize(p)
    if total + sz > max_total:
        skipped.append({"path": p, "reason": "size_cap", "bytes": sz})
        continue
    dst = os.path.join(snap_dir, p.lstrip("/"))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(p, dst)
    copied.append({"path": p, "bytes": sz})
    total += sz
meta = {"snap_dir": snap_dir, "copied": copied, "skipped": skipped, "total_bytes": total}
with open(os.path.join(snap_dir, "manifest.json"), "w", encoding="utf-8") as fh:
    json.dump(meta, fh, indent=2)
print(json.dumps(meta))
"""
  cmd = (
      f"python3 -c {shlex.quote(script)} {shlex.quote(snap_dir)}"
      f" {shlex.quote(json.dumps(files))}"
  )
  res = await toolbox.session.exec(cmd, timeout_sec=60)
  if res["exit_code"] != 0:
    return {"ok": False, "error": res["output"][:300]}
  try:
    meta = json.loads(res["output"].strip().splitlines()[-1])
  except (ValueError, IndexError):
    return {"ok": False, "error": "invalid snapshot output"}
  await toolbox.session.log(
      json.dumps({"event": "counterfactual_snapshot", "label": label, **meta})
  )
  return {"ok": True, **meta}


DETERMINISTIC_CHECK_SCRIPT = r"""
import ast, csv, io, json, math, os, re, shutil, sys, zipfile

files = json.loads(sys.argv[1])
EXCEL_ERRORS = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!")
PLACEHOLDER_RE = re.compile(r"\b(TBD|TODO|PLACEHOLDER|INSERT\s+HERE|LOREM\s+IPSUM|XXX+)\b", re.I)
ENG_NUM_COL_RE = re.compile(
    r"(drop|ampacity|shear|moment|drift|deflect|cost|load|stress|flow|press|power|loss|ratio|util|voltage|current|capacity|force|sett|factor)",
    re.I,
)
critical = []
warnings = []
checked = []

# Discover workspace template .xlsx files (if any) for schema completeness checks.
template_schemas = {}
try:
    import openpyxl as _ox
    for root_cand in [os.getcwd(), "/filesystem", "/app/files"]:
        if not os.path.isdir(root_cand):
            continue
        for cur, dirs, names in os.walk(root_cand):
            dirs[:] = [d for d in dirs if d not in {".git", "__pycache__", ".venv", ".apps_data", "output", "submission"}]
            if os.path.basename(cur).lower() == "templates":
                for fn in names:
                    if fn.lower().endswith(".xlsx"):
                        tp = os.path.join(cur, fn)
                        try:
                            twb = _ox.load_workbook(tp, data_only=False, read_only=True)
                            key = fn.lower().replace("_template", "").replace("-template", "")
                            template_schemas[key] = list(twb.sheetnames)
                            twb.close()
                        except Exception:
                            pass
except Exception:
    pass

def check_table_sanity(label, headers, data_rows):
    if not data_rows:
        return
    # Scan for explicit placeholder strings.
    placeholder_hits = []
    for r_idx, row in enumerate(data_rows[:200], 1):
        for c_idx, val in enumerate(row):
            if isinstance(val, str) and PLACEHOLDER_RE.search(val):
                placeholder_hits.append(f"R{r_idx}C{c_idx + 1}={val[:30]!r}")
    if placeholder_hits:
        critical.append(f"{label}: placeholder text detected ({', '.join(placeholder_hits[:6])})")

    # Check numeric columns for NaN/Inf or suspicious constant values across >= 6 rows.
    if len(data_rows) >= 6:
        ncols = max((len(r) for r in data_rows), default=0)
        for c_idx in range(ncols):
            col_name = str(headers[c_idx]) if c_idx < len(headers) and headers[c_idx] is not None else ""
            nums = []
            for row in data_rows:
                if c_idx >= len(row):
                    continue
                v = row[c_idx]
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    if math.isnan(v) or math.isinf(v):
                        critical.append(f"{label}: non finite numeric value ({v}) in column {col_name or c_idx + 1}")
                        nums = []
                        break
                    nums.append(float(v))
                elif isinstance(v, str):
                    try:
                        fv = float(v.strip())
                        if math.isnan(fv) or math.isinf(fv):
                            critical.append(f"{label}: non finite numeric value ({v}) in column {col_name or c_idx + 1}")
                            nums = []
                            break
                        nums.append(fv)
                    except ValueError:
                        pass
            if len(nums) >= 6 and ENG_NUM_COL_RE.search(col_name):
                uniq = set(round(x, 6) for x in nums)
                if len(uniq) == 1 and next(iter(uniq)) != 0.0:
                    critical.append(
                        f"{label}: column {col_name!r} has identical constant value {nums[0]} across all {len(nums)} rows (possible placeholder or hardcoded stub)"
                    )

def check_csv_bytes(label, raw, basename=""):
    try:
        rows = list(csv.reader(io.StringIO(raw.decode("utf-8", "replace"))))
    except Exception as exc:
        critical.append(f"{label}: invalid csv ({exc})")
        return
    if len(rows) <= 1:
        critical.append(f"{label}: csv has <=1 row (empty or header only)")
        return
    data_rows = [r for r in rows[1:] if any(str(v).strip() for v in r)]
    check_table_sanity(label, rows[0], data_rows)
    if "register" in basename.lower():
        if len(data_rows) < 16:
            critical.append(
                f"{label}: constraint register has only {len(data_rows)} data row(s); extract every active governing hard and soft requirement from all project documents without citing superseded or cancelled documents"
            )
        elif len(data_rows) < 25:
            warnings.append(
                f"{label}: constraint register has {len(data_rows)} data rows; double check that every active requirement used in calculations is registered and no superseded documents are cited"
            )

def check_xlsx_bytes(label, raw, basename=""):
    try:
        import openpyxl
    except ImportError:
        return
    try:
        wb_val = openpyxl.load_workbook(io.BytesIO(raw), data_only=True, read_only=True)
        wb_frm = openpyxl.load_workbook(io.BytesIO(raw), data_only=False, read_only=True)
    except Exception as exc:
        critical.append(f"{label}: invalid xlsx workbook ({exc})")
        return

    base_key = basename.lower()
    if base_key in template_schemas:
        expected_sheets = template_schemas[base_key]
        missing_sheets = [s for s in expected_sheets if s not in wb_frm.sheetnames]
        if missing_sheets:
            critical.append(
                f"{label}: missing required template sheet(s): {', '.join(missing_sheets)}"
            )

    err_cells = []
    uncached_formulas = 0
    populated_sheets = {}
    for sheet_name in wb_frm.sheetnames:
        ws_f = wb_frm[sheet_name]
        ws_v = wb_val[sheet_name]
        non_empty_rows = 0
        headers = []
        data_rows = []
        for r_idx, (row_f, row_v) in enumerate(zip(ws_f.iter_rows(values_only=True), ws_v.iter_rows(values_only=True)), 1):
            if any(v is not None and str(v).strip() != "" for v in row_f):
                non_empty_rows += 1
                if not headers:
                    headers = list(row_f)
                else:
                    data_rows.append([vv if vv is not None else vf for vf, vv in zip(row_f, row_v)])
            for c_idx, (vf, vv) in enumerate(zip(row_f, row_v), 1):
                if isinstance(vv, str) and any(e in vv for e in EXCEL_ERRORS):
                    err_cells.append(f"{sheet_name}!R{r_idx}C{c_idx}={vv}")
                if isinstance(vf, str) and vf.startswith("=") and vv is None:
                    uncached_formulas += 1
        populated_sheets[sheet_name] = non_empty_rows
        check_table_sanity(f"{label}[{sheet_name}]", headers, data_rows)
    wb_val.close()
    wb_frm.close()
    if err_cells:
        critical.append(f"{label}: Excel formula error(s): {', '.join(err_cells[:10])}")
    empty_sheets = [s for s, n in populated_sheets.items() if n <= 1]
    if empty_sheets and len(populated_sheets) > 0:
        critical.append(
            f"{label}: workbook sheet(s) appear empty or header only (<=1 populated row): {', '.join(empty_sheets[:8])}"
        )
    if "register" in base_key and populated_sheets:
        data_count = max(0, max(populated_sheets.values()) - 1)
        if data_count < 16:
            critical.append(
                f"{label}: constraint register has only {data_count} data row(s); extract every active governing hard and soft requirement from all project documents without citing superseded or cancelled documents"
            )
        elif data_count < 25:
            warnings.append(
                f"{label}: constraint register has {data_count} data rows; double check that every active requirement used in calculations is registered and no superseded documents are cited"
            )
    if uncached_formulas > 0:
        lo = shutil.which("libreoffice") or shutil.which("soffice")
        hint = " (libreoffice is available to recalculate and save cached values)" if lo else ""
        warnings.append(f"{label}: {uncached_formulas} formula cell(s) have no cached evaluated value{hint}")

def check_one(path):
    if not os.path.exists(path):
        critical.append(f"{path}: recorded deliverable no longer exists")
        return
    if not os.path.isfile(path):
        return
    sz = os.path.getsize(path)
    checked.append(path)
    if sz == 0:
        critical.append(f"{path}: file is 0 bytes")
        return
    ext = os.path.splitext(path)[1].lower()
    base = os.path.basename(path)
    if ext == ".json":
        try:
            with open(path, "r", encoding="utf-8") as fh:
                json.load(fh)
        except Exception as exc:
            critical.append(f"{path}: invalid JSON ({exc})")
    elif ext == ".py":
        try:
            with open(path, "r", encoding="utf-8") as fh:
                ast.parse(fh.read(), filename=path)
        except SyntaxError as exc:
            critical.append(f"{path}: Python syntax error line {exc.lineno}: {exc.msg}")
    elif ext == ".csv":
        with open(path, "rb") as fh:
            check_csv_bytes(path, fh.read(), basename=base)
    elif ext == ".xlsx":
        with open(path, "rb") as fh:
            check_xlsx_bytes(path, fh.read(), basename=base)
    elif ext == ".docx":
        try:
            with zipfile.ZipFile(path) as zf:
                bad = zf.testzip()
                if bad is not None or "word/document.xml" not in zf.namelist():
                    critical.append(f"{path}: corrupt docx archive")
        except Exception as exc:
            critical.append(f"{path}: invalid docx ({exc})")
    elif ext == ".pdf":
        with open(path, "rb") as fh:
            head = fh.read(5)
        if head != b"%PDF-":
            critical.append(f"{path}: does not start with %PDF- header")
        elif sz < 1500:
            critical.append(f"{path}: PDF is only {sz} bytes (likely empty placeholder)")
    elif ext == ".md":
        if sz < 400 and ("design_basis" in base.lower() or "memo" in base.lower() or "report" in base.lower()):
            warnings.append(f"{path}: engineering document is very short ({sz} bytes)")
    elif ext == ".ifc":
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            head = fh.read(256)
        if "ISO-10303-21" not in head:
            critical.append(f"{path}: missing ISO-10303-21 IFC header")
    elif ext == ".zip":
        try:
            with zipfile.ZipFile(path) as zf:
                bad = zf.testzip()
                names = zf.namelist()
                if bad is not None:
                    critical.append(f"{path}: corrupt zip member {bad}")
                elif not names:
                    critical.append(f"{path}: zip archive is empty")
                else:
                    if any(m.startswith(("filesystem/", "app/")) for m in names):
                        warnings.append(
                            f"{path}: zip members include absolute style container prefixes ({names[0]}); verify whether deliverables belong at the zip root"
                        )
                    for member in names:
                        mext = os.path.splitext(member)[1].lower()
                        mbase = os.path.basename(member)
                        mraw = zf.read(member)
                        if mext == ".xlsx":
                            check_xlsx_bytes(f"{path}:{member}", mraw, basename=mbase)
                        elif mext == ".csv":
                            check_csv_bytes(f"{path}:{member}", mraw, basename=mbase)
                        elif mext == ".pdf" and len(mraw) < 1500:
                            critical.append(f"{path}:{member}: PDF is only {len(mraw)} bytes (likely placeholder)")
                        elif mext == ".json":
                            try:
                                json.loads(mraw.decode("utf-8"))
                            except Exception as exc:
                                critical.append(f"{path}:{member}: invalid JSON ({exc})")
                        elif mext == ".py":
                            try:
                                ast.parse(mraw.decode("utf-8"), filename=member)
                            except SyntaxError as exc:
                                critical.append(f"{path}:{member}: Python syntax error line {exc.lineno}")
        except Exception as exc:
            critical.append(f"{path}: invalid zip ({exc})")

for p in files:
    check_one(p)

print(json.dumps({"critical": critical, "warnings": warnings, "checked": checked}))
"""


OPTIMIZATION_HINT_RE = re.compile(
    r"\b(constraint\s+register|minimiz|cost|life.cycle|clash.free|sizing|routing|diaphragm|foundation|deck\s+design|conveyance)\b",
    re.I,
)


async def run_deterministic_checks(
    toolbox: tools.ToolBox,
    enforce_incumbent: bool = False,
) -> VerificationReport:
  """Runs zero token structural, syntax, template, placeholder, Excel, target path, and action register checks."""
  files = await discover_deliverable_files(toolbox)
  requested = extract_requested_deliverables(toolbox.session.instruction)
  for req in requested:
    if req not in files:
      files.append(req)
  critical: list[str] = []
  warnings: list[str] = []
  checked: list[str] = []

  if files:
    cmd = (
        f"python3 -c {shlex.quote(DETERMINISTIC_CHECK_SCRIPT)}"
        f" {shlex.quote(json.dumps(files))}"
    )
    res = await toolbox.session.exec(cmd, timeout_sec=60)
    if res["exit_code"] == 0:
      try:
        parsed = json.loads(res["output"].strip().splitlines()[-1])
        critical.extend(parsed.get("critical") or [])
        warnings.extend(parsed.get("warnings") or [])
        checked.extend(parsed.get("checked") or [])
      except (ValueError, IndexError):
        warnings.append("deterministic check output could not be parsed")
    else:
      warnings.append(f"deterministic check exited {res['exit_code']}")

  for action in toolbox.state.actions.values():
    if action.status == "uncertain":
      critical.append(
          f"world action `{action.server}__{action.tool}` (fp={action.fingerprint})"
          " ended in UNCERTAIN state; inspect application history to verify"
          " whether it persisted before finishing"
      )

  best = toolbox.state.best_feasible_incumbent()
  if best and best.stale:
    warnings.append(
        f"feasible incumbent #{best.candidate_id} ({best.label}) was saved at"
        f" evidence rev {best.evidence_revision} before newer evidence rev"
        f" {toolbox.state.evidence_revision}; confirm checks still pass"
    )
  elif (
      enforce_incumbent
      and best is None
      and OPTIMIZATION_HINT_RE.search(toolbox.session.instruction or "")
      and any(f.endswith((".zip", ".ifc", ".py", ".xlsx", ".csv")) for f in files)
  ):
    critical.append(
        "no verified feasible incumbent has been saved with"
        " `checkpoint_incumbent`: run a standalone Python check verifying all"
        " hard constraints and physical magnitudes, checkpoint the passing"
        " candidate, and check whether objective cost or performance can be"
        " improved without breaking any hard constraint"
    )

  return VerificationReport(
      ok=not critical,
      critical_issues=critical,
      warnings=warnings,
      files_checked=checked,
  )


async def restore_incumbent(
    toolbox: tools.ToolBox, inc: tools.IncumbentRecord
) -> bool:
  """Restores files from a verified incumbent snapshot back into place."""
  script = (
      "import json, os, shutil, sys\n"
      "snap, files = sys.argv[1], json.loads(sys.argv[2])\n"
      "for p in files:\n"
      "    src = os.path.join(snap, p.lstrip('/'))\n"
      "    if os.path.isfile(src):\n"
      "        os.makedirs(os.path.dirname(p), exist_ok=True)\n"
      "        shutil.copy2(src, p)\n"
      "print('OK')\n"
  )
  cmd = (
      f"python3 -c {shlex.quote(script)} {shlex.quote(inc.snapshot_dir)}"
      f" {shlex.quote(json.dumps(inc.files))}"
  )
  res = await toolbox.session.exec(cmd, timeout_sec=60)
  return res["exit_code"] == 0


REVIEWER_SYSTEM = """You are an independent engineering reviewer auditing deliverables inside a Linux container (workdir: {workdir}).

Rules:
1. Do NOT create, edit, or mutate any files or world application state.
2. Open the actual deliverables and source files directly. Never trust the worker's summary or re run the worker's script as proof. Independently recompute key engineering quantities, check governing requirements, units, deliverable paths, file completeness, and world app state if MCP servers exist.
3. Explicitly check for: (a) stub or incomplete deliverables (empty template tabs, sparse constraint registers missing governing project documents, placeholder PDFs or narratives), (b) wrong governing clauses or superseded revisions, (c) unit errors and impossible physical magnitudes (unrealistic deflections, stresses, currents, costs, or infinities), (d) violated hard constraints, and (e) missing or unconfirmed world application actions.
4. Keep tool inspections focused so you finish with at least one turn remaining for your verdict.
5. When done, reply WITHOUT calling a tool using ONLY this JSON format:
{{"status": "PASS", "findings": []}}
or
{{"status": "REVISE", "findings": [{{"severity": "critical", "artifact": "<path>", "issue": "<specific discrepancy with independent numbers/evidence>", "action": "<concrete fix>"}}]}}"""


def parse_review_verdict(text: str) -> tuple[bool, list[str]]:
  """Extracts `(passed, critical_findings)` from reviewer output."""
  cleaned = (text or "").strip()
  if not cleaned:
    return True, []
  match = re.search(r"\{.*\}", cleaned, flags=re.S)
  if match:
    try:
      data = json.loads(match.group(0))
      status = str(data.get("status", "")).upper()
      findings_raw = data.get("findings") or []
      critical: list[str] = []
      for item in findings_raw:
        if not isinstance(item, dict):
          continue
        sev = str(item.get("severity", "critical")).lower()
        if sev in ("critical", "high", "blocker", ""):
          art = item.get("artifact") or "deliverable"
          issue = item.get("issue") or ""
          act = item.get("action") or ""
          if issue:
            critical.append(
                f"{art}: {issue}" + (f" | Fix: {act}" if act else "")
            )
      if status == "PASS" or not critical:
        return True, []
      return False, critical
    except ValueError:
      pass
  if cleaned.strip("*_. \r\n\t").upper() == "PASS":
    return True, []
  return False, [cleaned[:2000]]


async def run_independent_review(
    toolbox: tools.ToolBox,
    run_turn_fn: Callable[
        [list[dict[str, Any]], list[dict[str, Any]], str], Awaitable[Any]
    ],
    parse_args_fn: Callable[[dict[str, Any]], dict[str, Any] | str],
    visible_fn: Callable[[str], str],
    task_instruction: str,
    worker_summary: str,
    max_turns: int = 8,
) -> tuple[bool, list[str], str]:
  """Runs one fresh context independent review using read only tools."""
  read_only_names = {"bash", "read_file", "inspect_visual", "mcp_find", "mcp_call"}
  review_tools = [
      t
      for t in toolbox.tools
      if t.get("function", {}).get("name") in read_only_names
      or (
          t.get("function", {}).get("name") in toolbox.mcp
          and toolbox.mcp[t["function"]["name"]][2] == "observation"
      )
  ]
  visual_audit_note = ""
  if (
      toolbox.enable_vision
      and toolbox.state.visual_source_files
      and not toolbox.state.visual_inspections
  ):
    visual_audit_note = (
        f"\nNote: The worker performed 0 visual inspections despite"
        f" {len(toolbox.state.visual_source_files)} drawing/PDF/CAD files in"
        " the workspace. Visually spot check key drawings or rendered"
        " deliverables using `inspect_visual`."
    )
  prompt = (
      "## Original Task\n"
      f"{task_instruction}\n\n"
      "## Worker Summary\n"
      f"{worker_summary[:4000]}\n\n"
      f"{toolbox.state.compact_summary()}"
      f"{visual_audit_note}\n\n"
      "Audit the deliverables independently and return the JSON verdict."
  )
  messages: list[dict[str, Any]] = [
      {
          "role": "system",
          "content": REVIEWER_SYSTEM.format(workdir=toolbox.session.workdir),
      },
      {"role": "user", "content": prompt},
  ]

  last_text = ""
  for turn_idx in range(max_turns):
    final_turn = turn_idx == max_turns - 1
    if final_turn:
      messages.append({
          "role": "user",
          "content": (
              "Tool access is now closed. Reply with ONLY your final JSON"
              " verdict (`{\"status\": \"PASS\", \"findings\": []}` or"
              " `{\"status\": \"REVISE\", \"findings\": [...]}`) covering all"
              " concrete critical gaps you found."
          ),
      })
    choice = "none" if final_turn else "auto"
    reply = await run_turn_fn(messages, review_tools, choice)
    arguments = [parse_args_fn(c) for c in reply.calls.values()]
    if reply.text or reply.calls:
      messages.append(reply.message())
    text = visible_fn(reply.text)
    if text:
      last_text = text
    if not reply.calls or final_turn:
      if not last_text and final_turn:
        # One clean retry nudge if the model returned empty text on wrap up.
        messages.append({
            "role": "user",
            "content": (
                "Your verdict was empty. Output ONLY valid JSON with status"
                " PASS or REVISE and any critical findings."
            ),
        })
        retry_reply = await run_turn_fn(messages, [], "none")
        last_text = visible_fn(retry_reply.text)
      passed, findings = parse_review_verdict(last_text)
      return passed, findings, last_text
    for call, args in zip(reply.calls.values(), arguments):
      result = (
          await toolbox.dispatch(call["name"], args, read_only=True)
          if isinstance(args, dict)
          else args
      )
      messages.append(
          {"role": "tool", "tool_call_id": call["id"], "content": result}
      )

  passed, findings = parse_review_verdict(last_text)
  return passed, findings, last_text
