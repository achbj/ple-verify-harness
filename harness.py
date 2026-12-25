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

"""Continuous engineering agent loop with model transport, context control, and verification."""

from __future__ import annotations

import asyncio
import dataclasses
import hashlib
import json
import os
import re
import types
from typing import Any

import openai
import taskbridge
import tools
import verify

XHIGH_EFFORT_MODELS = ("gemini-4-neon", "gemini-4-hydrogen", "gemini-helium")
MAX_EFFORT_MODELS = ("claude", "glm", "gpt-6", "deepseek-v4")
GEMINI_1M_MODELS = (
    "gemini-4-neon",
    "gemini-4-carbon",
    "gemini-4-argon",
    "gemini-4-hydrogen",
    "gemini-helium",
)
RESPONSES_MODELS = ("gpt-6",)

RESPONSES_ONLY = re.compile(
    r"/v1/responses|not supported.{0,80} in /v1/chat/completions"
)
CONTEXT_FULL = re.compile(
    r"context.?(length|window|size|limit)|maximum context|too many"
    r" tokens|prompt is too long|maximum prompt length"
    r"|(input|prompt|request|messages?)\b[^.]{0,40}(too long|exceed)"
    r"|exceed[^.]{0,40}(token|context)",
    re.I,
)
WINDOW_RE = re.compile(
    r"maximum context length (?:is |of )?(\d+)"
    r"|context (?:window|length|size)(?: limit)?(?: is| of)? (\d+)"
    r"|tokens? > (\d+) maximum|maximum number of tokens allowed \((\d+)\)"
    r"|maximum prompt length is (\d+)",
    re.I,
)
PROMPT_RE = re.compile(
    r"(\d+) input tokens|(\d+) in the messages|prompt is too long: (\d+)"
    r"|input token count \((\d+)\)|request contains (\d+) tokens",
    re.I,
)
UNSUPPORTED = re.compile(
    r"unsupported|unrecogni[sz]ed|unknown|not supported|does not support|not"
    r" (allowed|permitted)|extra (inputs|fields)|unexpected",
    re.I,
)
DAILY_QUOTA_RE = re.compile(
    r"RequestsPerDay|requests\s+per\s+day|daily\s+limit", re.I
)
TPM_LIMIT_RE = re.compile(
    r"input_token_count.*?limit:\s*(\d+)", re.I | re.S
)
RETRY_AFTER_RE = re.compile(r"retry\s+in\s+(\d+(?:\.\d+)?)s", re.I)

CALL_FIELDS = {"index", "id", "type", "function"}
FUNCTION_FIELDS = {"name", "arguments"}
DELTA_FIELDS = {
    "role",
    "content",
    "tool_calls",
    "function_call",
    "refusal",
    "audio",
    "annotations",
    "reasoning_content",
    "reasoning",
}
BAD_REQUEST = frozenset({
    "invalid_request_error",
    "context_length_exceeded",
    "invalid_value",
    "invalid_prompt",
})

MIN_OUTPUT = 1024
UNREAD_KEEP = 600
CONTEXT_MARGIN = 1024
KEEP_RECENT_RESULTS = 10
RETRY_WAITS = (5, 15, 30, 60, 120, 180, 240)

WORKER_SYSTEM = """You are a licensed physical engineer completing a real project deliverable inside an isolated Linux container (working directory: {workdir}, no internet access).{mcp}

Engineering operating rules:
1. Read the full assignment and use the Preflight Workspace Inventory directly without repeating redundant directory walks. Batch related document, spreadsheet, DXF, or IFC reads into ONE inline Python script instead of calling bash repeatedly for single queries. Import ONLY Python packages listed under `Python packages` unless you check first. Identify governing documents, revision numbers, exceptions, and units.
2. Record critical governing limits, design values, units, and source locations with `record_evidence` as you confirm them so facts remain grounded across long sessions.
3. Compute all quantities with Python code rather than mental math. Check units explicitly. Run short one off inspection scripts inline via `bash` (`python3 - << 'EOF'`) instead of spending two tool calls to write and execute temporary scripts. Use `inspect_visual` on PDF plan sheets, CAD previews, drawings, and rendered deliverables whenever layout, callouts, or redlines matter.
4. For constrained optimization problems, build a standalone Python check script from governing requirements, reach a verified feasible design first (zero hard constraint violations), save it with `checkpoint_incumbent`, and only then search for objective improvements (cost, weight, loss, clearance) without regressing feasibility.
5. Follow a two phase deliverable first workflow: complete core analysis and write each required deliverable file incrementally (generating and zipping a working v1 at the exact requested path such as `submission.zip` within Phase 1 rather than holding all outputs inside one fragile monolithic script). Once v1 exists on disk, Phase 2 unlocks for optimization, `checkpoint_incumbent`, deterministic verification, and independent review. For `submission.zip` and `checks-judge` tasks, put complete technical justification inside the deliverable files, not only in the closing reply. For spreadsheets, confirm zero Excel formula errors (`#REF!`, `#DIV/0!`, `#VALUE!`, `#NAME?`, `#N/A`).
6. For world application tasks with MCP tools, inspect current application state before mutating it, verify recipients, IDs, and attachments before consequential actions, and query history after any timeout rather than blindly retrying.
7. Before finishing, re open and inspect every deliverable. Reply without calling a tool with a concise engineering summary listing every deliverable path, key verified values, and confirmed world actions.
8. Time budget: about {minutes} minutes remaining (tracked after tool results).{call_note}"""

SUMMARY_PROMPT = (
    "The conversation is approaching the context threshold, so older turns will"
    " be replaced by notes. Write concise, exact engineering notes covering:"
    " task requirements, verified governing facts with source locations, every"
    " file created or modified with its path and status, confirmed world"
    " application actions, key calculations, and remaining steps."
)


def _flag(name: str, default: bool = True) -> bool:
  raw = os.environ.get(name)
  if raw is None:
    return default
  return raw.strip().lower() not in ("0", "false", "no", "off", "")


def default_effort(model: str) -> str:
  low = model.lower()
  if any(m in low for m in XHIGH_EFFORT_MODELS):
    return "xhigh"
  if any(m in low for m in MAX_EFFORT_MODELS):
    return "max"
  return "high"


def default_max_output(model: str) -> int:
  low = model.lower()
  return 65536 if any(m in low for m in GEMINI_1M_MODELS) else 32000


def default_compact_at(model: str) -> int:
  low = model.lower()
  if any(m in low for m in GEMINI_1M_MODELS):
    return 280_000
  if "claude" in low:
    return 150_000
  return 100_000


