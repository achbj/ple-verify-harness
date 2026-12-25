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

"""WebSocket server entry point for ple-verify-harness."""

from __future__ import annotations

import sys

import harness
import taskbridge


async def solve(session: taskbridge.Session) -> str:
  """Runs the continuous engineering agent on one task session."""
  cfg = harness.Config.from_env()
  print(
      f"task: workdir={session.workdir} model={cfg.model}"
      f" effort={cfg.effort} mcp_servers={len(session.mcp_servers)}",
      file=sys.stderr,
      flush=True,
  )
  agent = harness.EngineeringAgent(session, cfg)
  return await agent.run()


if __name__ == "__main__":
  taskbridge.run(solve)
