"""Mock Neon/Helium gateway and failure recovery tests for harness.py."""

from __future__ import annotations

import asyncio
import json
import os
import pathlib
import subprocess
import tempfile
import types
import unittest

import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import harness  # noqa: E402
import taskbridge  # noqa: E402


class FakeSession:
  """In memory task container backed by a real temporary directory."""

  def __init__(
      self,
      instruction: str = "Solve the engineering calculation.",
      time_remaining: float | None = 3600.0,
      mcp_servers: list[dict] | None = None,
  ) -> None:
    self._tmp = tempfile.TemporaryDirectory()
    self.workdir = self._tmp.name
    self.instruction = instruction
    self.limits = {"exec_timeout_sec": 60, "max_output_bytes": 100000}
    self.mcp_servers = mcp_servers or []
    self.final_message = ""
    self.logs: list[str] = []
    self.usages: list[tuple] = []
    self._time_remaining = time_remaining

  def cleanup(self) -> None:
    self._tmp.cleanup()

  def time_left(self) -> float | None:
    return self._time_remaining

  async def log(self, text: str) -> None:
    self.logs.append(text)

  async def usage(
      self, model: str, inp: int, out: int, cached: int = 0
  ) -> None:
    self.usages.append((model, inp, out, cached))

  async def exec(self, command: str, timeout_sec: int = 120) -> dict:
    proc = subprocess.run(
        ["bash", "-c", command],
        cwd=self.workdir,
        capture_output=True,
        text=True,
        timeout=timeout_sec,
        check=False,
    )
    return {
        "exit_code": proc.returncode,
        "output": proc.stdout + proc.stderr,
        "truncated": False,
        "timed_out": False,
    }

  async def read_file(self, path: str) -> bytes:
    full = path if path.startswith("/") else os.path.join(self.workdir, path)
    try:
      return pathlib.Path(full).read_bytes()
    except OSError as exc:
      raise taskbridge.TaskError(str(exc)) from exc

  async def write_file(
      self, path: str, data: str | bytes, append: bool = False
  ) -> int:
    full = path if path.startswith("/") else os.path.join(self.workdir, path)
    p = pathlib.Path(full)
    p.parent.mkdir(parents=True, exist_ok=True)
    raw = data.encode("utf-8") if isinstance(data, str) else data
    mode = "ab" if append else "wb"
    with p.open(mode) as fh:
      fh.write(raw)
    return len(raw)


def _chunk(
    content: str | None = None,
    tool_calls: list[Any] | None = None,
    finish_reason: str | None = None,
    usage: Any = None,
    delta_extra: dict | None = None,
) -> Any:
  delta = types.SimpleNamespace(
      content=content,
      tool_calls=tool_calls,
      reasoning_content=None,
      reasoning=None,
      model_extra=delta_extra or {},
  )
  choice = types.SimpleNamespace(delta=delta, finish_reason=finish_reason)
  return types.SimpleNamespace(choices=[choice], usage=usage)


def _tc_part(
    index: int,
    call_id: str = "",
    name: str = "",
    arguments: str = "",
    extra: dict | None = None,
) -> Any:
  fn = types.SimpleNamespace(name=name, arguments=arguments, model_extra={})
  return types.SimpleNamespace(
      index=index, id=call_id, function=fn, model_extra=extra or {}
  )


def _usage(prompt: int = 500, completion: int = 100, cached: int = 200) -> Any:
  return types.SimpleNamespace(
      prompt_tokens=prompt,
      completion_tokens=completion,
      prompt_tokens_details=types.SimpleNamespace(cached_tokens=cached),
  )


class AsyncStream:
  def __init__(self, chunks: list[Any]) -> None:
    self._chunks = chunks

  def __aiter__(self):
    self._iter = iter(self._chunks)
    return self

  async def __anext__(self):
    try:
      return next(self._iter)
    except StopIteration as exc:
      raise StopAsyncIteration from exc


