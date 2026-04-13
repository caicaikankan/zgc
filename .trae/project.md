# ZGC App — Prompt & Context Engineering

Overview
- Personal productivity app with user auth, user-scoped tasks, SQLite persistence, analytics, and MCP integrations.
- Adds PromptManager to build structured prompts from selectable context sources.

Technology
- Streamlit UI
- SQLite (sqlite3)
- Pytest for tests
- MCP: Gitee (online), SQLite (read-only)
- Skills: code-reviewer, mcp-quickcheck, gitee-branch-auditor
- Logging: stdlib logging with console + size-based rotation (10MB -> .log.1, backupCount=1)

Key Modules
- app.py: UI, auth, tasks, prompt UI；新增“番茄钟”页面（计时器/阶段切换/统计/历史）
- task_manager.py: users/tasks schema, CRUD, search/sort/history, CSV export
- pomodoro_manager.py: 番茄钟持久化（pomodoro_sessions 表）、record_session、统计（今日/总计）、历史查询
- weekly_report_manager.py: 个人周报持久化（weekly_reports 表）、周维度统计汇总、Markdown 周报草稿生成
- prompt_manager.py: PromptConfig/PromptManager for context assembly
- logging_config.py: init_logging for console/file handlers (logs/<app>.log)
- tests/unit/*: unit tests for auth/filters/search/sort/logging/csv/counts
- tests/integration/*: integration tests for FastAPI API flows
- .trae/skills/*: skills definitions

Prompt & Context
- Sources:
  - User: username/email (if available)
  - Tasks: top N tasks with status/category/quadrant
  - Stats: totals, category counts, quadrants
  - Skills: available skill names
  - Notes: extra constraints/instructions
- Output:
  - Combines sources into a single prompt text; downloadable as prompt.txt

MCP
- SQLite MCP:
  - npx @berthojoris/mcp-sqlite-server
  - Conn string: sqlite:///E:/zgc_app/productivity_manager.db
  - Permissions: list,read
- Gitee MCP:
  - npx @gitee/mcp-gitee@latest

Release
- Run tests: python -m pytest -q
- Push main to Gitee
- Tag: Coursework_Submit_<section>
- Tag description: list new features concisely

Usage Highlights
- Auth: PBKDF2‑SHA256 hashing; user_id scoping across queries
- UI: inline eye icon toggles password visibility; st.rerun for navigation；番茄钟支持开始/暂停/重置、工作/短/长休切换、关联任务与统计
- 周报：支持选择周区间，基于任务创建/完成历史与番茄钟数据生成 Markdown 草稿，可编辑保存并查看历史周报
- Exports: CSV with UTF‑8 BOM; category pie chart; completion history
- Logging: unified initialization via logging_config; TaskManager emits info logs on CRUD and auth; FastAPI logs HTTP requests
- Task Filters: Streamlit 支持状态过滤（全部/仅未完成/仅已完成）与一键清除已完成任务（作用域受当前用户影响）
 - Due Date/Time: 任务支持可选 due_at 字段（数据库迁移自动添加），UI 表单提供“设置截止时间”日期+时间输入；任务详情展示“截止时间”；CSV 导出包含 due_at 列

