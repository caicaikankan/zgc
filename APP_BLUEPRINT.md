# App Blueprint For AI Reuse

## Purpose

这份文档把 `zgc_app` 这类个人效率应用的可复用骨架总结出来，目标是让以后开发类似 app 时，AI 可以直接按这份蓝图搭建，而不是每次都从零摸索项目结构、模块边界、规则和发布流程。

适用场景：

- 个人效率管理类应用
- 带登录、多用户隔离、SQLite 持久化的轻量应用
- 同时包含 Streamlit 管理端和 H5/FastAPI 前后端分离入口
- 需要较强“AI 协作开发”流程约束的项目

## Product Shape

这个项目的产品形态可以抽象成下面 5 个能力域：

1. 用户与权限
- 注册、登录、密码加密、用户隔离

2. 任务管理
- 任务 CRUD、四象限、分类、优先级、截止时间、重复任务、状态筛选、导出

3. 专注系统
- 番茄钟、专注记录、历史、统计、任务关联

4. 周报系统
- 按周汇总任务与专注数据，生成、编辑、保存、导出周报

5. AI/上下文系统
- PromptManager、上下文装配、技能调用、规则约束、MCP 读写边界

## Architecture Layers

建议以后继续采用下面这套 4 层架构：

### 1. UI Layer

文件：

- `app.py`
- `web/index.html`
- `web/tasks.html`
- `web/new.html`

职责：

- Streamlit 负责主工作台、登录、任务管理、四象限、番茄钟、周报
- H5 页面负责轻量看板、矩阵、编辑页
- 所有页面只做展示、输入、交互，不直接承担复杂业务规则

### 2. Service / Domain Layer

文件：

- `task_manager.py`
- `pomodoro_manager.py`
- `weekly_report_manager.py`
- `natural_language_tasks.py`
- `prompt_manager.py`

职责：

- 封装业务规则
- 统一数据访问
- 负责跨页面复用逻辑
- 给 UI 提供稳定 API

原则：

- 新功能优先先落到 manager / service，再由 UI 调用
- 不把复杂 SQL 和大段业务判断散落在 `app.py`

### 3. API Layer

文件：

- `fastapi_server.py`
- `service.py`

职责：

- 暴露任务 CRUD 和统计接口
- 供 H5 页面访问
- 保证前后端分离版本可独立扩展

### 4. Infra / Tooling Layer

文件：

- `run_app.py`
- `launch_app.bat`
- `logging_config.py`
- `.trae/project.md`
- `.trae/rules/project_rules.md`
- `.trae/skills/*`

职责：

- 启动流程
- Windows 易用性
- 日志
- 项目上下文
- AI 规则
- 技能与流程约束

## Recommended Directory Template

以后做类似项目时，可以直接按这个目录模板初始化：

```text
your-app/
├─ app.py
├─ run_app.py
├─ launch_app.bat
├─ fastapi_server.py
├─ service.py
├─ task_manager.py
├─ pomodoro_manager.py
├─ weekly_report_manager.py
├─ natural_language_tasks.py
├─ prompt_manager.py
├─ logging_config.py
├─ requirements.txt
├─ pytest.ini
├─ .gitignore
├─ web/
│  ├─ index.html
│  ├─ tasks.html
│  ├─ new.html
│  └─ style.css
├─ tests/
│  ├─ conftest.py
│  ├─ integration/
│  └─ unit/
└─ .trae/
   ├─ project.md
   ├─ rules/
   └─ skills/
```

## Core Module Contract

### `task_manager.py`

负责：

- 用户表与任务表 schema
- 用户注册/登录
- 任务增删改查
- 四象限、分类、优先级、截止时间
- 状态筛选、CSV 导出
- 重复任务实例生成
- 历史记录与统计基础能力

不要做：

- 复杂页面渲染
- HTML 片段拼装

### `pomodoro_manager.py`

负责：

- `pomodoro_sessions` 持久化
- 记录工作/短休/长休 session
- 今日统计、累计统计、历史查询

不要做：

- 页面倒计时 UI
- 纯展示型格式化

### `weekly_report_manager.py`

负责：

- `weekly_reports` 持久化
- 周报 upsert / get / list / delete
- 按周汇总任务创建、任务完成、番茄钟统计
- 周报 Markdown 草稿生成
- 兼容旧版周报内容清洗

### `natural_language_tasks.py`

负责：

- 把自然语言输入解析成结构化任务
- 识别日期、时间、象限、分类、优先级

### `prompt_manager.py`

负责：

- 根据用户、任务、统计、技能、备注等来源拼 Prompt
- 控制上下文精简与可导出

## Data Model Checklist

类似项目建议至少具备这些数据实体：

### Users

- `id`
- `username`
- `password_hash`
- `created_at`

### Tasks