class MockNeonClient:
  """Strict mock gateway enforcing Neon/Helium wire invariants."""

  def __init__(self, scripted_streams: list[list[Any]]) -> None:
    self.scripted = list(scripted_streams)
    self.requests: list[dict[str, Any]] = []
    self.chat = types.SimpleNamespace(
        completions=types.SimpleNamespace(create=self._create)
    )

  async def _create(self, **kwargs: Any) -> AsyncStream:
    # Enforce Gemini 4 Neon / Helium strict wire rules on every request.
    assert "thinkingBudget" not in kwargs, "Neon rejects thinkingBudget"
    for msg in kwargs.get("messages", []):
      if msg.get("role") == "assistant" and msg.get("tool_calls"):
        tcs = msg["tool_calls"]
        if len(tcs) > 1:
          sig0 = (
              tcs[0]
              .get("extra_content", {})
              .get("google", {})
              .get("thought_signature")
          )
          for sibling in tcs[1:]:
            sib_sig = (
                sibling.get("extra_content", {})
                .get("google", {})
                .get("thought_signature")
            )
            assert not (sig0 and sib_sig == sig0), (
                "Duplicate thought_signature on parallel sibling causes HTTP 400"
            )
    self.requests.append(kwargs)
    return AsyncStream(self.scripted.pop(0))


