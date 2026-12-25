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

"""Task container tools, persistent engineering state, visual inspection, and MCP bridge."""

from __future__ import annotations

import base64
import dataclasses
import hashlib
import json
import posixpath
import re
import shlex
import time
from typing import Any, Awaitable, Callable

import taskbridge

SCRATCH_ROOT = "/tmp/_harness"
TOOL_RESULT_CHARS = 24_000
DIRECT_MCP_CHARS = 40_000
MAX_TOOLS = 128
MAX_IMAGE_BYTES = 4_500_000
MAX_SCRATCH_LOG_BYTES = 40_000_000

IMAGE_MAGIC = (
    (b"\x89PNG\r\n\x1a\n", "image/png", ".png"),
    (b"\xff\xd8\xff", "image/jpeg", ".jpg"),
    (b"GIF8", "image/gif", ".gif"),
    (b"RIFF", "image/webp", ".webp"),
)

READ_VERBS = frozenset({
    "get",
    "list",
    "read",
    "search",
    "find",
    "query",
    "view",
    "fetch",
    "describe",
    "inspect",
    "show",
    "status",
    "check",
    "lookup",
    "count",
    "head",
    "stat",
    "export_preview",
})
REVERSIBLE_VERBS = frozenset({
    "draft",
    "save",
    "edit",
    "update",
    "annotate",
    "comment",
    "tag",
    "label",
    "append",
    "write",
    "set",
    "patch",
    "create_draft",
    "put",
})
CONSEQUENTIAL_VERBS = frozenset({
    "send",
    "reply",
    "forward",
    "submit",
    "publish",
    "approve",
    "reject",
    "close",
    "complete",
    "finalize",
    "issue",
    "delete",
    "remove",
    "archive",
    "dispatch",
    "notify",
    "assign",
    "sign",
    "open_work_package",
    "create_work_package",
    "create_ticket",
    "close_case",
    "close_ticket",
    "trigger",
    "execute",
})


def clip(text: str, limit: int = TOOL_RESULT_CHARS) -> str:
  """Truncates `text` in the middle when longer than `limit` characters."""
  if len(text) <= limit:
    return text
  head = limit * 2 // 3
  tail = limit - head
  return (
      f"{text[:head]}\n[... {len(text) - limit} characters omitted ...]\n"
      f"{text[-tail:]}"
  )


def unique_name(name: str, taken: Any) -> str:
  """Truncates `name` to 64 chars and appends `_2`, `_3`, ... if already used."""
  candidate, n = name[:64], 1
  while candidate in taken:
    n += 1
    candidate = f"{name[:63 - len(str(n))]}_{n}"
  return candidate


def detect_image_mime(data: bytes) -> tuple[str, str] | None:
  """Returns `(mime_type, extension)` if `data` starts with known image magic."""
  for prefix, mime, ext in IMAGE_MAGIC:
    if data.startswith(prefix):
      if prefix == b"RIFF" and data[8:12] != b"WEBP":
        continue
      return mime, ext
  return None


def classify_mcp_tool(
    name: str,
    description: str = "",
    input_schema: dict[str, Any] | None = None,
    annotations: dict[str, Any] | None = None,
) -> str:
  """Classifies an MCP tool into four task agnostic safety tiers.

  Returns one of: `observation`, `reversible_edit`, `consequential_action`,
  or `unknown`. Annotations are used as hints rather than absolute guarantees.
  """
  ann = annotations if isinstance(annotations, dict) else {}
  raw = f"{name} {description}".lower()
  tokens = [t for t in re.split(r"[^a-z0-9]+", name.lower()) if t]
  joined = "_".join(tokens)

  if ann.get("destructiveHint") is True:
    return "consequential_action"

  for verb in CONSEQUENTIAL_VERBS:
    if verb in joined or verb in tokens:
      return "consequential_action"

  # Description cues for outbound or irreversible mutations even when the name is generic.
  if re.search(
      r"\b(send\s+email|close\s+(the\s+)?case|issue\s+notice|"
      r"permanently\s+delete|create\s+work\s+package|submit\s+final|"
      r"approve\s+request|notify\s+recipient)\b",
      raw,
  ):
    return "consequential_action"

  if ann.get("readOnlyHint") is True:
    return "observation"

  if any(t in READ_VERBS for t in tokens[:2]):
    return "observation"

  if any(t in REVERSIBLE_VERBS for t in tokens):
    return "reversible_edit"

  # Inspect schema keys for outbound messaging clues when tool name is opaque.
  props = (
      (input_schema or {}).get("properties")
      if isinstance(input_schema, dict)
      else None
  )
  if isinstance(props, dict):
    keys = {k.lower() for k in props}
    if keys & {"recipients", "to", "cc", "bcc"} and keys & {"subject", "body"}:
      return "consequential_action"

  return "unknown"


def action_fingerprint(
    server_name: str, tool_name: str, arguments: dict[str, Any]
) -> str:
  """Returns a stable SHA 256 digest identifying an MCP action invocation."""
  payload = json.dumps(
      {"server": server_name, "tool": tool_name, "arguments": arguments},
      sort_keys=True,
      ensure_ascii=False,
      default=str,
  )
  return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


@dataclasses.dataclass
class EvidenceRecord:
  """One source grounded engineering fact captured during investigation."""

  id: str
  entity: str
  quantity: str
  value: str
  unit: str
  source: str
  location: str
  applies_when: str = ""
  note: str = ""
  revision: int = 1


