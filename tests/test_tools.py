"""Tests for tools.py: MCP classifier, MCP images, evidence, incumbents, and file pagination."""

from __future__ import annotations

import asyncio
import base64
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import tools  # noqa: E402
import verify  # noqa: E402
from tests.test_harness import FakeSession  # noqa: E402


class FakeMCPServer(tools.MCPServer):
  """Stub MCP server returning scripted responses or raising timeouts."""

  def __init__(self, session: FakeSession, name: str, responses: list[Any]):
    self.session = session
    self.name = name
    self.tools = []
    self._responses = list(responses)
    self.calls_made: list[tuple[str, dict]] = []

  async def call_tool(self, name: str, arguments: dict) -> dict:
    self.calls_made.append((name, arguments))
    nxt = self._responses.pop(0)
    if isinstance(nxt, Exception):
      raise nxt
    return nxt


class ToolsTests(unittest.TestCase):
  def test_classify_mcp_tool_four_tiers(self) -> None:
    self.assertEqual(
        tools.classify_mcp_tool("list_emails", "List inbox messages"),
        "observation",
    )
    self.assertEqual(
        tools.classify_mcp_tool("save_draft", "Save an email draft"),
        "reversible_edit",
    )
    self.assertEqual(
        tools.classify_mcp_tool(
            "send_email",
            "Send outbound email",
            annotations={"idempotentHint": True},
        ),
        "consequential_action",
    )
    self.assertEqual(
        tools.classify_mcp_tool(
            "close_case",
            "Close tracking case",
        ),
        "consequential_action",
    )
    # Opaque name with email schema still classified as consequential.
    self.assertEqual(
        tools.classify_mcp_tool(
            "dispatch_item",
            "Process item",
            input_schema={
                "type": "object",
                "properties": {"to": {}, "subject": {}, "body": {}},
            },
        ),
        "consequential_action",
    )
    self.assertEqual(
        tools.classify_mcp_tool("mysterious_op", "Does something"),
        "unknown",
    )

  def test_mcp_image_payload_is_preserved_to_scratch(self) -> None:
    session = FakeSession()
    try:
      png_header = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
      srv = FakeMCPServer(
          session,
          "cad",
          [{
              "content": [{
                  "type": "image",
                  "mimeType": "image/png",
                  "data": base64.b64encode(png_header).decode("ascii"),
              }]
          }],
      )
      tb = tools.ToolBox(session)
      tb.mcp["cad__render_view"] = (srv, {"name": "render_view"}, "observation")
      out = asyncio.run(tb.dispatch("cad__render_view", {}))
      self.assertIn("MCP image saved to", out)
      self.assertEqual(len(tb.state.saved_images), 1)
      saved = pathlib.Path(tb.state.saved_images[0])
      self.assertEqual(saved.read_bytes(), png_header)
    finally:
      session.cleanup()

  def test_consequential_timeout_blocks_blind_duplicate_retry(self) -> None:
    session = FakeSession()
    try:
      srv = FakeMCPServer(
          session,
          "mail",
          [TimeoutError("gateway timeout"), {"content": [{"type": "text", "text": "sent"}]}],
      )
      tb = tools.ToolBox(
          session, pre_action_hook=verify.check_consequential_action
      )
      tb.mcp["mail__send_email"] = (
          srv,
          {"name": "send_email"},
          "consequential_action",
      )
      args = {"to": "eng@example.com", "subject": "PTO", "body": "Ready"}
      first = asyncio.run(tb.dispatch("mail__send_email", args))
      self.assertIn("UNCERTAIN WORLD ACTION", first)

      second = asyncio.run(tb.dispatch("mail__send_email", args))
      self.assertIn("blocked (PRE ACTION GATE", second)
      self.assertEqual(len(srv.calls_made), 1)
    finally:
      session.cleanup()

  def test_evidence_marks_prior_incumbent_stale_and_best_feasible_ranking(
      self,
  ) -> None:
    state = tools.ProjectState()
    state.add_evidence("pad1", "bearing", "3000", "psf", "geotech.pdf", "p.4")
    inc1 = tools.IncumbentRecord(
        candidate_id=1,
        label="initial",
        snapshot_dir="/tmp/1",
        files=["/app/a.zip"],
        checks_passed=10,
        checks_failed=0,
        checks_unresolved=0,
        objective=200.0,
        objective_direction="minimize",
        evidence_revision=1,
        verification_script="v.py",
    )
    state.incumbents.append(inc1)
    self.assertFalse(inc1.stale)

    state.add_evidence("pad1", "settlement", "1.0", "in", "addendum.pdf", "p.1")
    self.assertTrue(inc1.stale)

    inc2 = tools.IncumbentRecord(
        candidate_id=2,
        label="updated",
        snapshot_dir="/tmp/2",
        files=["/app/a.zip"],
        checks_passed=12,
        checks_failed=0,
        checks_unresolved=0,
        objective=210.0,
        objective_direction="minimize",
        evidence_revision=2,
        verification_script="v.py",
    )
    state.incumbents.append(inc2)
    self.assertEqual(state.best_feasible_incumbent().candidate_id, 2)

  def test_read_file_pagination_and_image_notice(self) -> None:
    session = FakeSession()
    try:
      tb = tools.ToolBox(session)
      asyncio.run(tb.write_file("notes.txt", "\n".join(f"line{i}" for i in range(1, 21))))
      paged = asyncio.run(tb.read_file("notes.txt", offset=5, limit=3))
      self.assertIn("5: line5", paged)
      self.assertIn("7: line7", paged)
      self.assertNotIn("8: line8", paged)

      asyncio.run(session.write_file("sheet.png", b"\x89PNG\r\n\x1a\n1234"))
      notice = asyncio.run(tb.read_file("sheet.png"))
      self.assertIn("inspect_visual", notice)
    finally:
      session.cleanup()


if __name__ == "__main__":
  unittest.main()