@dataclasses.dataclass(frozen=True)
class Config:
  """Runtime configuration loaded from environment variables."""

  model: str
  base_url: str | None
  api_key: str
  effort: str
  reviewer_effort: str
  vision_effort: str
  max_output_tokens: int
  compact_at_tokens: int
  max_model_calls: int
  finish_margin_sec: int
  enable_bootstrap: bool
  enable_vision: bool
  enable_verifier: bool
  enable_reviewer: bool
  max_deterministic_repairs: int = 2
  max_reviewer_turns: int = 8

  @classmethod
  def from_env(cls) -> Config:
    model = os.environ.get("MODEL_NAME", "")
    raw_effort = os.environ.get("REASONING_EFFORT")
    if raw_effort is None:
      effort = default_effort(model)
    elif raw_effort.strip().lower() in ("none", "off", "false", "0", ""):
      effort = ""
    else:
      effort = raw_effort.strip()
    max_out = int(
        os.environ.get("MAX_OUTPUT_TOKENS") or default_max_output(model)
    )
    compact_at = int(
        os.environ.get("COMPACT_AT_TOKENS") or default_compact_at(model)
    )
    return cls(
        model=model,
        base_url=os.environ.get("MODEL_BASE_URL"),
        api_key=os.environ.get("MODEL_API_KEY") or "none",
        effort=effort,
        reviewer_effort=(
            ""
            if (os.environ.get("REVIEWER_EFFORT") or "").strip().lower()
            in ("none", "off", "false", "0")
            else (os.environ.get("REVIEWER_EFFORT") or "high")
        ),
        vision_effort=(
            ""
            if (os.environ.get("VISION_EFFORT") or "").strip().lower()
            in ("none", "off", "false", "0")
            else (os.environ.get("VISION_EFFORT") or "medium")
        ),
        max_output_tokens=max_out,
        compact_at_tokens=compact_at,
        max_model_calls=int(os.environ.get("MAX_MODEL_CALLS", "0")),
        finish_margin_sec=int(os.environ.get("FINISH_MARGIN_SEC", "180")),
        enable_bootstrap=_flag("ENABLE_BOOTSTRAP", True),
        enable_vision=_flag("ENABLE_VISION", True),
        enable_verifier=_flag("ENABLE_VERIFIER", True),
        enable_reviewer=_flag("ENABLE_REVIEWER", True),
    )


@dataclasses.dataclass
class Telemetry:
  """Structured experiment counters logged per task."""

  model_calls: int = 0
  worker_calls: int = 0
  vision_calls: int = 0
  review_calls: int = 0
  compaction_calls: int = 0
  fresh_input_tokens: int = 0
  cached_input_tokens: int = 0
  output_tokens: int = 0
  tool_calls: int = 0
  compactions: int = 0
  counterfactual_saved: bool = False
  deterministic_repairs: int = 0
  reviewer_triggered: bool = False
  reviewer_findings: int = 0
  stall_nudges: int = 0


def parse_arguments(call: dict[str, Any]) -> dict[str, Any] | str:
  """Parses tool arguments into a dict or rewrites invalid JSON safely."""

  def reject(constant: str) -> None:
    raise ValueError(f"{constant} is not valid JSON")

  try:
    args = json.loads(call["arguments"] or "{}", parse_constant=reject)
    if not isinstance(args, dict):
      raise ValueError("arguments must be a JSON object")
    call["arguments"] = (
        json.dumps(args, ensure_ascii=False)
        .encode("utf-8", "replace")
        .decode("utf-8")
    )
    return args
  except ValueError as exc:
    call["arguments"] = "{}"
    return (
        f"error: invalid JSON object in tool arguments ({exc}); send the call"
        " again"
    )


def visible(text: str) -> str:
  """Strips inline `<think>...</think>`, `<thought>...</thought>`, and orphan tags."""
  cleaned = re.sub(r"<(think|thought)>.*?(</\1>|$)", "", text or "", flags=re.S)
  cleaned = re.sub(r"</?(think|thought)>", "", cleaned)
  return cleaned.strip()


def extra_fields(part: Any, known: set[str]) -> dict[str, Any]:
  fields = getattr(part, "model_extra", None) or {}
  return {k: v for k, v in fields.items() if k not in known and v is not None}


def thinking_blocks(
    blocks: list[dict[str, Any]], new: list[Any]
) -> list[dict[str, Any]]:
  out = [dict(b) for b in blocks]
  for b in new:
    if not isinstance(b, dict):
      continue
    last = out[-1] if out else None
    if (
        last is None
        or last.get("signature")
        or last.get("data")
        or b.get("data")
        or last.get("type") != b.get("type")
    ):
      out.append(dict(b))
      continue
    last["thinking"] = (last.get("thinking") or "") + (b.get("thinking") or "")
    if b.get("signature"):
      last["signature"] = b["signature"]
  return out


def merged(old: Any, new: Any, key: str = "") -> Any:
  if key == "thinking_blocks" and isinstance(new, list):
    return thinking_blocks(old if isinstance(old, list) else [], new)
  if isinstance(old, dict) and isinstance(new, dict):
    return {**old, **{k: merged(old.get(k), v, k) for k, v in new.items()}}
  if isinstance(old, list) and isinstance(new, list):
    return old + new
  return new


def signed(block: Any) -> bool:
  return isinstance(block, dict) and bool(
      block.get("signature") or block.get("data")
  )


def drop_thinking(
    message: dict[str, Any], unless: Any = lambda block: False
) -> dict[str, Any]:
  if isinstance(message.get("thinking_blocks"), list):
    message["thinking_blocks"] = [
        b for b in message["thinking_blocks"] if unless(b)
    ]
  fields = message.get("provider_specific_fields")
  if isinstance(fields, dict) and isinstance(
      fields.get("thinking_blocks"), list
  ):
    message["provider_specific_fields"] = {
        **fields,
        "thinking_blocks": [b for b in fields["thinking_blocks"] if unless(b)],
    }
  return message


def marked(messages: list[dict[str, Any]], cache_mark: bool) -> list[dict[str, Any]]:
  """Adds explicit Claude prompt cache breakpoints without mutating stored messages."""
  if not cache_mark or not messages:
    return messages
  out = list(messages)
  for i in {0, len(out) - 1}:
    m, content = out[i], out[i].get("content")
    if isinstance(content, str) and content:
      out[i] = {
          **m,
          "content": [{
              "type": "text",
              "text": content,
              "cache_control": {"type": "ephemeral"},
          }],
      }
    else:
      out[i] = {**m, "cache_control": {"type": "ephemeral"}}
  return out