@dataclasses.dataclass
class IncumbentRecord:
  """Snapshot of a candidate deliverable set and its verification results."""

  candidate_id: int
  label: str
  snapshot_dir: str
  files: list[str]
  checks_passed: int
  checks_failed: int
  checks_unresolved: int
  objective: float | None
  objective_direction: str
  evidence_revision: int
  verification_script: str
  stale: bool = False
  timestamp: float = dataclasses.field(default_factory=time.time)

  @property
  def feasible(self) -> bool:
    return self.checks_failed == 0 and self.checks_passed > 0


@dataclasses.dataclass
class ActionRecord:
  """Tracks one consequential world application mutation."""

  fingerprint: str
  server: str
  tool: str
  tier: str
  arguments_preview: str
  status: str  # pending, attempted, confirmed, uncertain
  response_preview: str = ""
  timestamp: float = dataclasses.field(default_factory=time.time)


class ProjectState:
  """Persistent engineering state surviving conversation compaction."""

  def __init__(self) -> None:
    self.evidence: list[EvidenceRecord] = []
    self.evidence_revision: int = 0
    self.incumbents: list[IncumbentRecord] = []
    self.actions: dict[str, ActionRecord] = {}
    self.touched_files: list[str] = []
    self.saved_images: list[str] = []
    self.visual_inspections: list[str] = []
    self.visual_source_files: list[str] = []
    self.bootstrap_summary: str = ""
    self.trivial_task: bool = False
    self.start_marker_path: str = f"{SCRATCH_ROOT}/.task_start"

  def add_touched(self, path: str) -> None:
    if path.startswith(SCRATCH_ROOT):
      return
    if path not in self.touched_files:
      self.touched_files.append(path)

  def add_evidence(
      self,
      entity: str,
      quantity: str,
      value: str,
      unit: str,
      source: str,
      location: str,
      applies_when: str = "",
      note: str = "",
  ) -> EvidenceRecord:
    self.evidence_revision += 1
    rec = EvidenceRecord(
        id=f"E{len(self.evidence) + 1:03d}",
        entity=entity,
        quantity=quantity,
        value=value,
        unit=unit,
        source=source,
        location=location,
        applies_when=applies_when,
        note=note,
        revision=self.evidence_revision,
    )
    self.evidence.append(rec)
    for inc in self.incumbents:
      if inc.evidence_revision < self.evidence_revision:
        inc.stale = True
    return rec

  def best_feasible_incumbent(self) -> IncumbentRecord | None:
    feasible = [inc for inc in self.incumbents if inc.feasible]
    if not feasible:
      return None

    def rank(inc: IncumbentRecord) -> tuple[int, float, int]:
      fresh = 0 if inc.stale else 1
      if inc.objective is not None:
        obj = (
            -inc.objective
            if inc.objective_direction.lower().startswith("min")
            else inc.objective
        )
      else:
        obj = float(inc.checks_passed)
      return (fresh, obj, inc.candidate_id)

    return max(feasible, key=rank)

  def to_dict(self) -> dict[str, Any]:
    return {
        "evidence_revision": self.evidence_revision,
        "evidence": [dataclasses.asdict(e) for e in self.evidence],
        "incumbents": [dataclasses.asdict(i) for i in self.incumbents],
        "actions": {k: dataclasses.asdict(v) for k, v in self.actions.items()},
        "touched_files": list(self.touched_files),
        "saved_images": list(self.saved_images),
    }

  def compact_summary(self, max_evidence: int = 20) -> str:
    """Builds a concise deterministic ledger injected across context compactions."""
    lines = ["## Persistent Engineering State"]
    if self.touched_files:
      lines.append(
          "Modified deliverables/files: " + ", ".join(self.touched_files[-25:])
      )
    if self.evidence:
      lines.append(
          f"Recorded evidence ({len(self.evidence)} items, rev"
          f" {self.evidence_revision}):"
      )
      for e in self.evidence[-max_evidence:]:
        cond = f" [{e.applies_when}]" if e.applies_when else ""
        lines.append(
            f"  {e.id}: {e.entity}.{e.quantity} = {e.value} {e.unit}{cond}"
            f" ({e.source} @ {e.location})"
        )
    if self.incumbents:
      best = self.best_feasible_incumbent()
      latest = self.incumbents[-1]
      lines.append(
          f"Latest incumbent #{latest.candidate_id} ({latest.label}):"
          f" pass={latest.checks_passed} fail={latest.checks_failed}"
          f" obj={latest.objective} stale={latest.stale}"
          f" dir={latest.snapshot_dir}"
      )
      if best and best.candidate_id != latest.candidate_id:
        lines.append(
            f"Best feasible incumbent #{best.candidate_id} ({best.label}):"
            f" obj={best.objective} dir={best.snapshot_dir}"
        )
    if self.actions:
      lines.append("World application actions:")
      for a in self.actions.values():
        lines.append(
            f"  [{a.status}] {a.server}__{a.tool} (fp={a.fingerprint})"
            f" {a.arguments_preview[:120]}"
        )
    return "\n".join(lines)


