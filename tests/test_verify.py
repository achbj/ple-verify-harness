"""Tests for verify.py: deterministic checks, counterfactual snapshots, and review parsing."""

from __future__ import annotations

import asyncio
import os
import pathlib
import sys
import unittest
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import tools  # noqa: E402
import verify  # noqa: E402
from tests.test_harness import FakeSession  # noqa: E402


class VerifyTests(unittest.TestCase):
  def test_deterministic_checks_catch_syntax_zip_and_empty_files(self) -> None:
    session = FakeSession()
    try:
      tb = tools.ToolBox(session)
      asyncio.run(tb.write_file("empty.txt", ""))
      asyncio.run(tb.write_file("bad.py", "def broken(:\n  pass\n"))
      asyncio.run(tb.write_file("good.json", '{"a": 1}'))

      zpath = os.path.join(session.workdir, "submission.zip")
      with zipfile.ZipFile(zpath, "w") as zf:
        zf.writestr("calc.py", "x = (\n")
      tb.state.add_touched(zpath)

      report = asyncio.run(verify.run_deterministic_checks(tb))
      self.assertFalse(report.ok)
      joined = "\n".join(report.critical_issues)
      self.assertIn("0 bytes", joined)
      self.assertIn("bad.py: Python syntax error", joined)
      self.assertIn("submission.zip:calc.py: Python syntax error", joined)
    finally:
      session.cleanup()

  def test_counterfactual_snapshot_and_incumbent_restore(self) -> None:
    session = FakeSession()
    try:
      tb = tools.ToolBox(session)
      asyncio.run(tb.write_file("deliverable.txt", "version 1"))
      snap = asyncio.run(verify.snapshot_counterfactual(tb, label="v1"))
      self.assertTrue(snap["ok"])
      self.assertEqual(len(snap["copied"]), 1)

      chk = asyncio.run(
          tb.checkpoint_incumbent(
              label="feasible_v1",
              files=["deliverable.txt"],
              checks_passed=5,
              checks_failed=0,
              objective=100.0,
              objective_direction="minimize",
          )
      )
      self.assertIn("saved incumbent #1", chk)

      # Overwrite deliverable with regressed content, then restore incumbent.
      asyncio.run(tb.write_file("deliverable.txt", "broken optimization"))
      inc = tb.state.best_feasible_incumbent()
      self.assertIsNotNone(inc)
      ok = asyncio.run(verify.restore_incumbent(tb, inc))
      self.assertTrue(ok)
      restored = asyncio.run(session.read_file("deliverable.txt")).decode("utf-8")
      self.assertEqual(restored, "version 1")
    finally:
      session.cleanup()

  def test_parse_review_verdict_variants(self) -> None:
    ok, findings = verify.parse_review_verdict('{"status": "PASS", "findings": []}')
    self.assertTrue(ok)
    self.assertEqual(findings, [])

    ok2, findings2 = verify.parse_review_verdict(
        '```json\n{"status": "REVISE", "findings": ['
        '{"severity": "minor", "artifact": "memo.md", "issue": "typo"},'
        '{"severity": "critical", "artifact": "calc.xlsx", "issue": "voltage drop 4.8% > 3.0%", "action": "upsize feeder to 500 kcmil"}'
        ']}\n```'
    )
    self.assertFalse(ok2)
    self.assertEqual(len(findings2), 1)
    self.assertIn("500 kcmil", findings2[0])

  def test_extract_requested_deliverables_and_bash_created_files(self) -> None:
    inst = (
        "Read /filesystem/proj/task.md first; write your deliverable to"
        " /filesystem/proj/output/submission.zip and also check"
        " /app/files/site/submission/model.ifc."
    )
    reqs = verify.extract_requested_deliverables(inst)
    self.assertIn("/filesystem/proj/output/submission.zip", reqs)
    self.assertIn("/app/files/site/submission/model.ifc", reqs)
    self.assertNotIn("/filesystem/proj/task.md", reqs)

    session = FakeSession(
        instruction="Write your deliverable to /filesystem/missing/output/submission.zip."
    )
    try:
      tb = tools.ToolBox(session)
      report = asyncio.run(verify.run_deterministic_checks(tb))
      self.assertFalse(report.ok)
      self.assertIn("submission.zip", "\n".join(report.critical_issues))
    finally:
      session.cleanup()

  def test_placeholder_constant_column_and_incumbent_enforcement(self) -> None:
    session = FakeSession(
        instruction="Minimize cable cost and produce wire_schedule.csv."
    )
    try:
      tb = tools.ToolBox(session)
      rows = ["circuit,corrected_ampacity_a,drop_v"] + [
          f"C{i},200,1.0" for i in range(1, 9)
      ]
      asyncio.run(tb.write_file("wire_schedule.csv", "\n".join(rows)))
      report = asyncio.run(
          verify.run_deterministic_checks(tb, enforce_incumbent=True)
      )
      self.assertFalse(report.ok)
      joined = "\n".join(report.critical_issues)
      self.assertIn("identical constant value", joined)
      self.assertIn("checkpoint_incumbent", joined)
    finally:
      session.cleanup()

  def test_untouched_starter_deliverable_counts_as_missing(self) -> None:
    session = FakeSession(
        instruction="Write your deliverable to model.ifc."
    )
    try:
      tb = tools.ToolBox(session)
      tb.state.start_marker_path = os.path.join(session.workdir, ".task_start")
      starter = os.path.join(session.workdir, "model.ifc")
      with open(starter, "w", encoding="utf-8") as fh:
        fh.write("ISO-10303-21;\nEND-ISO-10303-21;\n")
      with open(tb.state.start_marker_path, "w", encoding="utf-8") as fh:
        fh.write("start\n")
      # Backdate starter template 60 s earlier than task start marker
      start_m = os.path.getmtime(tb.state.start_marker_path)
      os.utime(starter, (start_m - 60.0, start_m - 60.0))

      missing_before = asyncio.run(
          verify.missing_requested_deliverables(tb, [starter])
      )
      self.assertEqual(missing_before, [starter])

      # Overwriting the starter deliverable marks it complete
      asyncio.run(tb.write_file(starter, "ISO-10303-21;\n/* updated */\n"))
      os.utime(starter, (start_m + 5.0, start_m + 5.0))
      missing_after = asyncio.run(
          verify.missing_requested_deliverables(tb, [starter])
      )
      self.assertEqual(missing_after, [])
    finally:
      session.cleanup()


if __name__ == "__main__":
  unittest.main()