class HarnessContractTests(unittest.TestCase):
  def test_model_defaults_for_neon_helium_and_claude(self) -> None:
    self.assertEqual(harness.default_effort("gemini-4-neon"), "xhigh")
    self.assertEqual(harness.default_max_output("gemini-4-neon"), 65536)
    self.assertEqual(harness.default_compact_at("gemini-4-neon"), 280_000)

    self.assertEqual(harness.default_effort("gemini-helium"), "xhigh")
    self.assertEqual(harness.default_max_output("gemini-helium"), 65536)

    self.assertEqual(harness.default_effort("claude-opus-5-5"), "max")
    self.assertEqual(harness.default_max_output("claude-opus-5-5"), 32000)

  def test_parallel_thought_signature_stripped_from_sibling(self) -> None:
    reply = harness.Reply()
    sig_extra = {"extra_content": {"google": {"thought_signature": "SIG_ABC"}}}
    reply.add_call(
        _tc_part(0, "c1", "read_file", '{"path": "a.txt"}', extra=sig_extra)
    )
    reply.add_call(
        _tc_part(1, "c2", "read_file", '{"path": "b.txt"}', extra=sig_extra)
    )
    msg = reply.message()
    self.assertEqual(
        msg["tool_calls"][0]["extra_content"]["google"]["thought_signature"],
        "SIG_ABC",
    )
    self.assertNotIn("extra_content", msg["tool_calls"][1])

  def test_parse_arguments_rewrites_malformed_json(self) -> None:
    call = {"name": "write_file", "arguments": '{"path": "x", "content": '}
    res = harness.parse_arguments(call)
    self.assertIsInstance(res, str)
    self.assertIn("invalid JSON", res)
    self.assertEqual(call["arguments"], "{}")

  def test_visible_strips_think_and_gemma_thought_blocks(self) -> None:
    self.assertEqual(harness.visible("<think>abc</think>Done"), "Done")
    self.assertEqual(
        harness.visible("<thought>reasoning here</thought>OK"), "OK"
    )
    self.assertEqual(harness.visible("</thought></thought>Final"), "Final")

  def test_claude_cache_markers_non_mutating(self) -> None:
    msgs = [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "hello"},
    ]
    out = harness.marked(msgs, cache_mark=True)
    self.assertIsInstance(msgs[0]["content"], str)
    self.assertEqual(out[0]["content"][0]["cache_control"], {"type": "ephemeral"})
    self.assertEqual(out[1]["content"][0]["cache_control"], {"type": "ephemeral"})

  def test_stream_cut_retries_without_executing_partial_tool(self) -> None:
    session = FakeSession(
        instruction="Write result.json and verify it thoroughly with code." * 8
    )
    try:
      out_path = os.path.join(session.workdir, "result.json")
      # Stream 1 drops mid tool arguments (finish_reason=None); must retry, NOT execute.
      stream_cut = [
          _chunk(tool_calls=[_tc_part(0, "c1", "write_file", '{"path": "bad')]),
      ]
      # Stream 2 writes valid JSON cleanly.
      stream_ok_write = [
          _chunk(
              tool_calls=[
                  _tc_part(
                      0,
                      "c2",
                      "write_file",
                      json.dumps({"path": out_path, "content": '{"ok": true}'}),
                      extra={
                          "extra_content": {
                              "google": {"thought_signature": "SIG1"}
                          }
                      },
                  )
              ],
              finish_reason="tool_calls",
              usage=_usage(),
          )
      ]
      # Stream 3 returns final summary cleanly.
      stream_done = [
          _chunk(
              content=f"Delivered {out_path}.",
              finish_reason="stop",
              usage=_usage(),
          )
      ]
      mock = MockNeonClient([stream_cut, stream_ok_write, stream_done])
      cfg = harness.Config(
          model="gemini-4-neon",
          base_url="http://mock",
          api_key="none",
          effort="xhigh",
          reviewer_effort="high",
          vision_effort="medium",
          max_output_tokens=65536,
          compact_at_tokens=280000,
          max_model_calls=20,
          finish_margin_sec=60,
          enable_bootstrap=False,
          enable_vision=False,
          enable_verifier=True,
          enable_reviewer=False,
      )
      orig_waits = harness.RETRY_WAITS
      harness.RETRY_WAITS = (0, 0)
      try:
        agent = harness.EngineeringAgent(session, cfg, client=mock)
        final = asyncio.run(agent.run())
      finally:
        harness.RETRY_WAITS = orig_waits

      self.assertIn(out_path, final)
      self.assertTrue(os.path.isfile(out_path))
      self.assertEqual(mock.requests[0]["reasoning_effort"], "xhigh")
      self.assertEqual(mock.requests[0]["max_completion_tokens"], 65536)
      self.assertTrue(agent.telemetry.counterfactual_saved)
    finally:
      session.cleanup()

  def test_deterministic_repair_loop_fixes_broken_json_and_reviewer_passes(
      self,
  ) -> None:
    session = FakeSession(
        instruction=(
            "Compute loads and write result.json inside the project folder." * 10
        )
    )
    try:
      out_path = os.path.join(session.workdir, "result.json")
      # 3 tool calls so reviewer is eligible: write broken json, read it, record evidence.
      s1 = [
          _chunk(
              tool_calls=[
                  _tc_part(
                      0,
                      "c1",
                      "write_file",
                      json.dumps({"path": out_path, "content": "{broken"}),
                  ),
                  _tc_part(
                      1,
                      "c2",
                      "record_evidence",
                      json.dumps({
                          "entity": "beam",
                          "quantity": "load",
                          "value": "42",
                          "unit": "kN",
                          "source": "spec.pdf",
                          "location": "p.3",
                      }),
                  ),
                  _tc_part(
                      2,
                      "c3",
                      "read_file",
                      json.dumps({"path": out_path}),
                  ),
              ],
              finish_reason="tool_calls",
              usage=_usage(),
          )
      ]
      # Worker attempts completion -> deterministic gate catches invalid JSON!
      s2 = [_chunk(content="All done.", finish_reason="stop", usage=_usage())]
      # Worker fixes JSON cleanly.
      s3 = [
          _chunk(
              tool_calls=[
                  _tc_part(
                      0,
                      "c4",
                      "write_file",
                      json.dumps({"path": out_path, "content": '{"load": 42}'}),
                  )
              ],
              finish_reason="tool_calls",
              usage=_usage(),
          )
      ]
      # Worker proposes completion again -> deterministic passes -> reviewer runs!
      s4 = [
          _chunk(
              content="Fixed result.json with load=42 kN.",
              finish_reason="stop",
              usage=_usage(),
          )
      ]
      # Fresh context reviewer replies PASS.
      s5_reviewer = [
          _chunk(
              content='{"status": "PASS", "findings": []}',
              finish_reason="stop",
              usage=_usage(),
          )
      ]
      mock = MockNeonClient([s1, s2, s3, s4, s5_reviewer])
      cfg = harness.Config(
          model="gemini-4-neon",
          base_url="http://mock",
          api_key="none",
          effort="xhigh",
          reviewer_effort="high",
          vision_effort="medium",
          max_output_tokens=65536,
          compact_at_tokens=280000,
          max_model_calls=20,
          finish_margin_sec=60,
          enable_bootstrap=False,
          enable_vision=False,
          enable_verifier=True,
          enable_reviewer=True,
      )
      agent = harness.EngineeringAgent(session, cfg, client=mock)
      final = asyncio.run(agent.run())
      self.assertIn("42 kN", final)
      self.assertEqual(agent.telemetry.deterministic_repairs, 1)
      self.assertTrue(agent.telemetry.reviewer_triggered)
      self.assertEqual(json.loads(pathlib.Path(out_path).read_text()), {"load": 42})
    finally:
      session.cleanup()

  def test_pacing_gate_flags_missing_requested_deliverable(self) -> None:
    session = FakeSession(
        instruction=(
            "Complete structural check and write your deliverable to"
            " /filesystem/project/output/submission.zip for grading."
        )
    )
    try:
      cfg = harness.Config(
          model="gemini-4-neon",
          base_url="http://mock",
          api_key="none",
          effort="xhigh",
          reviewer_effort="high",
          vision_effort="medium",
          max_output_tokens=65536,
          compact_at_tokens=280000,
          max_model_calls=100,
          finish_margin_sec=60,
          enable_bootstrap=False,
          enable_vision=False,
          enable_verifier=True,
          enable_reviewer=False,
      )
      agent = harness.EngineeringAgent(session, cfg, client=MockNeonClient([]))
      agent._initial_time_left = 3600.0
      agent._requested_deliverables = [
          os.path.join(session.workdir, "submission.zip")
      ]
      agent.messages = [
          {"role": "tool", "tool_call_id": "t1", "content": "ok"}
      ]
      # During Phase 1 with missing deliverable -> hides total cap and counts down to Phase 1 target (42).
      agent.telemetry.model_calls = 30
      asyncio.run(agent._append_turn_status(["bash:aaa"]))
      self.assertIn("PHASE 1 (v1 deliverable): 12 calls left", agent.messages[-1]["content"])
      self.assertNotIn("70 model calls left", agent.messages[-1]["content"])

      # When Phase 1 target expires (call 42) -> injects explicit role=user interrupt.
      agent.messages.append({"role": "tool", "tool_call_id": "t2", "content": "ok"})
      agent.telemetry.model_calls = 42
      asyncio.run(agent._append_turn_status(["bash:bbb"]))
      self.assertEqual(agent.messages[-1]["role"], "user")
      self.assertIn("PHASE 1 PACKAGING INTERRUPT", agent.messages[-1]["content"])

      # Once deliverable file exists and is non empty -> Phase 2 unlocks with full remaining calls!
      pathlib.Path(agent._requested_deliverables[0]).write_bytes(b"PK\x05\x06" + b"\x00" * 18)
      agent.messages.append({"role": "tool", "tool_call_id": "t3", "content": "ok"})
      agent.telemetry.model_calls = 45
      asyncio.run(agent._append_turn_status(["bash:ccc"]))
      self.assertTrue(agent._v1_unlocked)
      self.assertEqual(agent.messages[-1]["role"], "tool")
      self.assertIn("PHASE 2 UNLOCKED", agent.messages[-1]["content"])
      self.assertIn("55 total calls left", agent.messages[-1]["content"])
    finally:
      session.cleanup()

  def test_mid_task_narration_without_tool_call_does_not_exit_or_burn_reviewer(
      self,
  ) -> None:
    session = FakeSession(
        instruction=(
            "Complete cable sizing and write your deliverable to"
            " /filesystem/project/output/submission.zip for grading."
        )
    )
    try:
      out_zip = os.path.join(session.workdir, "submission.zip")
      # Patch requested deliverables to temp zip after init via instruction path.
      session.instruction = (
          f"Complete cable sizing and write your deliverable to {out_zip}."
      )
      # Turn 1: worker narrates next step without calling a tool while zip is missing.
      s1 = [
          _chunk(
              content="Let me check the temperature table precisely.",
              finish_reason="stop",
              usage=_usage(),
          )
      ]
      # Turn 2: worker obeys continuation nudge and creates zip.
      s2 = [
          _chunk(
              tool_calls=[
                  _tc_part(
                      0,
                      "c1",
                      "bash",
                      json.dumps({
                          "command": (
                              "python3 -c \"import zipfile; "
                              f"zf=zipfile.ZipFile({out_zip!r},'w'); "
                              "zf.writestr('summary.txt','ok'); zf.close()\""
                          )
                      }),
                  )
              ],
              finish_reason="tool_calls",
              usage=_usage(),
          )
      ]
      # Turn 3: worker finishes cleanly.
      s3 = [
          _chunk(
              content=f"Done. Packaged {out_zip}.",
              finish_reason="stop",
              usage=_usage(),
          )
      ]
      mock = MockNeonClient([s1, s2, s3])
      cfg = harness.Config(
          model="gemini-4-neon",
          base_url="http://mock",
          api_key="none",
          effort="xhigh",
          reviewer_effort="high",
          vision_effort="medium",
          max_output_tokens=65536,
          compact_at_tokens=280000,
          max_model_calls=20,
          finish_margin_sec=60,
          enable_bootstrap=False,
          enable_vision=False,
          enable_verifier=True,
          enable_reviewer=True,
      )
      agent = harness.EngineeringAgent(session, cfg, client=mock)
      final = asyncio.run(agent.run())
      self.assertTrue(os.path.isfile(out_zip))
      self.assertIn("Packaged", final)
      self.assertFalse(agent.telemetry.reviewer_triggered)
      self.assertEqual(agent.telemetry.deterministic_repairs, 0)
    finally:
      session.cleanup()


if __name__ == "__main__":
  unittest.main()