class MCPServer(taskbridge.MCPClient):
  """Client wrapper for one task MCP server that preserves image payloads."""

  def __init__(self, session: taskbridge.Session, spec: dict[str, Any]):
    super().__init__(session, spec["url"], client="ple-verify-harness")
    self.name = spec["name"]
    self.tools: list[dict[str, Any]] = []
    self._image_counter = 0

  async def start(self) -> None:
    await self.initialize()
    self.tools = await self.list_tools()

  async def call(
      self,
      name: str,
      arguments: dict[str, Any],
      save_image_fn: Callable[[bytes, str], Awaitable[str]] | None = None,
  ) -> str:
    """Calls an MCP tool and preserves both structured text and image outputs."""
    result = await self.call_tool(name, arguments)
    parts: list[str] = []
    content = (
        result.get("content") if isinstance(result.get("content"), list) else []
    )
    for item in content:
      if not isinstance(item, dict):
        continue
      kind = item.get("type")
      if kind == "text":
        parts.append(str(item.get("text", "")))
      elif kind == "image":
        raw_b64 = item.get("data") or ""
        mime = str(item.get("mimeType") or "image/png")
        if raw_b64 and save_image_fn is not None:
          try:
            raw_bytes = base64.b64decode(raw_b64)
            ext = {
                "image/png": ".png",
                "image/jpeg": ".jpg",
                "image/webp": ".webp",
                "image/gif": ".gif",
            }.get(mime, ".png")
            saved_path = await save_image_fn(raw_bytes, ext)
            parts.append(
                f"[MCP image saved to {saved_path} ({len(raw_bytes)} bytes,"
                f" {mime}); call inspect_visual on this path to read it]"
            )
          except Exception as exc:  # pylint: disable=broad-except
            parts.append(f"[MCP image decode error: {exc}]")
        else:
          parts.append(f"[MCP image ({mime}), raw bytes unavailable]")
      elif kind == "resource":
        parts.append(json.dumps(item.get("resource"))[:TOOL_RESULT_CHARS])
      elif kind == "resource_link":
        parts.append(json.dumps(item)[:TOOL_RESULT_CHARS])
      else:
        parts.append(f"[{kind or 'unknown'} content not shown]")
    if not parts and result.get("structuredContent") is not None:
      parts.append(json.dumps(result["structuredContent"]))
    text = "\n".join(parts) or "(no content)"
    return f"error: {text}" if result.get("isError") else text


def tool_spec(
    name: str, description: str, required: list[str], **properties: Any
) -> dict[str, Any]:
  """Builds an OpenAI function tool schema."""
  return {
      "type": "function",
      "function": {
          "name": name,
          "description": description,
          "parameters": {
              "type": "object",
              "properties": properties,
              "required": required,
          },
      },
  }


CORE_TOOLS = [
    tool_spec(
        "bash",
        "Run a bash command in the task container and return its exit code and"
        " output. Full stdout and stderr are preserved under /tmp/_harness so"
        " long outputs can be read later with read_file.",
        ["command"],
        command={"type": "string"},
        timeout_sec={
            "type": "integer",
            "description": "Timeout in seconds (default 120, max 600).",
        },
    ),
    tool_spec(
        "read_file",
        "Read a text file from the task container with line numbers. Supports"
        " optional 1 based offset and line limit for large files.",
        ["path"],
        path={"type": "string"},
        offset={"type": "integer", "description": "First line number (from 1)."},
        limit={"type": "integer", "description": "Max lines (default 400)."},
    ),
    tool_spec(
        "write_file",
        "Create or overwrite a text file in the task container; parent"
        " directories are created automatically.",
        ["path", "content"],
        path={"type": "string"},
        content={"type": "string"},
        append={
            "type": "boolean",
            "description": "Append to end of file instead of overwriting.",
        },
    ),
    tool_spec(
        "edit_file",
        "Replace exact text in a file inside the task container. Fails if"
        " old_text matches multiple locations unless replace_all is true.",
        ["path", "old_text", "new_text"],
        path={"type": "string"},
        old_text={"type": "string"},
        new_text={"type": "string"},
        replace_all={"type": "boolean"},
    ),
    tool_spec(
        "record_evidence",
        "Record a verified governing engineering fact, limit, revision, or"
        " conflict in the persistent evidence register so it survives context"
        " compaction and tracks stale candidates.",
        ["entity", "quantity", "value", "unit", "source", "location"],
        entity={"type": "string"},
        quantity={"type": "string"},
        value={"type": "string"},
        unit={"type": "string"},
        source={"type": "string"},
        location={"type": "string"},
        applies_when={"type": "string"},
        note={"type": "string"},
    ),
    tool_spec(
        "checkpoint_incumbent",
        "Snapshot verified candidate deliverable files into scratch storage"
        " with check pass/fail counts and objective value so optimization can"
        " never overwrite a passing solution.",
        ["label", "files", "checks_passed", "checks_failed"],
        label={"type": "string"},
        files={"type": "array", "items": {"type": "string"}},
        checks_passed={"type": "integer"},
        checks_failed={"type": "integer"},
        checks_unresolved={"type": "integer"},
        objective={"type": "number"},
        objective_direction={
            "type": "string",
            "description": "'minimize' or 'maximize' when objective is set.",
        },
        verification_script={"type": "string"},
    ),
]

VISION_TOOL = tool_spec(
    "inspect_visual",
    "Render and visually inspect an image, PDF page, drawing, or Office"
    " document using a focused vision call on the active model. Optionally"
    " specify a 1 based page number, DPI, and normalized crop_box"
    " [x0, y0, x1, y1] in 0..1 to read dense callouts or tables.",
    ["path", "question"],
    path={"type": "string"},
    question={
        "type": "string",
        "description": "Specific engineering items, labels, or numbers to read.",
    },
    page={"type": "integer", "description": "1 based page number for PDFs."},
    dpi={"type": "integer", "description": "Render DPI (default 180, max 300)."},
    crop_box={
        "type": "array",
        "items": {"type": "number"},
        "description": "Optional [x0, y0, x1, y1] normalized coordinates 0..1.",
    },
)