- `id`
- `user_id`
- `title`
- `description`
- `category`
- `quadrant`
- `priority`
- `completed`
- `due_at`
- `created_at`
- `updated_at`
- `recurrence_rule`

### Completion History

- `id`
- `task_id`
- `action`
- `timestamp`

### Pomodoro Sessions

- `id`
- `user_id`
- `task_id`
- `phase`
- `start_time`
- `end_time`
- `duration_sec`
- `completed`

### Weekly Reports

- `id`
- `user_id`
- `week_start`
- `week_end`
- `title`
- `content`
- `stats_json`
- `created_at`
- `updated_at`

## Rules To Keep

下面这些规则值得原样沿用到未来项目：

### General

- 仓库保持整洁，忽略缓存、日志、`.venv`、`.streamlit`
- 不提交 token、secret、MCP 凭证

### Auth & Data

- 密码必须 PBKDF2-SHA256
- 有当前用户时，任务查询必须按 `user_id` 隔离
- SQLite 只用参数化查询
- 常用筛选字段要建索引

### UI

- Streamlit 用 `st.rerun`
- 密码可见性用输入框内联 eye icon
- 保持统一 placeholder、全宽按钮、课程风格一致性

### Testing

- 优先 pytest
- 测试放在 `tests/unit/`
- 推送或打标签前运行 `python -m pytest -q`
- 单元测试尽量用内存 SQLite

### Release

- 每次作业提交都推 `main`
- 每次作业提交都打标签
- 标签描述必须总结实现功能

## Skills And When To Use Them

未来复用这个架构时，建议把 AI 技能也当成工程标准件：

### `code-reviewer`

使用时机：

- 发布前
- 合并前
- 用户明确说“review”

目的：

- 先找 bug、回归、测试缺口，再谈总结

### `mcp-quickcheck`

使用时机：

- 开始使用 MCP 前
- 用户问 MCP 状态时

目的：

- 先确认 Gitee / SQLite 等 MCP 可连接

### `gitee-branch-auditor`

使用时机：

- 打标签前
- 清理分支/标签前
- 检查远端状态时

目的：

- 审计分支、标签、默认分支和发布状态

## Development Workflow Template

以后让 AI 搭类似项目时，建议按这个顺序推进：

1. 初始化仓库
- 建目录
- 写 `.gitignore`
- 写 `requirements.txt`
- 写 `pytest.ini`

2. 先打底数据层
- `task_manager.py`
- 用户表/任务表/schema migration
- CRUD

3. 再建主 UI
- 登录/注册
- 基础任务页
- 四象限页

4. 再加增强功能
- 截止时间
- 重复任务
- 自然语言录入
- 导出

5. 再加专注系统
- `pomodoro_manager.py`
- UI 计时器
- 统计/历史

6. 再加周报系统
- `weekly_report_manager.py`
- 汇总逻辑
- 编辑/预览/导出

7. 再加 H5 / FastAPI
- API 接口
- Web 页面

8. 最后做视觉统一和发布整理
- 样式主题
- 启动器
- 标签说明
- 推送与验收

## AI Prompt Template

以后要让 AI 直接照着搭，可以用下面这个模板：

```text
请基于以下蓝图搭建一个类似 zgc_app 的个人效率应用：

目标：
- 支持用户注册/登录
- 支持任务 CRUD、四象限、分类、优先级、截止时间
- 支持番茄钟、统计、历史
- 支持周报生成、保存、导出
- 支持 Streamlit 主界面 + FastAPI/H5 轻前端

技术约束：
- Python
- Streamlit
- SQLite
- pytest
- 参数化 SQL
- PBKDF2-SHA256 密码

工程要求：
- 先实现 manager/service，再接 UI
- 测试放到 tests/unit
- 写 .trae/project.md 和项目规则
- 保持目录结构和模块职责清晰

交付顺序：
1. 目录结构
2. 核心数据层
3. Streamlit 登录与任务页
4. 四象限
5. 番茄钟
6. 周报
7. FastAPI + H5
8. 测试
9. 发布说明
```

## Release Checklist

发布类似项目前，至少确认：

- `main` 工作区干净
- `python -m pytest -q tests` 通过
- `HEAD` / `main` / release tag 对齐
- 远端分支不再 `behind`
- 运行产物已清理
- 标签说明已写好
- 如需 Gitee 注释标签，确认邮箱隐私策略允许推送

## Reuse Advice

如果以后你再做类似 app，最省时间的方式不是“复制整个仓库”，而是：

1. 复制这份蓝图
2. 复制目录骨架
3. 保留 manager/service 分层
4. 先实现 auth + task_manager + tests
5. 再让 AI 逐模块补番茄钟、周报、H5、样式

这样可以最大程度复用经验，同时避免把旧项目里的具体业务细节、演示数据和历史提交包袱直接带过去。
