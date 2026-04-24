# ZGC App — Prompt & Context Engineering

Overview
- Personal productivity app with user auth, user-scoped tasks, SQLite persistence, analytics, and MCP integrations.
- Adds PromptManager to build structured prompts from selectable context sources.
- Current stable snapshot: v5

Technology
- Streamlit UI
- SQLite (sqlite3)
- Pytest for tests
- MCP: Gitee (online), SQLite (read-only)
- Skills: code-reviewer, mcp-quickcheck, gitee-branch-auditor
- Logging: stdlib logging with console + size-based rotation (10MB -> .log.1, backupCount=1)

Key Modules
- app.py: UI, auth, tasks, prompt UI；新增“番茄钟”页面（计时器/阶段切换/统计/历史）
- app.py: UI, auth, tasks, prompt UI；新增高对比个性化主题、手账风周报、沉浸式番茄钟专注模式与强化四象限卡片状态
- app.py: UI, auth, tasks, prompt UI；任务管理页新增“自然语言快速录入”，支持按多行文本识别任务时间/标题/象限并批量写入
- run_app.py: 项目级 Streamlit 启动器；启动前自动准备本地 `.streamlit` 配置并关闭首次邮箱/统计提示，避免终端首次交互卡住
- launch_app.bat: Windows 双击启动入口；优先使用 `.venv\Scripts\python.exe`，否则回退到 `py` / `python` 启动 `run_app.py`
- app.py: 正式模式默认进入注册/登录页，不再自动注入 demo 用户；仅开发模式才允许自动载入 demo 账号与演示数据
- app.py: 番茄钟开发模式示例已改为仅生成 `pomodoro_sessions` 记录，不再创建“演示-工作/短休息/长休息”任务；旧版遗留演示任务会自动清理
- task_manager.py: users/tasks schema, CRUD, search/sort/history, CSV export
- pomodoro_manager.py: 番茄钟持久化（pomodoro_sessions 表）、record_session、统计（今日/总计）、历史查询
- weekly_report_manager.py: 个人周报持久化（weekly_reports 表）、周维度统计汇总、Markdown 周报草稿生成
- fastapi_server.py: FastAPI API + H5 静态页入口；支持单任务查询、完整任务 CRUD、截止时间/优先级/重复规则字段透传与统计看板
- web/: H5 首页/任务矩阵/任务编辑页；支持编辑、完成/删除、截止时间与重复任务展示
- web/: H5 首页/任务矩阵/任务编辑页；现已补充活泼高对比视觉、首页任务气压表、四象限异形卡片与拖拽高亮反馈
- prompt_manager.py: PromptConfig/PromptManager for context assembly
- natural_language_tasks.py: 自然语言任务解析器，支持“4月22日13点，看电影，重要不紧急”这类一句话录入并推断分类/优先级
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
- v4 notes: formal-user startup flow isolated from demo data, Windows double-click launcher for formal mode, and login page now renders without the main navigation shell above it
- v5 notes: bold paper-cut visual redesign across Streamlit and H5 pages, battery-style Pomodoro display with improved timer contrast, newspaper-like weekly report presentation, and refined formal/demo mode review flow
- 当前前端增强：切换为珊瑚橙主色和高对比四象限配色；Streamlit 首页增加任务气压表，番茄钟支持专注模式与全屏结束遮罩；周报页增加手账风贴纸、心情标签、实时预览与 Markdown/HTML 导出；`web/` H5 页面同步完成首页、矩阵、编辑页样式升级与拖拽反馈优化
- 当前周报布局：主区域按“周选择/标题心情 -> 数据贴纸 -> 编辑与预览 -> 操作与导出 -> 历史周报”排列，历史周报统一移到底部，减少编辑区视觉干扰
- 当前录入增强：任务管理页支持自然语言批量建任务，默认内置 3 条示例（看电影/开会/去漫展），可自动识别日期时间、全天事件、象限、分类和优先级
- 当前番茄钟约束：演示数据属于番茄钟模块，不进入任务管理；任务列表与统计展示会过滤旧版番茄钟演示任务
- 当前启动优化：默认建议通过 `python run_app.py` 启动，自动写入本地 `credentials.toml` / `config.toml` 并关闭 `gatherUsageStats`，减少首次运行阻塞
- 当前易用性优化：Windows 用户可直接双击 `launch_app.bat` 打开应用，无需手动输入命令；若缺少 Python 环境会在窗口内给出提示
- 当前访问隔离：双击 `launch_app.bat` 永远进入正式用户登录/注册入口；demo 与测试数据只在显式开发模式（如 `python run_app.py --dev`）下可见
- 当前登录页布局：未登录正式模式会先渲染独立登录/注册界面，不再显示顶部“个人能效管理 / 导航 / 首页”主界面壳层
- 当前视觉重构：Streamlit 与 `web/` H5 页面同步切换为旧纸张底色、纯黑描边、硬阴影与复古波普/便利贴风；番茄钟改为电池液面计时器+漫画气泡，四象限改为漂浮纸片纹理分区，周报改为报纸化标题与双栏预览
- 当前日历去重：日历月/周/日视图及“今日/本周”截止列表会按“标题 + 截止时间”去重展示，避免重复任务实例或旧数据导致同一天出现重复条目
- 当前架构蓝图：仓库新增 `APP_BLUEPRINT.md`，总结本项目的分层架构、目录模板、rules、skills、AI 提示词模板和发布清单，供未来复用类似 app 时直接参考
- 当前通用模板：仓库新增 `APP_GENERIC_TEMPLATE.md`，提供可直接复制给 AI 的通用项目填空模板，适合后续快速启动新的同类应用
- 当前产品介绍：仓库新增 `PRODUCT_INTRO.md`，提供一份面向最终用户的详细产品介绍与使用指南，突出核心功能、适用场景、使用流程与产品特色，可作为后续用户手册或展示文案基础
- 当前课程展示稿：仓库新增 `PRODUCT_INTRO_COURSEWORK.md`，提供更正式的课程展示版产品介绍，强化项目背景、设计目标、核心模块、产品亮点、应用价值与总结表达，适合答辩展示或课程材料整理