MCP_LAZY_TOOLS = [
    tool_spec(
        "mcp_find",
        "Search the task MCP tool catalog and return matching schemas and"
        " safety tiers.",
        ["query"],
        query={"type": "string"},
    ),
    tool_spec(
        "mcp_call",
        "Invoke one task MCP tool by its listed name.",
        ["tool", "arguments"],
        tool={"type": "string"},
        arguments={"type": "object"},
    ),
]


BOOTSTRAP_SCRIPT = r"""
import importlib.util, json, os, shutil

roots = []
for cand in [os.getcwd(), "/filesystem", "/app/output"]:
    rp = os.path.realpath(cand)
    if os.path.isdir(cand) and rp not in [os.path.realpath(r) for r in roots]:
        roots.append(cand)

SKIP = {".git", "node_modules", "__pycache__", ".venv", ".apps_data", ".cache"}
files = []
total_files = 0
for root in roots:
    for cur, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP)
        for fn in sorted(names):
            total_files += 1
            if len(files) < 160:
                p = os.path.join(cur, fn)
                try:
                    sz = os.path.getsize(p)
                except OSError:
                    sz = -1
                files.append({"path": p, "bytes": sz})

pkgs = [
    "numpy", "scipy", "pandas", "openpyxl", "pypdf", "fitz", "pdf2image",
    "PIL", "docx", "pptx", "ifcopenshell", "ezdxf", "ortools", "pulp",
    "cvxpy", "sympy", "matplotlib", "yaml",
]
available_pkgs = [p for p in pkgs if importlib.util.find_spec(p) is not None]
bins = ["pdftoppm", "pdfinfo", "libreoffice", "soffice", "gs", "unzip", "python3"]
available_bins = [b for b in bins if shutil.which(b)]

os.makedirs("/tmp/_harness", exist_ok=True)
with open("/tmp/_harness/.task_start", "w", encoding="utf-8") as fh:
    fh.write("start\n")
summary = {
    "roots": roots,
    "total_files": total_files,
    "files": files,
    "python_packages": available_pkgs,
    "cli_tools": available_bins,
}
with open("/tmp/_harness/bootstrap.json", "w", encoding="utf-8") as fh:
    json.dump(summary, fh, indent=2)
print(json.dumps(summary))
"""


