---
name: "mcp-quickcheck"
description: "Checks configured MCP servers and basic connectivity. Invoke when users ask for MCP status or before using MCP-dependent workflows."
---

# MCP Quick Check

Purpose
- Enumerate configured MCP servers and verify basic readiness to reduce failures before workflows.

Checklist
- List all configured servers (names and commands).
- Validate server availability (connected/ready).
- If a server supports a “health” or simple list operation, attempt it and record status.
- Summarize any misconfiguration (missing command, env, tokens).

Workflow
1) Discover: Load the workspace MCP configuration and collect server definitions.
2) Probe: For each server:
   - Check that the server binary/command is resolvable.
   - Attempt a lightweight request (e.g., list repositories, ping, or version) if possible.
3) Report:
   - Ready servers with brief capability notes.
   - Unavailable servers with likely causes and next-step suggestions.

Output Format
- Title: “MCP Quick Check”
- Sections:
  - Servers (table: name | command | ready? | notes)
  - Recommendations (per server)

Example Prompt
“Run an MCP quick check and summarize server readiness and issues. Include concrete fix suggestions for any server that is not ready.”

Notes
- Do not include secrets in output.
- Keep results crisp and action-oriented. 
