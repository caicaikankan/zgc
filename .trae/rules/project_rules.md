# ZGC App — Project Rules

General
- Keep repository tidy; exclude caches/venv/.streamlit via .gitignore.
- Never commit secrets/tokens; keep MCP tokens in system config only.

Auth & Data
- Passwords: PBKDF2‑SHA256; never store plaintext.
- Tasks must be scoped by user_id when a user is set.
- SQLite: parameterized queries only; indices on category/quadrant/timestamps.
- Do not delete productivity_manager.db when SQLite MCP is configured to read it.

UI
- Use st.rerun instead of experimental_rerun.
- Password visibility: use inline eye icon injected into the input container.
- Keep placeholders and full-width buttons consistent with course style.

Testing
- Prefer pytest; keep tests under tests/unit/.
- Run python -m pytest -q before pushing or tagging.
- Use in-memory SQLite (db_path=":memory:") for unit tests where feasible.

MCP
- Gitee MCP: npx -y @gitee/mcp-gitee@latest.
- SQLite MCP: npx -y @berthojoris/mcp-sqlite-server sqlite:///E:/zgc_app/productivity_manager.db list,read.
- JSON commas: ensure commas between server entries; no trailing commas at end.

Skills
- code-reviewer: invoke on user request or pre-merge.
- mcp-quickcheck: verify MCP servers before MCP-dependent workflows.
- gitee-branch-auditor: audit branches/tags before releases/cleanup.

Prompt & Context
- Use PromptManager via the UI to assemble prompts.
- Include only necessary sources (user/tasks/stats/skills/notes) to keep prompts concise and relevant.

Conversation & Context Discipline
- Before any new conversation or task, read .trae/project.md to align on current project state and modules.
- When code changes are proposed/merged, update .trae/project.md to reflect new capabilities, modules, and release notes.

Release
- Push to main and create a tag for each coursework submission.
- Tag description must summarize implemented features.
- Resolve remote divergence with rebase before pushing.