class ToolBox:
  """Manages built in tools, MCP servers, visual inspection, and project state."""

  def __init__(
      self,
      session: taskbridge.Session,
      enable_vision: bool = True,
      finish_margin_sec: float = 180.0,
      vision_callback: Callable[[str, str, str], Awaitable[str]] | None = None,
      pre_action_hook: Callable[
          [ToolBox, str, str, dict[str, Any], str], Awaitable[str | None]
      ]
      | None = None,
  ) -> None:
    self.session = session
    self.enable_vision = enable_vision
    self.finish_margin_sec = finish_margin_sec
    self.vision_callback = vision_callback
    self.pre_action_hook = pre_action_hook
    self.state = ProjectState()
    self.tools: list[dict[str, Any]] = list(CORE_TOOLS)
    if enable_vision:
      self.tools.append(VISION_TOOL)
    self.mcp: dict[str, tuple[MCPServer, dict[str, Any], str]] = {}
    self._cmd_seq = 0
    self._img_seq = 0

  def resolve(self, path: str) -> str:
    if path.startswith("/"):
      return posixpath.normpath(path)
    return posixpath.normpath(posixpath.join(self.session.workdir, path))

  async def persist_state(self) -> None:
    try:
      await self.session.write_file(
          f"{SCRATCH_ROOT}/state.json",
          json.dumps(self.state.to_dict(), indent=2),
      )
    except taskbridge.TaskError:
      pass

  async def _save_image_bytes(self, data: bytes, ext: str) -> str:
    self._img_seq += 1
    path = f"{SCRATCH_ROOT}/mcp_img_{self._img_seq}{ext}"
    await self.session.write_file(path, data)
    self.state.saved_images.append(path)
    return path

  async def connect_mcp(self) -> str:
    """Connects to task MCP servers and registers direct or lazy discovery tools."""
    for spec in self.session.mcp_servers:
      server = MCPServer(self.session, spec)
      try:
        await server.start()
      except (taskbridge.TaskError, RuntimeError, ValueError) as exc:
        await self.session.log(f"MCP server {server.name} unavailable: {exc}")
        continue
      for t in server.tools:
        raw_name = re.sub(r"[^A-Za-z0-9_-]", "_", f"{server.name}__{t['name']}")
        key = unique_name(raw_name, self.mcp)
        tier = classify_mcp_tool(
            t["name"],
            str(t.get("description") or ""),
            t.get("inputSchema"),
            t.get("annotations"),
        )
        self.mcp[key] = (server, t, tier)
      await self.session.log(
          f"MCP server {server.name}: {len(server.tools)} tools"
      )
    if not self.mcp:
      return ""

    functions = [
        {
            "type": "function",
            "function": {
                "name": key,
                "description": (
                    f"[{tier}] {(t.get('description') or t['name'])[:980]}"
                ),
                "parameters": (
                    {
                        k: v
                        for k, v in (t.get("inputSchema") or {}).items()
                        if k != "$schema"
                    }
                    or {"type": "object", "properties": {}}
                ),
            },
        }
        for key, (_, t, tier) in self.mcp.items()
    ]
    if (
        len(json.dumps(functions)) <= DIRECT_MCP_CHARS
        and len(self.tools) + len(functions) <= MAX_TOOLS
    ):
      self.tools += functions
      return (
          "\n\nThe task provides MCP application tools named `<server>__<tool>`."
          " World application mutations are graded alongside files; verify"
          " recipients, IDs, and state before issuing consequential actions."
      )
    self.tools += MCP_LAZY_TOOLS
    by_server: dict[str, list[str]] = {}
    for key, (server, _, tier) in self.mcp.items():
      tag = "*" if tier == "consequential_action" else ""
      by_server.setdefault(server.name, []).append(f"{key}{tag}")
    catalog = "\n".join(
        f"{srv} ({len(names)} tools): {', '.join(names[:80])}"
        + (f" ... (+{len(names) - 80} more)" if len(names) > 80 else "")
        for srv, names in by_server.items()
    )
    return (
        "\n\nThe task provides MCP application tools listed below"
        " (`*` marks consequential actions). Call `mcp_find` for parameter"
        " schemas, then `mcp_call` to run a tool:\n"
        + catalog
    )

  async def bootstrap(self) -> str:
    """Runs a fast zero LLM token preflight inventory inside the task container."""
    # Detect trivial smoke tests to skip heavy workspace inventory.
    short_prompt = len(self.session.instruction.strip()) < 320
    if short_prompt and not self.mcp:
      probe = await self.session.exec(
          "ls -A | head -n 10 | wc -l", timeout_sec=10
      )
      try:
        count = int(probe["output"].strip().splitlines()[-1])
      except (ValueError, IndexError):
        count = 99
      if count <= 3:
        self.state.trivial_task = True
        return ""

    cmd = f"python3 -c {shlex.quote(BOOTSTRAP_SCRIPT)}"
    try:
      res = await self.session.exec(cmd, timeout_sec=20)
    except taskbridge.TaskError:
      return ""
    if res["exit_code"] != 0:
      return ""
    try:
      data = json.loads(res["output"].strip().splitlines()[-1])
    except (ValueError, IndexError):
      return ""

    files = data.get("files") or []
    total = data.get("total_files", len(files))
    pkgs = ", ".join(data.get("python_packages") or []) or "none detected"
    bins = ", ".join(data.get("cli_tools") or []) or "none detected"
    visual_exts = (".pdf", ".dxf", ".dwg", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".ifc")
    visual_files = [
        f["path"]
        for f in files
        if str(f.get("path", "")).lower().endswith(visual_exts)
    ]
    self.state.visual_source_files = visual_files
    visual_note = ""
    if visual_files:
      sample_vis = ", ".join(visual_files[:12])
      extra_vis = f" (+{len(visual_files) - 12} more)" if len(visual_files) > 12 else ""
      visual_note = (
          f"\nVisual / drawing / CAD sources ({len(visual_files)}): "
          f"{sample_vis}{extra_vis}"
          "\n  -> Use `inspect_visual` (with `page` and zoomed `crop_box`) on key drawings, plan sheets, title blocks, and schedules rather than relying on raw text extraction alone."
      )
    preview_lines = [
        f"  {f['path']} ({f['bytes']} B)" for f in files[:45]
    ]
    if total > 45:
      preview_lines.append(
          f"  ... ({total} total files; full index saved at"
          f" {SCRATCH_ROOT}/bootstrap.json)"
      )
    manifest = (
        "\n\n## Preflight Workspace Inventory (Deterministic)\n"
        f"Roots: {', '.join(data.get('roots') or [])}\n"
        f"Python packages: {pkgs}\n"
        f"CLI tools: {bins}"
        f"{visual_note}\n"
        "Files:\n"
        + "\n".join(preview_lines)
    )
    self.state.bootstrap_summary = manifest
    return manifest

  def find_mcp(self, query: str) -> str:
    words = [w for w in re.split(r"[^a-z0-9]+", query.lower()) if w]

    def score(item: tuple[str, tuple[MCPServer, dict[str, Any], str]]) -> int:
      name, (_, t, _) = item
      text = f"{name} {t.get('description') or ''}".lower()
      return (
          (query == name) * 100
          + sum(w in name.lower() for w in words) * 3
          + sum(w in text for w in words)
      )

    best = [
        item
        for item in sorted(self.mcp.items(), key=score, reverse=True)[:8]
        if score(item) > 0
    ]
    if not best:
      return f"no MCP tool matches {query!r}; check server catalog in system prompt"
    found = [
        f"{name} [tier={tier}]: {(t.get('description') or '')[:400]}\n"
        f"parameters: {json.dumps(t.get('inputSchema') or {})}"
        for name, (_, t, tier) in best
    ]
    while len(found) > 1 and len("\n\n".join(found)) > TOOL_RESULT_CHARS:
      found.pop()
    return "\n\n".join(found)

  async def dispatch(
      self, name: str, args: dict[str, Any], read_only: bool = False
  ) -> str:
    """Executes one tool call, enforcing read only mode for the reviewer."""
    await self.session.log(f"{name} {json.dumps(args, default=str)[:400]}")
    try:
      if name == "mcp_call":
        target = str(args.get("tool", ""))
        m_args = args.get("arguments") or {}
        if isinstance(m_args, str):
          m_args = json.loads(m_args)
        if not isinstance(m_args, dict):
          return "error: mcp_call arguments must be a JSON object"
        return await self._invoke_mcp(target, m_args, read_only=read_only)
      if name in self.mcp:
        return await self._invoke_mcp(name, args, read_only=read_only)
      if name == "mcp_find":
        return self.find_mcp(str(args.get("query", "")))
      if read_only and name in (
          "write_file",
          "edit_file",
          "record_evidence",
          "checkpoint_incumbent",
      ):
        return f"error: {name} is disabled in read only verification mode"
      handlers = {
          "bash": self.bash,
          "read_file": self.read_file,
          "write_file": self.write_file,
          "edit_file": self.edit_file,
          "inspect_visual": self.inspect_visual,
          "record_evidence": self.record_evidence,
          "checkpoint_incumbent": self.checkpoint_incumbent,
      }
      fn = handlers.get(name)
      if fn is None:
        return f"error: unknown tool {name!r}"
      return clip(await fn(**args))
    except taskbridge.TaskError as exc:
      return f"error: {exc}"
    except (
        AttributeError,
        KeyError,
        TypeError,
        ValueError,
        RuntimeError,
    ) as exc:
      return f"error: {type(exc).__name__}: {exc}"

  async def _invoke_mcp(
      self, key: str, args: dict[str, Any], read_only: bool = False
  ) -> str:
    if key not in self.mcp:
      return f"error: unknown MCP tool {key!r}; use mcp_find"
    server, spec, tier = self.mcp[key]
    if read_only and tier != "observation":
      return (
          f"error: MCP tool {key!r} has tier={tier} and cannot run in read"
          " only verification mode"
      )
    fp = action_fingerprint(server.name, spec["name"], args)
    if tier == "consequential_action" and self.pre_action_hook is not None:
      blocked = await self.pre_action_hook(
          self, server.name, spec["name"], args, tier
      )
      if blocked:
        return blocked

    if tier == "consequential_action":
      self.state.actions[fp] = ActionRecord(
          fingerprint=fp,
          server=server.name,
          tool=spec["name"],
          tier=tier,
          arguments_preview=json.dumps(args, default=str)[:300],
          status="attempted",
      )
      await self.persist_state()

    try:
      out = await server.call(
          spec["name"], args, save_image_fn=self._save_image_bytes
      )
    except (taskbridge.TaskError, RuntimeError, TimeoutError) as exc:
      if tier == "consequential_action":
        self.state.actions[fp].status = "uncertain"
        self.state.actions[fp].response_preview = str(exc)[:300]
        await self.persist_state()
        return (
            f"error (UNCERTAIN WORLD ACTION fp={fp}): {exc}. The action may"
            " have persisted inside the world app. Query application history"
            " or sent items BEFORE retrying to avoid duplicate issuance."
        )
      return f"error: {exc}"

    if tier == "consequential_action":
      is_err = out.startswith("error:")
      self.state.actions[fp].status = "uncertain" if is_err else "confirmed"
      self.state.actions[fp].response_preview = out[:300]
      await self.persist_state()
    return clip(out)

  async def bash(self, command: str, timeout_sec: int = 120) -> str:
    """Runs bash inside the task container and preserves full output in scratch."""
    cap = int(self.session.limits.get("exec_timeout_sec") or 600)
    left = self.session.time_left()
    if left is not None:
      cap = min(cap, max(1, int(left - self.finish_margin_sec)))
    timeout = taskbridge.positive_int(timeout_sec, 120, cap)

    self._cmd_seq += 1
    log_path = f"{SCRATCH_ROOT}/cmd_{self._cmd_seq}.log"
    # Preserve full stdout+stderr before evaluator 100 KB cap while keeping exact exit code.
    wrapped = (
        f"mkdir -p {SCRATCH_ROOT} && "
        f"( {command}\n) > {shlex.quote(log_path)} 2>&1; "
        f"rc=$?; "
        f"cat {shlex.quote(log_path)}; "
        f"exit $rc"
    )
    result = await self.session.exec(wrapped, timeout)
    note = " (timed out)" if result.get("timed_out") else ""
    output = result.get("output") or "(no output)"
    truncated_note = ""
    if result.get("truncated") or len(output) > TOOL_RESULT_CHARS:
      truncated_note = (
          f"\n[full command output preserved at {log_path}; use read_file with"
          " offset/limit to inspect omitted lines]"
      )
    return f"exit code {result['exit_code']}{note}\n{output}{truncated_note}"

  async def read_file(
      self, path: str, offset: int | None = None, limit: int = 400
  ) -> str:
    """Reads a text file with line numbers and optional pagination."""
    resolved = self.resolve(path)
    data = await self.session.read_file(resolved)
    img = detect_image_mime(data)
    if img is not None:
      mime, _ = img
      return (
          f"{resolved} is a {mime} image ({len(data)} bytes). Call"
          f" inspect_visual(path={resolved!r}, question=...) to read it."
      )
    if b"\0" in data[:8192]:
      return (
          f"{resolved} is a binary file ({len(data)} bytes). Use bash with"
          " python3 (openpyxl, pypdf, ifcopenshell, zipfile) or inspect_visual"
          " for PDFs and Office documents."
      )
    text = data.decode("utf-8", "replace")
    if not text:
      return "(empty file)"
    lines = text.splitlines()
    start = max(1, int(offset or 1))
    count = max(1, min(int(limit or 400), 2000))
    window = lines[start - 1 : start - 1 + count]
    numbered = [f"{start + i}: {ln}" for i, ln in enumerate(window)]
    header = (
        f"[file {resolved}: showing lines {start}..{start + len(window) - 1}"
        f" of {len(lines)}]\n"
    )
    return header + "\n".join(numbered)

  async def write_file(
      self, path: str, content: str, append: bool = False
  ) -> str:
    resolved = self.resolve(path)
    size = await self.session.write_file(resolved, content, append=bool(append))
    self.state.add_touched(resolved)
    return f"wrote {size} bytes to {resolved}"

  async def edit_file(
      self, path: str, old_text: str, new_text: str, replace_all: bool = False
  ) -> str:
    resolved = self.resolve(path)
    text = (await self.session.read_file(resolved)).decode("utf-8")
    count = text.count(old_text) if old_text else 0
    if count == 0:
      return f"error: old_text not found in {resolved}"
    if count > 1 and not replace_all:
      return (
          f"error: old_text matched {count} times in {resolved}; include more"
          " surrounding lines or pass replace_all=true"
      )
    updated = text.replace(old_text, new_text, -1 if replace_all else 1)
    await self.session.write_file(resolved, updated)
    self.state.add_touched(resolved)
    return f"replaced {count if replace_all else 1} occurrence(s) in {resolved}"

  async def record_evidence(
      self,
      entity: str,
      quantity: str,
      value: str,
      unit: str,
      source: str,
      location: str,
      applies_when: str = "",
      note: str = "",
  ) -> str:
    rec = self.state.add_evidence(
        entity=str(entity),
        quantity=str(quantity),
        value=str(value),
        unit=str(unit),
        source=str(source),
        location=str(location),
        applies_when=str(applies_when or ""),
        note=str(note or ""),
    )
    await self.persist_state()
    return (
        f"recorded {rec.id} (rev {rec.revision}): {rec.entity}.{rec.quantity} ="
        f" {rec.value} {rec.unit} from {rec.source} @ {rec.location}"
    )

  async def checkpoint_incumbent(
      self,
      label: str,
      files: list[str],
      checks_passed: int,
      checks_failed: int,
      checks_unresolved: int = 0,
      objective: float | None = None,
      objective_direction: str = "",
      verification_script: str = "",
  ) -> str:
    cand_id = len(self.state.incumbents) + 1
    snap_dir = f"{SCRATCH_ROOT}/incumbents/cand_{cand_id}"
    resolved_files = [self.resolve(f) for f in files]
    for rf in resolved_files:
      self.state.add_touched(rf)

    script = (
        "import json, os, shutil, sys\n"
        "snap = sys.argv[1]\n"
        "files = json.loads(sys.argv[2])\n"
        "os.makedirs(snap, exist_ok=True)\n"
        "copied, missing = [], []\n"
        "for p in files:\n"
        "    if os.path.isfile(p):\n"
        "        rel = p.lstrip('/')\n"
        "        dst = os.path.join(snap, rel)\n"
        "        os.makedirs(os.path.dirname(dst), exist_ok=True)\n"
        "        shutil.copy2(p, dst)\n"
        "        copied.append(p)\n"
        "    else:\n"
        "        missing.append(p)\n"
        "print(json.dumps({'copied': copied, 'missing': missing}))\n"
    )
    cmd = (
        f"python3 -c {shlex.quote(script)} {shlex.quote(snap_dir)}"
        f" {shlex.quote(json.dumps(resolved_files))}"
    )
    res = await self.session.exec(cmd, timeout_sec=60)
    if res["exit_code"] != 0:
      return f"error: incumbent snapshot failed: {res['output'][:400]}"
    info = json.loads(res["output"].strip().splitlines()[-1])
    if info.get("missing"):
      return f"error: cannot checkpoint missing files: {info['missing']}"

    rec = IncumbentRecord(
        candidate_id=cand_id,
        label=label,
        snapshot_dir=snap_dir,
        files=info["copied"],
        checks_passed=int(checks_passed),
        checks_failed=int(checks_failed),
        checks_unresolved=int(checks_unresolved),
        objective=float(objective) if objective is not None else None,
        objective_direction=str(objective_direction or ""),
        evidence_revision=self.state.evidence_revision,
        verification_script=str(verification_script or ""),
    )
    self.state.incumbents.append(rec)
    await self.persist_state()
    best = self.state.best_feasible_incumbent()
    best_note = (
        f"; current best feasible is #{best.candidate_id} ({best.label})"
        if best
        else "; no verified feasible incumbent yet"
    )
    return (
        f"saved incumbent #{cand_id} ({label}) to {snap_dir}: "
        f"pass={rec.checks_passed}, fail={rec.checks_failed}, "
        f"unresolved={rec.checks_unresolved}, objective={rec.objective}"
        f"{best_note}"
    )

  async def inspect_visual(
      self,
      path: str,
      question: str,
      page: int | None = None,
      dpi: int = 180,
      crop_box: list[float] | None = None,
  ) -> str:
    """Renders or crops an engineering document/image and runs a focused vision read."""
    if not self.enable_vision or self.vision_callback is None:
      return "error: visual inspection is disabled in this configuration"

    resolved = self.resolve(path)
    self._img_seq += 1
    out_png = f"{SCRATCH_ROOT}/vis_{self._img_seq}.png"
    clamped_dpi = max(72, min(int(dpi or 180), 300))
    page_num = max(1, int(page or 1))
    crop_json = json.dumps(crop_box) if crop_box else "null"

    render_script = r"""
import json, os, shutil, subprocess, sys

src, out_png, page_num, dpi, crop_raw = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
crop = json.loads(crop_raw)
os.makedirs(os.path.dirname(out_png), exist_ok=True)
if not os.path.isfile(src):
    print(json.dumps({"ok": False, "error": f"file not found: {src}"}))
    sys.exit(0)

ext = os.path.splitext(src)[1].lower()
work_img = out_png
pdf_src = src

if ext in (".docx", ".xlsx", ".pptx", ".odt", ".ods"):
    lo = shutil.which("libreoffice") or shutil.which("soffice")
    if not lo:
        print(json.dumps({"ok": False, "error": f"libreoffice unavailable to render {ext}"}))
        sys.exit(0)
    tmp_dir = out_png + "_lo"
    os.makedirs(tmp_dir, exist_ok=True)
    r = subprocess.run([lo, "--headless", "--convert-to", "pdf", "--outdir", tmp_dir, src], capture_output=True, text=True, timeout=120)
    pdfs = [os.path.join(tmp_dir, f) for f in os.listdir(tmp_dir) if f.lower().endswith(".pdf")]
    if r.returncode != 0 or not pdfs:
        print(json.dumps({"ok": False, "error": f"libreoffice render failed: {r.stderr[:300]}"}))
        sys.exit(0)
    pdf_src = pdfs[0]
    ext = ".pdf"

if ext == ".pdf":
    rendered = False
    try:
        import fitz
        doc = fitz.open(pdf_src)
        if page_num > len(doc):
            print(json.dumps({"ok": False, "error": f"page {page_num} exceeds PDF page count {len(doc)}"}))
            sys.exit(0)
        pix = doc[page_num - 1].get_pixmap(dpi=dpi)
        pix.save(work_img)
        rendered = True
    except Exception:
        pass
    if not rendered:
        pdftoppm = shutil.which("pdftoppm")
        if not pdftoppm:
            print(json.dumps({"ok": False, "error": "neither PyMuPDF (fitz) nor pdftoppm is installed"}))
            sys.exit(0)
        prefix = out_png[:-4]
        r = subprocess.run([pdftoppm, "-png", "-r", str(dpi), "-f", str(page_num), "-l", str(page_num), "-singlefile", pdf_src, prefix], capture_output=True, text=True, timeout=120)
        if r.returncode != 0 or not os.path.isfile(work_img):
            print(json.dumps({"ok": False, "error": f"pdftoppm failed: {r.stderr[:300]}"}))
            sys.exit(0)
elif ext in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tif", ".tiff"):
    shutil.copy2(src, work_img)
else:
    print(json.dumps({"ok": False, "error": f"unsupported visual extension: {ext}"}))
    sys.exit(0)

try:
    from PIL import Image
    im = Image.open(work_img)
    w, h = im.size
    if isinstance(crop, list) and len(crop) == 4:
        x0, y0, x1, y1 = [max(0.0, min(1.0, float(v))) for v in crop]
        if x1 > x0 and y1 > y0:
            im = im.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
    max_dim = 2200
    if max(im.size) > max_dim:
        im.thumbnail((max_dim, max_dim))
    im.save(out_png, format="PNG", optimize=True)
    w2, h2 = im.size
except Exception:
    w2, h2 = 0, 0

print(json.dumps({"ok": True, "path": out_png, "bytes": os.path.getsize(out_png), "width": w2, "height": h2}))
"""
    cmd = (
        f"python3 -c {shlex.quote(render_script)} {shlex.quote(resolved)}"
        f" {shlex.quote(out_png)} {page_num} {clamped_dpi}"
        f" {shlex.quote(crop_json)}"
    )
    res = await self.session.exec(cmd, timeout_sec=120)
    if res["exit_code"] != 0:
      return f"error: visual render failed: {res['output'][:400]}"
    try:
      info = json.loads(res["output"].strip().splitlines()[-1])
    except (ValueError, IndexError):
      return f"error: unexpected render output: {res['output'][:400]}"
    if not info.get("ok"):
      return f"error: {info.get('error', 'render failed')}"

    img_bytes = await self.session.read_file(info["path"])
    if len(img_bytes) > MAX_IMAGE_BYTES:
      return (
          f"error: rendered image {info['path']} is {len(img_bytes)} bytes"
          " (over 4.5 MB cap); retry with lower dpi or a tighter crop_box"
      )
    detected = detect_image_mime(img_bytes)
    mime = detected[0] if detected else "image/png"
    b64 = base64.b64encode(img_bytes).decode("ascii")
    prompt = (
        f"You are visually inspecting engineering artifact `{resolved}`"
        + (f" (page {page_num})" if page else "")
        + (f" crop={crop_box}" if crop_box else "")
        + ".\nAnswer the following question with exact identifiers, values,"
        " units, callouts, and spatial details directly visible in the image."
        " Explicitly flag any text that is blurry or uncertain instead of"
        " guessing.\n\nQuestion:\n"
        + question
    )
    answer = await self.vision_callback(b64, mime, prompt)
    if resolved not in self.state.visual_inspections:
      self.state.visual_inspections.append(resolved)
    return (
        f"[visual inspection of {resolved}"
        + (f" p.{page_num}" if page else "")
        + f" ({info.get('width', 0)}x{info.get('height', 0)} px,"
        f" saved at {info['path']})]\n{answer}"
    )
