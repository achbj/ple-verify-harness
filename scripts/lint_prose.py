#!/usr/bin/env python3
"""Prose linter for Markdown documentation and writeups.

Checks visible prose outside fenced code blocks, inline code spans, link
destinations, and Markdown table separator rows for:
1. Semicolons.
2. Hyphens, dashes, soft hyphens, and Unicode minus signs.
3. Common promotional or filler phrases cataloged on Wikipedia's Signs of AI
   writing guide.
"""

from __future__ import annotations

import pathlib
import re
import sys
import unicodedata

CODE_FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")
TABLE_SEP_RE = re.compile(r"^\s*\|?[\s:\-|]+\|?\s*$")
INLINE_CODE_RE = re.compile(r"`+[^`]*`+")
LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")
MATH_INLINE_RE = re.compile(r"\$[^$]+\$")
MATH_DISPLAY_RE = re.compile(r"^\s*(\$\$|\\\[|\\\])\s*$")
BULLET_PREFIX_RE = re.compile(r"^\s*[*+]\s+")

AI_CLICHE_PATTERNS = (
    r"\bpivotal\b",
    r"\btestament\b",
    r"\btapestry\b",
    r"\bdelve\b",
    r"\bseamlessly\b",
    r"\bfostering\b",
    r"\bboasts\b",
    r"\bvibrant\b",
    r"\bshowcases\b",
    r"\bgame\s+changer\b",
    r"\bcutting\s+edge\b",
    r"\bholistic\b",
    r"\bmeticulous(?:ly)?\b",
    r"\bleverage(?:s|d|ing)?\b",
    r"\brobust\b",
    r"\bcomprehensive\b",
    r"\bnoteworthy\b",
    r"\bunderscoring\s+the\s+importance\b",
    r"\bhighlighting\s+the\s+importance\b",
    r"\breflecting\s+the\s+continued\b",
    r"\benduring\s+legacy\b",
    r"\bcrucial\s+role\b",
    r"\bunlock(?:s|ed|ing)?\b",
    r"\belevat(?:e|es|ed|ing)\b",
)
AI_CLICHE_RES = tuple(re.compile(p, re.I) for p in AI_CLICHE_PATTERNS)


def strip_non_prose(line: str) -> str:
  """Removes inline code spans, URLs in links, and inline math from a line."""
  text = BULLET_PREFIX_RE.sub("", line)
  text = INLINE_CODE_RE.sub(" ", text)
  text = LINK_RE.sub(r"\1", text)
  text = MATH_INLINE_RE.sub(" ", text)
  return text


def is_forbidden_punct(ch: str) -> bool:
  """Returns True when a character is a semicolon or any dash/hyphen."""
  return (
      ch == chr(59)
      or unicodedata.category(ch) == "Pd"
      or ch in ("\u00ad", "\u2212")
  )


def lint_file(path: pathlib.Path) -> list[str]:
  """Returns a list of lint violation messages for `path`."""
  violations: list[str] = []
  in_fence = False
  fence_char = ""
  fence_len = 0
  in_math = False

  for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
    fence_match = CODE_FENCE_RE.match(raw)
    if fence_match:
      marker = fence_match.group(1)
      if not in_fence:
        in_fence = True
        fence_char = marker[0]
        fence_len = len(marker)
      elif marker[0] == fence_char and len(marker) >= fence_len:
        in_fence = False
      continue
    if in_fence:
      continue

    if MATH_DISPLAY_RE.match(raw):
      in_math = not in_math
      continue
    if in_math:
      continue

    if "|" in raw and TABLE_SEP_RE.match(raw):
      continue

    prose = strip_non_prose(raw)
    bad_chars = sorted(set(ch for ch in prose if is_forbidden_punct(ch)))
    for ch in bad_chars:
      name = unicodedata.name(ch, f"U+{ord(ch):04X}")
      violations.append(f"{path}:{lineno}: forbidden punctuation {name}")

    for regex in AI_CLICHE_RES:
      match = regex.search(prose)
      if match:
        violations.append(
            f"{path}:{lineno}: AI cliche wording {match.group(0)!r}"
        )

  return violations


def main(argv: list[str]) -> int:
  if not argv:
    print("Usage: lint_prose.py <markdown_file> [...]", file=sys.stderr)
    return 2
  all_violations: list[str] = []
  for arg in argv:
    all_violations.extend(lint_file(pathlib.Path(arg)))
  for message in all_violations:
    print(message)
  if not all_violations:
    print(f"OK: {len(argv)} file(s) passed prose checks.")
  return 1 if all_violations else 0


if __name__ == "__main__":
  raise SystemExit(main(sys.argv[1:]))