Usage Highlights
- Auth: PBKDF2‑SHA256 hashing; user_id scoping across queries
- UI: inline eye icon toggles password visibility; st.rerun for navigation；番茄钟支持开始/暂停/重置、工作/短/长休切换、关联任务与统计
- Prompt Tool: 普通模式默认隐藏；仅开发模式显示“打开提示词工具”按钮，按需弹出 PromptManager 面板
- 周报：支持选择周区间，基于任务创建/完成历史与番茄钟数据生成 Markdown 草稿，可编辑保存并查看历史周报
- 周报前端：支持心情标签、便签式数据概览、编辑区实时预览、历史卡片展示，以及导出 Markdown/HTML 供浏览器另存或打印
- 周报兼容：读取/保存历史周报时会自动清理旧版 HTML 标记，并按章节去掉重复条目，避免出现乱码和重复展示
- 周报示例：开发模式下可生成示例周报，但不再写入任务管理；旧版遗留的周报示例任务会自动清理
- 前后端分离入口：`FastAPI + H5` 已覆盖任务核心 CRUD、截止时间、优先级、重复任务与更完整统计项
- Exports: CSV with UTF‑8 BOM; category pie chart; completion history
- Logging: unified initialization via logging_config; TaskManager emits info logs on CRUD and auth; FastAPI logs HTTP requests
- Task Filters: Streamlit 支持状态过滤（全部/仅未完成/仅已完成）与一键清除已完成任务（作用域受当前用户影响）
- 四象限视图：每个象限默认直出前 5 个任务，超出部分收纳到可展开卡片，减少长列表撑高单个象限
- 四象限视觉：按象限和任务分类使用异形卡片、纹理背景、逾期呼吸边框、完成态勾选和图标化快捷操作
- 统计口径：顶部分类/象限统计、四象限视图与底部任务统计统一使用“当前状态筛选 + 标题去重后”的任务集合
 - Due Date/Time: 任务支持可选 due_at 字段（数据库迁移自动添加），UI 表单提供“设置截止时间”日期+时间输入；任务详情展示“截止时间”；CSV 导出包含 due_at 列