def response_input(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  items = []
  for m in messages:
    if m["role"] == "tool":
      items.append({
          "type": "function_call_output",
          "call_id": m["tool_call_id"],
          "output": m["content"],
      })
    elif m["role"] != "assistant":
      items.append({"role": m["role"], "content": m["content"]})
    elif "output_items" in m:
      calls = iter(m.get("tool_calls") or [])
      for item in m["output_items"]:
        call = next(calls, None) if item.get("type") == "function_call" else None
        if call:
          item = {
              **item,
              "call_id": call["id"],
              "name": call["function"]["name"],
              "arguments": call["function"]["arguments"],
          }
        items.append(item)
    else:
      if m.get("content"):
        items.append({"role": "assistant", "content": m["content"]})
      items += [
          {
              "type": "function_call",
              "call_id": c["id"],
              "name": c["function"]["name"],
              "arguments": c["function"]["arguments"],
          }
          for c in m.get("tool_calls") or []
      ]
  return items


def chat_usage(usage: Any) -> Any:
  if usage is None:
    return None
  details = getattr(usage, "input_tokens_details", None)
  return types.SimpleNamespace(
      prompt_tokens=usage.input_tokens or 0,
      completion_tokens=usage.output_tokens or 0,
      prompt_tokens_details=types.SimpleNamespace(
          cached_tokens=getattr(details, "cached_tokens", 0) or 0
      ),
  )


class Reply:
  """Accumulates streamed deltas and enforces Gemini parallel thought signature rules."""

  def __init__(self) -> None:
    self.text = ""
    self.reasoning = ""
    self.calls: dict[int, dict[str, Any]] = {}
    self.usage: Any = None
    self.finish: str | None = None
    self.extra: dict[str, Any] = {}
    self._by_index: dict[int, int] = {}
    self._by_id: dict[str, int] = {}
    self._last: int | None = None

  def add_call(self, part: Any) -> None:
    index = getattr(part, "index", None)
    call_id = getattr(part, "id", None) or ""
    function = getattr(part, "function", None)
    name = (getattr(function, "name", None) or "") if function else ""
    key = self._by_index.get(index) if index is not None else None
    if (
        key is not None
        and call_id
        and self.calls[key]["id"] not in ("", call_id)
    ):
      key = None
    if (
        key is not None
        and not call_id
        and name
        and self._another_call(self.calls[key], name)
    ):
      key = None
    if key is None and call_id:
      key = self._by_id.get(call_id)
    if (
        key is None
        and index is None
        and not call_id
        and self._last is not None
        and not (name and self._another_call(self.calls[self._last], name))
    ):
      key = self._last
    if key is None:
      key = len(self.calls)
      self.calls[key] = {
          "id": "",
          "name": "",
          "arguments": "",
          "extra": {},
          "function_extra": {},
      }
    if index is not None:
      self._by_index[index] = key
    if call_id:
      self._by_id[call_id] = key
    call = self.calls[key]
    call["id"] = call["id"] or call_id
    call["name"] = call["name"] or name
    call["arguments"] += (
        (getattr(function, "arguments", None) or "") if function else ""
    )
    call["extra"] = merged(call["extra"], extra_fields(part, CALL_FIELDS))
    if function:
      call["function_extra"] = merged(
          call["function_extra"], extra_fields(function, FUNCTION_FIELDS)
      )
    self._last = key

  @staticmethod
  def _another_call(call: dict[str, Any], name: str) -> bool:
    if not call["name"]:
      return False
    if name != call["name"]:
      return True
    try:
      return isinstance(json.loads(call["arguments"]), dict)
    except ValueError:
      return False

  @staticmethod
  def _extract_thought_sig(extra: dict[str, Any]) -> Any:
    ec = extra.get("extra_content")
    if isinstance(ec, dict):
      g = ec.get("google")
      if isinstance(g, dict):
        return g.get("thought_signature")
    return None

  @staticmethod
  def _strip_duplicate_sig(extra: dict[str, Any], first_sig: Any) -> dict[str, Any]:
    if not first_sig:
      return extra
    if Reply._extract_thought_sig(extra) != first_sig:
      return extra
    out = dict(extra)
    ec = dict(out["extra_content"])
    g = dict(ec["google"])
    g.pop("thought_signature", None)
    if g:
      ec["google"] = g
    else:
      ec.pop("google", None)
    if ec:
      out["extra_content"] = ec
    else:
      out.pop("extra_content", None)
    return out

  def message(self) -> dict[str, Any]:
    msg: dict[str, Any] = {
        **self.extra,
        "role": "assistant",
        "content": self.text or None,
    }
    if self.calls:
      ordered = list(self.calls.values())
      first_sig = self._extract_thought_sig(ordered[0]["extra"])
      built = []
      for idx, c in enumerate(ordered):
        extra = (
            c["extra"]
            if idx == 0
            else self._strip_duplicate_sig(c["extra"], first_sig)
        )
        built.append({
            **extra,
            "id": c["id"],
            "type": "function",
            "function": {
                **c["function_extra"],
                "name": c["name"],
                "arguments": c["arguments"],
            },
        })
      msg["tool_calls"] = built
    if self.reasoning:
      msg["reasoning_content"] = self.reasoning
    return drop_thinking(msg, unless=signed)


class OutOfTime(Exception):
  """Raised when retrying a failed call would pass the deadline."""


class CutOff(asyncio.TimeoutError):
  """Raised when a stream hits its per call time reserve."""


class StreamBadRequest(openai.OpenAIError):
  """Raised when an SSE stream emits a non retryable 400 equivalent error."""


class StreamCut(openai.OpenAIError):
  """Raised when an SSE stream ends before emitting a finish reason."""


def stream_error(error: Any) -> openai.OpenAIError:
  def field(name: str) -> Any:
    return error.get(name) if isinstance(error, dict) else getattr(error, name, None)

  message = str(field("message") or "")
  named = {field("type"), field("code")} & BAD_REQUEST
  if named or CONTEXT_FULL.search(message):
    return StreamBadRequest(message)
  return StreamCut(f"stream reported error: {message}")


class EngineeringAgent:
  """Single cache hot continuous engineering worker with verification gates."""

  def __init__(
      self,
      session: taskbridge.Session,
      cfg: Config,
      client: Any = None,
  ) -> None:
    self.session = session
    self.cfg = cfg
    self.client = client or openai.AsyncOpenAI(
        base_url=cfg.base_url,
        api_key=cfg.api_key,
        max_retries=0,
        timeout=900,
    )
    self.cache_mark = "claude" in cfg.model.lower()
    self.telemetry = Telemetry()
    self.messages: list[dict[str, Any]] = []
    self.prompt_tokens = 0
    self.output_ceiling = cfg.max_output_tokens
    self.context_window: int | None = None
    self.max_output = self.output_ceiling
    self.token_limit = "max_completion_tokens"
    self.effort: dict[str, str] = (
        {"reasoning_effort": cfg.effort} if cfg.effort else {}
    )
    self.responses = cfg.model.lower().startswith(RESPONSES_MODELS)
    self.finish_margin = float(cfg.finish_margin_sec)
    self._recent_call_sigs: list[str] = []
    self._initial_time_left: float | None = None
    self._requested_deliverables: list[str] = []
    self._phase1_call_target: int | None = (
        max(12, int(cfg.max_model_calls * 0.42))
        if cfg.max_model_calls > 0
        else None
    )
    self._v1_unlocked: bool = False
    self._last_phase1_interrupt_call: int = -100
    self._world_pacing_sent: bool = False

    self.toolbox = tools.ToolBox(
        session=session,
        enable_vision=cfg.enable_vision,
        finish_margin_sec=self.finish_margin,
        vision_callback=self.vision_call,
        pre_action_hook=verify.check_consequential_action,
    )

  def _calls_remaining(self) -> int | None:
    if self.cfg.max_model_calls <= 0:
      return None
    return max(0, self.cfg.max_model_calls - self.telemetry.model_calls)

  async def run(self) -> str:
    """Runs the continuous worker loop, pre completion checks, and selective review."""
    mcp_note = await self.toolbox.connect_mcp()
    bootstrap_note = (
        await self.toolbox.bootstrap() if self.cfg.enable_bootstrap else ""
    )

    left = self.session.time_left()
    self._initial_time_left = left
    self._requested_deliverables = verify.extract_requested_deliverables(
        self.session.instruction
    )
    self._v1_unlocked = False
    self._last_phase1_interrupt_call = -100
    self._world_pacing_sent = False
    self.finish_margin = (
        float(self.cfg.finish_margin_sec)
        if left is None
        else min(float(self.cfg.finish_margin_sec), max(left, 0.0) / 4.0)
    )
    self.toolbox.finish_margin_sec = self.finish_margin

    if self.cfg.max_model_calls > 0 and self._requested_deliverables:
      call_note = (
          f" Phase 1 budget: {self._phase1_call_target} calls to write a"
          " complete working v1 of every required deliverable on disk (Phase 2"
          " unlocks additional calls for optimization, deterministic"
          " verification, and independent review only after v1 deliverables"
          " exist on disk)."
      )
    elif self.cfg.max_model_calls > 0:
      call_note = (
          f" Call budget: at most {self.cfg.max_model_calls} model calls for"
          " this run; batch inspections and prioritize high impact"
          " verification."
      )
    else:
      call_note = ""
    self.messages = [
        {
            "role": "system",
            "content": WORKER_SYSTEM.format(
                workdir=self.session.workdir,
                mcp=mcp_note,
                minutes=int(left / 60) if left is not None else "unlimited",
                call_note=call_note,
            ),
        },
        {
            "role": "user",
            "content": self.session.instruction + bootstrap_note,
        },
    ]

    nudges, mid_task_nudges, head = 0, 0, ""
    det_repairs = 0
    review_done = False

    try:
      while True:
        left = self.session.time_left()
        if left is not None and left < self.finish_margin:
          return await self.finish("Time is almost up.")
        rem_calls = self._calls_remaining()
        if rem_calls is not None and rem_calls <= 1:
          return await self.finish("Model call budget reached.")

        try:
          reply = await self.complete(
              self.messages, self.toolbox.tools, head=head, role="worker"
          )
        except OutOfTime:
          return await self.finish(
              "Time is almost up and the model endpoint is unavailable."
          )
        except CutOff:
          return await self.finish("Time is almost up.")

        arguments = [parse_arguments(call) for call in reply.calls.values()]
        if reply.text or reply.calls:
          self.messages.append(reply.message())
        text = visible(head + reply.text)
        if text:
          self.session.final_message = text

        if not reply.calls:
          if visible(reply.text) and reply.finish == "length":
            nudges, head = 0, head + reply.text
            self.messages.append({
                "role": "user",
                "content": (
                    f"Your reply reached the {self.max_output} token limit."
                    " Continue where it stopped, and put long outputs in files"
                    " with write_file."
                ),
            })
            continue
          if not visible(reply.text) and nudges < 2:
            nudges += 1
            self.messages.append({
                "role": "user",
                "content": (
                    "Continue the task, or summarize your completed deliverables."
                ),
            })
            continue

          # Guard against premature mid task narration exits when requested deliverables are still missing.
          if (
              not self.toolbox.state.trivial_task
              and self._requested_deliverables
              and mid_task_nudges < 6
              and self._has_budget_for_repair()
          ):
            missing_now = await verify.missing_requested_deliverables(
                self.toolbox, self._requested_deliverables
            )
            if missing_now:
              mid_task_nudges += 1
              self.messages.append({
                  "role": "user",
                  "content": (
                      "You replied without a tool call, but required"
                      " deliverable(s) STILL DO NOT EXIST on disk:\n"
                      + "\n".join(f"- {p}" for p in missing_now)
                      + "\n\nDo not stop or narrate next steps without tool"
                      " calls. Call a tool immediately to build, verify, and"
                      " package these required deliverables on disk."
                  ),
              })
              nudges, head = 0, ""
              continue

          if (
              not self.toolbox.state.trivial_task
              and not self._requested_deliverables
              and mid_task_nudges < 3
              and self._has_budget_for_repair()
              and len(text) < 240
              and re.match(
                  r"^(let me|i will|i'll|next[, ]|now let(?:'s| me)|now i will)\b",
                  text.strip(),
                  re.I,
              )
          ):
            mid_task_nudges += 1
            self.messages.append({
                "role": "user",
                "content": (
                    "You described your next step without calling a tool."
                    " Execute that tool call now and continue until all"
                    " deliverables and verified actions are complete."
                ),
            })
            nudges, head = 0, ""
            continue

          # Pre completion verification gate (skipped on trivial smoke tasks).
          if self.cfg.enable_verifier and not self.toolbox.state.trivial_task:
            if not self.telemetry.counterfactual_saved:
              snap = await verify.snapshot_counterfactual(self.toolbox, label="v1")
              copied_paths = {
                  c.get("path")
                  for c in (snap.get("copied") or [])
                  if isinstance(c, dict)
              }
              if snap.get("ok") and (
                  not self._requested_deliverables
                  or any(r in copied_paths for r in self._requested_deliverables)
              ):
                self.telemetry.counterfactual_saved = True

            report = await verify.run_deterministic_checks(
                self.toolbox,
                enforce_incumbent=(
                    det_repairs == 0
                    and self.telemetry.tool_calls >= 3
                    and self._has_budget_for_repair()
                ),
            )
            if (
                not report.ok
                and det_repairs < self.cfg.max_deterministic_repairs
                and self._has_budget_for_repair()
            ):
              det_repairs += 1
              self.telemetry.deterministic_repairs += 1
              self.messages.append(
                  {"role": "user", "content": report.format_for_worker()}
              )
              nudges, head = 0, ""
              continue
            # Protect verified feasible incumbent if final checks failed with no repair budget left.
            if not report.ok:
              best = self.toolbox.state.best_feasible_incumbent()
              if best is not None:
                await verify.restore_incumbent(self.toolbox, best)
                await self.session.log(
                    f"restored verified feasible incumbent #{best.candidate_id} ({best.label})"
                )

            # Selective fresh context independent review (at most once; skip if requested deliverables still missing).
            missing_for_review = (
                await verify.missing_requested_deliverables(
                    self.toolbox, self._requested_deliverables
                )
                if self._requested_deliverables
                else []
            )
            if (
                self.cfg.enable_reviewer
                and not review_done
                and not missing_for_review
                and self.telemetry.tool_calls >= 3
                and self._has_budget_for_review()
            ):
              review_done = True
              self.telemetry.reviewer_triggered = True
              passed, findings = await self._run_review(text)
              if not passed and findings and self._has_budget_for_repair():
                self.telemetry.reviewer_findings += len(findings)
                bullet_list = "\n".join(
                    f"{i}. {f}" for i, f in enumerate(findings, 1)
                )
                self.messages.append({
                    "role": "user",
                    "content": (
                        "An independent engineering reviewer audited your"
                        " deliverables and found critical discrepancies:\n"
                        f"{bullet_list}\n\nFix these critical items, verify"
                        " your deliverables, and reply with your updated"
                        " summary."
                    ),
                })
                nudges, head = 0, ""
                continue

          return text or self.session.final_message

        nudges, head = 0, ""
        turn_sigs: list[str] = []
        for call, args in zip(reply.calls.values(), arguments):
          self.telemetry.tool_calls += 1
          arg_sig = hashlib.sha1(
              (call.get("arguments") or "").encode("utf-8", "replace")
          ).hexdigest()[:16]
          turn_sigs.append(f"{call['name']}:{arg_sig}")
          result = (
              await self.toolbox.dispatch(call["name"], args)
              if isinstance(args, dict)
              else args
          )
          if reply.finish == "length" and isinstance(args, str):
            result += (
                f" Reply reached {self.max_output} token limit; write large"
                " files in smaller chunks."
            )
          self.messages.append(
              {"role": "tool", "tool_call_id": call["id"], "content": result}
          )

        await self._append_turn_status(turn_sigs, reply.calls.values())
        if self.prompt_tokens > self.compact_at():
          await self.compact()
    finally:
      await self.session.log(
          json.dumps({"event": "telemetry", **dataclasses.asdict(self.telemetry)})
      )

  def _has_budget_for_repair(self) -> bool:
    left = self.session.time_left()
    if left is not None and left < self.finish_margin + 120:
      return False
    rem = self._calls_remaining()
    return rem is None or rem >= 3

  def _has_budget_for_review(self) -> bool:
    left = self.session.time_left()
    if left is not None and left < self.finish_margin + 480:
      return False
    rem = self._calls_remaining()
    return rem is None or rem >= 8

  async def _append_turn_status(
      self,
      turn_sigs: list[str],
      turn_calls: Any = (),
  ) -> None:
    notes: list[str] = []
    interrupt_msg: str | None = None
    left = self.session.time_left()
    rem = self._calls_remaining()

    call_frac = (
        self.telemetry.model_calls / float(self.cfg.max_model_calls)
        if self.cfg.max_model_calls > 0
        else 0.0
    )
    time_frac = (
        max(0.0, 1.0 - (left / float(self._initial_time_left)))
        if (
            self._initial_time_left
            and self._initial_time_left > 0
            and left is not None
        )
        else 0.0
    )
    frac_used = max(call_frac, time_frac)

    if not self.toolbox.state.trivial_task and self._requested_deliverables:
      if not self._v1_unlocked:
        touched_hint = any(
            any(
                tok in (c.get("arguments") or "")
                for tok in ("output/", "submission", ".zip", ".ifc", "solution.py")
            )
            for c in (turn_calls or ())
            if isinstance(c, dict)
        )
        p1_target = self._phase1_call_target
        should_probe = (
            touched_hint
            or frac_used >= 0.25
            or (p1_target is not None and self.telemetry.model_calls >= max(3, p1_target - 8))
        )
        missing = list(self._requested_deliverables)
        if should_probe:
          missing = await verify.missing_requested_deliverables(
              self.toolbox, self._requested_deliverables
          )
          if not missing:
            self._v1_unlocked = True
            await self.session.log(
                f"phase2_unlocked at model_call={self.telemetry.model_calls}"
            )
            if left is not None:
              notes.append(f"{int(left // 60)} min left")
            if rem is not None:
              notes.append(f"{rem} total calls left")
            notes.append(
                "PHASE 2 UNLOCKED: v1 deliverables exist on disk; run"
                " optimization, checkpoint_incumbent, deterministic"
                " verification, and independent review"
            )

        if not self._v1_unlocked:
          names = ", ".join(
              os.path.basename(p) for p in self._requested_deliverables
          )
          if p1_target is not None:
            p1_rem = max(0, p1_target - self.telemetry.model_calls)
            notes.append(
                f"PHASE 1 (v1 deliverable): {p1_rem} calls left to write"
                f" {names} on disk"
            )
          elif self._initial_time_left and left is not None:
            p1_min_rem = max(
                0, int((left - self._initial_time_left * 0.55) // 60)
            )
            notes.append(
                f"PHASE 1 (v1 deliverable): {p1_min_rem} min left before"
                f" mandatory v1 packaging of {names}"
            )

          phase1_expired = (
              (p1_target is not None and self.telemetry.model_calls >= p1_target)
              or frac_used >= 0.45
              or (
                  left is not None
                  and left <= max(900.0, self.finish_margin * 4.0)
              )
          )
          if (
              phase1_expired
              and missing
              and (self.telemetry.model_calls - self._last_phase1_interrupt_call) >= 6
          ):
            self._last_phase1_interrupt_call = self.telemetry.model_calls
            interrupt_msg = (
                "PHASE 1 PACKAGING INTERRUPT: Your Phase 1 budget has expired"
                " and required deliverable(s) STILL DO NOT EXIST on disk:\n"
                + "\n".join(f"- {p}" for p in missing)
                + "\n\nSTOP all further source exploration, parameter sweeps,"
                " or secondary verification scripts immediately.\n"
                "On your VERY NEXT TURN:\n"
                "1. Generate each missing deliverable file incrementally (do"
                " not hold all deliverables inside one fragile giant script so"
                " a single syntax or library error never blocks creating the"
                " archive).\n"
                f"2. Write and verify {', '.join(missing)} exists and is"
                " non-empty on disk.\n"
                "Phase 2 (additional budget for optimization, deterministic"
                " verification, and independent review) unlocks ONLY after"
                " these file(s) exist on disk."
            )
      else:
        if left is not None:
          notes.append(f"{int(left // 60)} min left")
        if rem is not None:
          notes.append(f"{rem} model calls left")
          if rem <= 18:
            notes.append(
                "Deliverables exist on disk; finish verification and reply"
                " without tools soon so deterministic checks and independent"
                " review have budget to run"
            )
          if rem <= 8:
            notes.append("FINAL RESERVE: reply without tools now")
    else:
      if left is not None:
        notes.append(f"{int(left // 60)} min left")
      if rem is not None:
        notes.append(f"{rem} model calls left")
      if not self.toolbox.state.trivial_task:
        if (
            not self._world_pacing_sent
            and (frac_used >= 0.60 or (rem is not None and rem <= 30))
        ):
          self._world_pacing_sent = True
          interrupt_msg = (
              "PACING CHECKPOINT: You have used 60% of your budget. Prioritize"
              " writing required deliverables and completing confirmed world"
              " application actions now so deterministic verification and"
              " independent review have budget to run."
          )
        if rem is not None and rem <= 8:
          notes.append(
              "FINAL RESERVE: wrap up deliverables and reply without tools now"
          )

    sig = "|".join(turn_sigs)
    self._recent_call_sigs.append(sig)
    if len(self._recent_call_sigs) > 4:
      self._recent_call_sigs.pop(0)
    if (
        len(self._recent_call_sigs) == 4
        and len(set(self._recent_call_sigs)) == 1
    ):
      self.telemetry.stall_nudges += 1
      notes.append(
          "DIAGNOSTIC: identical tool call repeated 4 times; change approach"
      )
      self._recent_call_sigs.clear()

    if notes and self.messages and self.messages[-1]["role"] == "tool":
      self.messages[-1]["content"] += "\n[" + " | ".join(notes) + "]"
    if interrupt_msg:
      self.messages.append({"role": "user", "content": interrupt_msg})

  async def _run_review(self, worker_summary: str) -> tuple[bool, list[str]]:
    async def review_turn(
        msgs: list[dict[str, Any]],
        rtools: list[dict[str, Any]],
        tool_choice: str,
    ) -> Reply:
      return await self.complete(
          msgs,
          rtools,
          tool_choice=tool_choice,
          role="review",
          effort_override=self.cfg.reviewer_effort,
      )

    try:
      passed, findings, raw = await verify.run_independent_review(
          toolbox=self.toolbox,
          run_turn_fn=review_turn,
          parse_args_fn=parse_arguments,
          visible_fn=visible,
          task_instruction=self.session.instruction,
          worker_summary=worker_summary,
          max_turns=self.cfg.max_reviewer_turns,
      )
      await self.session.log(
          f"reviewer verdict: passed={passed} findings={len(findings)}"
          f" preview={raw[:300]}"
      )
      return passed, findings
    except (OutOfTime, CutOff, openai.OpenAIError, StreamCut) as exc:
      await self.session.log(f"reviewer skipped after error: {exc}")
      return True, []

  async def vision_call(self, image_b64: str, mime: str, prompt: str) -> str:
    """Runs one focused single turn visual read on the declared model."""
    rem = self._calls_remaining()
    if rem is not None and rem <= 2:
      return "error: call budget too low for additional visual inspection"
    messages = [{
        "role": "user",
        "content": [
            {"type": "text", "text": prompt},
            {
                "type": "image_url",
                "image_url": {"url": f"data:{mime};base64,{image_b64}"},
            },
        ],
    }]
    try:
      reply = await self.complete(
          messages,
          tools_list=[],
          tool_choice="none",
          role="vision",
          effort_override=self.cfg.vision_effort,
          allow_compact=False,
      )
      return visible(reply.text) or "(empty visual response)"
    except (OutOfTime, CutOff, openai.OpenAIError, StreamCut) as exc:
      return f"error: visual inspection model call failed: {exc}"

  async def finish(self, why: str) -> str:
    self.messages.append({
        "role": "user",
        "content": (
            f"{why} Stop calling tools now and reply with your final"
            " engineering summary: every deliverable path, key verified"
            " values, and confirmed world actions."
        ),
    })
    left = self.session.time_left()
    reserve = (
        0.0
        if left is None
        else left - max(5.0, float(taskbridge.time_share(left, 30)))
    )
    try:
      reply = await self.complete(
          self.messages,
          self.toolbox.tools,
          tool_choice="none",
          reserve=reserve,
          head="",
          role="worker",
      )
      text = visible(reply.text)
    except (CutOff, openai.OpenAIError, OutOfTime, StreamCut):
      text = ""
    return text or self.session.final_message

  async def complete(
      self,
      messages: list[dict[str, Any]],
      tools_list: list[dict[str, Any]],
      tool_choice: str = "auto",
      reserve: float | None = None,
      head: str | None = None,
      role: str = "worker",
      effort_override: str | None = None,
      allow_compact: bool = True,
  ) -> Reply:
    reserve_sec = self.finish_margin if reserve is None else reserve
    waits = iter(RETRY_WAITS)
    while True:
      try:
        reply = await self.stream(
            messages,
            tools_list,
            tool_choice,
            reserve_sec,
            head=head,
            effort_override=effort_override,
        )
        if reply.finish is None:
          raise StreamCut("stream ended without a finish reason")
        await self.record(reply, role=role, update_prompt=(messages is self.messages))
        return reply
      except openai.APIStatusError as exc:
        if exc.status_code == 400 and await self.remedy(
            str(exc), allow_compact=allow_compact and (messages is self.messages)
        ):
          continue
        if exc.status_code == 429 and DAILY_QUOTA_RE.search(str(exc)):
          await self.session.log(
              f"daily quota exhausted ({str(exc)[:220]}); wrapping up cleanly"
          )
          raise OutOfTime(str(exc)[:220]) from exc
        if exc.status_code == 429:
          tpm_match = TPM_LIMIT_RE.search(str(exc))
          if (
              tpm_match
              and allow_compact
              and messages is self.messages
              and self.estimate_prompt_tokens() > int(int(tpm_match.group(1)) * 0.8)
          ):
            await self.compact(force=True)
            self.cut_unread()
        if not (exc.status_code in (408, 409, 429) or exc.status_code >= 500):
          raise
        failure: Exception = exc
      except StreamBadRequest as exc:
        if await self.remedy(
            str(exc), allow_compact=allow_compact and (messages is self.messages)
        ):
          continue
        raise
      except (openai.APIError, StreamCut) as exc:
        failure = exc

      wait = next(waits, None)
      if wait is None:
        raise failure
      hint = RETRY_AFTER_RE.search(str(failure))
      if hint:
        wait = max(wait, min(120, int(float(hint.group(1))) + 2))
      left = self.session.time_left()
      if left is not None and left - wait < reserve_sec:
        await self.session.log(
            f"model call failed ({str(failure)[:240]}); no time to wait {wait}s"
        )
        raise OutOfTime(str(failure)[:240]) from failure
      await self.session.log(
          f"model call failed ({str(failure)[:240]}); retrying in {wait}s"
      )
      await asyncio.sleep(wait)

  async def remedy(self, error: str, allow_compact: bool = True) -> bool:
    if CONTEXT_FULL.search(error):
      sent, measured = self.max_output, self.learn_context(error)
      if measured and (self.room() or 0) >= MIN_OUTPUT and self.output_limit() < sent:
        return True
      if allow_compact and await self.compact(force=True):
        return True
      if not measured and self.output_limit() < sent:
        return True
      return allow_compact and self.cut_unread()
    return (
        self.use_responses(error)
        or self.use_max_tokens(error)
        or self.drop_effort(error)
        or self.shrink_output(error)
    )

  def use_responses(self, error: str) -> bool:
    if self.responses or not RESPONSES_ONLY.search(error):
      return False
    self.responses = True
    return True

  def use_max_tokens(self, error: str) -> bool:
    if (
        self.token_limit != "max_completion_tokens"
        or "max_completion_tokens" not in error
        or not UNSUPPORTED.search(error)
    ):
      return False
    self.token_limit = "max_tokens"
    return True

  def drop_effort(self, error: str) -> bool:
    if not self.effort or not re.search(r"reasoning[._]effort", error):
      return False
    self.effort = {}
    return True

  def shrink_output(self, error: str) -> bool:
    if UNSUPPORTED.search(error):
      return False
    limit = re.search(r"(\d+)\s*\(exclusive\)", error)
    stated = re.search(
        r"at most (\d+)|(\d+), which is the maximum|maximum (?:allowed"
        r" )?(?:number of )?(?:output|completion) tokens (?:is |of )?(\d+)",
        error,
        re.I,
    )
    if limit:
      new = int(limit.group(1)) - 1
    elif stated:
      new = int(next(g for g in stated.groups() if g))
    elif re.search(
        r"max_?(completion_)?tokens|maxOutputTokens|output tokens", error, re.I
    ):
      new = self.max_output // 2
    else:
      return False
    if new >= self.max_output or new < MIN_OUTPUT:
      return False
    self.output_ceiling = new
    return True

  def learn_context(self, error: str) -> bool:
    window, prompt = WINDOW_RE.search(error), PROMPT_RE.search(error)
    if window:
      self.context_window = int(next(g for g in window.groups() if g))
    if prompt:
      self.prompt_tokens = int(next(g for g in prompt.groups() if g))
    return bool(prompt and self.context_window)

  def room(self) -> int | None:
    return (
        self.context_window - self.prompt_tokens - CONTEXT_MARGIN
        if self.context_window
        else None
    )

  def output_limit(self) -> int:
    room = self.room()
    return (
        self.output_ceiling
        if room is None
        else max(MIN_OUTPUT, min(self.output_ceiling, room))
    )

  def compact_at(self) -> int:
    if not self.context_window:
      return self.cfg.compact_at_tokens
    room = min(self.output_ceiling, self.context_window // 2)
    return max(
        self.context_window // 4,
        min(
            self.cfg.compact_at_tokens,
            self.context_window - room - CONTEXT_MARGIN,
        ),
    )

  def estimate_prompt_tokens(self) -> int:
    return (
        sum(
            len(json.dumps({k: v for k, v in m.items() if k != "output_items"}))
            for m in self.messages
        )
        // 4
    )

  async def stream(
      self,
      messages: list[dict[str, Any]],
      tools_list: list[dict[str, Any]],
      tool_choice: str,
      reserve: float,
      head: str | None = None,
      effort_override: str | None = None,
  ) -> Reply:
    left = self.session.time_left()
    self.max_output = self.output_limit()
    reply = Reply()
    effort_kw = (
        {"reasoning_effort": effort_override}
        if (effort_override and self.effort)
        else dict(self.effort)
    )

    async def read() -> None:
      if self.responses:
        await self.respond(reply, messages, tools_list, tool_choice, effort_kw)
        return
      kwargs: dict[str, Any] = {
          "model": self.cfg.model,
          "messages": marked(messages, self.cache_mark),
          "stream": True,
          "stream_options": {"include_usage": True},
          **effort_kw,
          self.token_limit: self.max_output,
      }
      if tools_list:
        kwargs["tools"] = tools_list
        kwargs["tool_choice"] = tool_choice
      stream = await self.client.chat.completions.create(**kwargs)
      async for chunk in stream:
        reply.usage = chunk.usage or reply.usage
        if not chunk.choices:
          continue
        delta = chunk.choices[0].delta
        reply.finish = chunk.choices[0].finish_reason or reply.finish
        reply.text += delta.content or ""
        reply.reasoning += (
            getattr(delta, "reasoning_content", None)
            or getattr(delta, "reasoning", None)
            or ""
        )
        reply.extra = merged(reply.extra, extra_fields(delta, DELTA_FIELDS))
        for part in delta.tool_calls or []:
          reply.add_call(part)

    try:
      await asyncio.wait_for(read(), None if left is None else max(1.0, left - reserve))
    except (asyncio.TimeoutError, asyncio.CancelledError) as exc:
      if head is not None:
        self.session.final_message = (
            visible(head + reply.text) or self.session.final_message
        )
      if isinstance(exc, asyncio.CancelledError):
        raise
      raise CutOff() from None
    except openai.APIError as exc:
      said = {
          "message": getattr(exc, "message", None) or str(exc),
          "type": getattr(exc, "type", None),
          "code": getattr(exc, "code", None),
      }
      if isinstance(exc, openai.APIStatusError) or isinstance(
          stream_error(said), StreamCut
      ):
        raise
      raise StreamBadRequest(said["message"]) from exc

    for n, call in reply.calls.items():
      call["id"] = call["id"] or f"call_{n}_{len(messages)}"
      call["name"] = call["name"].split("<|")[0].strip()
    return reply

  async def respond(
      self,
      reply: Reply,
      messages: list[dict[str, Any]],
      tools_list: list[dict[str, Any]],
      tool_choice: str,
      effort_kw: dict[str, str],
  ) -> None:
    effort = effort_kw.get("reasoning_effort")
    kwargs: dict[str, Any] = {
        "model": self.cfg.model,
        "input": response_input(messages),
        "stream": True,
        "store": False,
        "include": ["reasoning.encrypted_content"],
        "max_output_tokens": self.max_output,
    }
    if tools_list:
      kwargs["tools"] = [
          {"type": "function", **t["function"], "strict": False}
          for t in tools_list
      ]
      kwargs["tool_choice"] = tool_choice
    if effort:
      kwargs["reasoning"] = {"effort": effort}
    stream = await self.client.responses.create(**kwargs)
    async for event in stream:
      kind = getattr(event, "type", "")
      if kind == "response.output_text.delta":
        reply.text += event.delta or ""
      elif kind in ("error", "response.failed"):
        raise stream_error(
            getattr(getattr(event, "response", None), "error", None) or event
        )
      elif kind in ("response.completed", "response.incomplete"):
        done = event.response
        items = [i.model_dump(exclude_none=True) for i in done.output or []]
        reply.extra = {"output_items": items}
        reply.text = "".join(
            part.get("text", "")
            for item in items
            if item.get("type") == "message"
            for part in item.get("content") or []
            if part.get("type") == "output_text"
        )
        for item in items:
          if item.get("type") == "function_call":
            reply.calls[len(reply.calls)] = {
                "id": item.get("call_id") or "",
                "name": item.get("name") or "",
                "arguments": item.get("arguments") or "",
                "extra": {},
                "function_extra": {},
            }
        reply.usage = chat_usage(done.usage)
        reason = getattr(done.incomplete_details, "reason", None)
        if kind == "response.completed":
          reply.finish = "tool_calls" if reply.calls else "stop"
        else:
          reply.finish = reason if reason == "content_filter" else "length"

  async def record(
      self, reply: Reply, role: str = "worker", update_prompt: bool = True
  ) -> None:
    self.telemetry.model_calls += 1
    if role == "worker":
      self.telemetry.worker_calls += 1
    elif role == "vision":
      self.telemetry.vision_calls += 1
    elif role == "review":
      self.telemetry.review_calls += 1
    elif role == "compaction":
      self.telemetry.compaction_calls += 1

    if reply.usage is None:
      if update_prompt:
        self.prompt_tokens = self.estimate_prompt_tokens()
      return
    inp = reply.usage.prompt_tokens or 0
    out = reply.usage.completion_tokens or 0
    cached = (
        getattr(
            getattr(reply.usage, "prompt_tokens_details", None),
            "cached_tokens",
            0,
        )
        or 0
    )
    if update_prompt:
      self.prompt_tokens = inp
    self.telemetry.cached_input_tokens += cached
    self.telemetry.fresh_input_tokens += max(0, inp - cached)
    self.telemetry.output_tokens += out
    await self.session.usage(self.cfg.model, inp, out, cached)

  def unread(self) -> list[dict[str, Any]]:
    last = max(
        (n for n, m in enumerate(self.messages) if m["role"] == "assistant"),
        default=0,
    )
    return [m for m in self.messages[last:] if m["role"] == "tool"]

  async def compact(self, force: bool = False) -> bool:
    """Compacts old turns at completed boundaries while injecting persistent state."""
    unread_ids = {id(m) for m in self.unread()}
    results = [
        (n, m) for n, m in enumerate(self.messages) if m["role"] == "tool"
    ]
    cuts = []
    size = max(self.estimate_prompt_tokens(), self.prompt_tokens if force else 0)
    for n, m in results if force else results[:-KEEP_RECENT_RESULTS]:
      if force and self.context_window and size <= self.compact_at():
        break
      if len(m["content"]) > 600 and id(m) not in unread_ids:
        size -= (len(m["content"]) - 400) // 4
        m["content"] = (
            m["content"][:400]
            + "\n[... shortened to save context; re read from file or scratch"
            " log if needed ...]"
        )
        cuts.append(n)
    if cuts:
      self.telemetry.compactions += 1
      await self.session.log(f"context: shortened {len(cuts)} old tool results")
      self.prompt_tokens = self.estimate_prompt_tokens()
      if (
          not force
          or not self.context_window
          or self.prompt_tokens <= self.compact_at()
      ):
        return True

    cut = len(self.messages) - 6
    while cut > 3 and self.messages[cut]["role"] == "tool":
      cut -= 1
    if cut < 10:
      return bool(cuts)
    try:
      notes = await self.stream(
          self.messages[:cut] + [{"role": "user", "content": SUMMARY_PROMPT}],
          tools_list=[],
          tool_choice="none",
          reserve=self.finish_margin,
          effort_override="medium",
      )
    except (openai.APIError, StreamCut, asyncio.TimeoutError) as exc:
      await self.session.log(f"context: summary failed ({str(exc)[:200]})")
      return bool(cuts)
    await self.record(notes, role="compaction", update_prompt=False)
    if notes.finish is None:
      return bool(cuts)
    text = visible(notes.text)
    if not text:
      return bool(cuts)
    state_block = self.toolbox.state.compact_summary()
    self.messages = (
        self.messages[:2]
        + [{
            "role": "user",
            "content": (
                "Earlier turns were compacted. Resume from these engineering"
                f" notes and persistent state:\n\n{text}\n\n{state_block}"
            ),
        }]
        + self.messages[cut:]
    )
    self.telemetry.compactions += 1
    await self.session.log(f"context: replaced {cut - 2} messages with notes")
    self.prompt_tokens = self.estimate_prompt_tokens()
    return True

  def cut_unread(self) -> bool:
    unread_msgs = [
        m for m in self.unread() if len(m["content"]) > 2 * UNREAD_KEEP
    ]
    if not unread_msgs:
      return False
    share = None
    if self.context_window:
      rest = (
          self.estimate_prompt_tokens()
          - sum(len(m["content"]) for m in unread_msgs) // 4
      )
      share = (self.compact_at() - rest) * 4 // len(unread_msgs)
    for m in unread_msgs:
      size = len(m["content"])
      keep = size // 2 if share is None or share >= size - 100 else share
      m["content"] = tools.clip(m["content"], max(UNREAD_KEEP, keep))
    self.prompt_tokens = self.estimate_prompt_tokens()
    return True
