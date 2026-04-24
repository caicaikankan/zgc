# Generic App Template For AI Kickoff

## How To Use

这是一份“可直接复制给 AI”的通用模板。

使用方式：

1. 复制这份文档到新项目
2. 把方括号里的占位内容替换成你的真实需求
3. 再把整份文档发给 AI
4. 让 AI 按模板逐步搭建项目

适合：

- 个人工具类 app
- 管理后台类 app
- 轻量 SaaS 原型
- 课程作业项目

## Project Overview

- 项目名称：[项目名]
- 产品类型：[个人效率 / 习惯打卡 / 记账 / 学习管理 / 任务协作 / 其他]
- 核心用户：[单用户 / 多用户 / 管理员 + 普通用户]
- 主要目标：[一句话说明要解决的问题]
- 主要平台：[Streamlit / Web / H5 / FastAPI / 桌面 / 混合]

## Core Features

请按“必须有 / 应该有 / 可选”三层写清楚。

### Must Have

- [功能 1]
- [功能 2]
- [功能 3]

### Should Have

- [功能 4]
- [功能 5]

### Optional

- [功能 6]
- [功能 7]

## Recommended Architecture

建议沿用这 4 层结构：

### 1. UI Layer

负责：

- 页面展示
- 表单输入
- 交互反馈
- 视图切换

推荐文件：

- `app.py`
- `web/index.html`
- `web/style.css`

### 2. Domain / Service Layer

负责：

- 业务规则
- 数据访问
- 核心计算
- 跨页面复用逻辑

推荐文件：

- `[feature]_manager.py`
- `service.py`

### 3. API Layer

负责：

- 对前端暴露接口
- 为 H5/前后端分离页面服务

推荐文件：

- `fastapi_server.py`

### 4. Infra Layer

负责：

- 启动
- 日志
- 配置
- AI 规则
- 项目说明

推荐文件：

- `run_app.py`
- `launch_app.bat`
- `logging_config.py`
- `.trae/project.md`
- `.trae/rules/project_rules.md`

## Suggested Directory Structure

```text
your-app/
├─ app.py
├─ run_app.py
├─ launch_app.bat
├─ fastapi_server.py
├─ service.py
├─ managers/
│  ├─ auth_manager.py
│  ├─ [feature_a]_manager.py
│  └─ [feature_b]_manager.py
├─ web/
│  ├─ index.html
│  ├─ page_a.html
│  ├─ page_b.html
│  └─ style.css
├─ tests/
│  ├─ conftest.py
│  ├─ integration/
│  └─ unit/
├─ .trae/
│  ├─ project.md
│  ├─ rules/
│  └─ skills/
├─ requirements.txt
├─ pytest.ini
└─ .gitignore
```

## Data Model Template

按你的项目替换，不需要的删掉。

### Users

- `id`
- `username`
- `password_hash`
- `role`
- `created_at`

### Main Entity

主业务实体名：[例如 tasks / habits / bills / notes]

建议字段：

- `id`
- `user_id`
- `title`
- `description`
- `status`
- `category`
- `priority`
- `due_at`
- `created_at`
- `updated_at`

### Optional Secondary Entities

- `[history_table]`
- `[stats_table]`
- `[report_table]`
- `[session_table]`

## Engineering Rules Template

下面这些规则建议保留：

### Repository

- 忽略缓存、日志、`.venv`、`.streamlit`
- 不提交 secrets、tokens、个人配置

### Auth

- 密码必须安全哈希
- 所有用户数据查询必须按 `user_id` 隔离

### Database

- 参数化 SQL
- 常用查询字段建索引
- 迁移尽量向前兼容

### UI

- UI 层只做展示和交互
- 复杂业务逻辑不要直接塞进主页面文件

### Testing

- 优先 pytest
- 新功能要补对应单元测试
- 发布前跑全量测试

### Release

- 主干保持干净
- 每次正式提交打标签
- 标签说明写清核心功能

## AI Skills Template

如果你的 AI 环境支持 skills，可以保留这几类：

### `code-reviewer`

用途：

- 发布前检查 bug、回归、缺测

### `mcp-quickcheck`

用途：

- 使用 MCP 前检查连接状态

### `gitee-branch-auditor`

用途：

- 发布前检查分支、标签、远端状态

## Development Sequence

建议让 AI 按这个顺序做：

1. 初始化目录和依赖
2. 建数据模型和 manager/service
3. 实现登录和核心实体 CRUD
4. 做主页面与基础交互
5. 补搜索、筛选、导出、统计
6. 做 API 和 H5 页面
7. 做视觉统一
8. 补测试
9. 整理发布说明和标签

## AI Prompt Template

下面这段可以直接改一改发给 AI：

```text
请基于以下模板搭建一个新的应用：

项目名称：[项目名]
项目目标：[一句话说明]
产品类型：[例如个人效率工具]
目标用户：[例如学生/个人用户/小团队]

必须功能：
- [功能 1]
- [功能 2]
- [功能 3]

建议功能：
- [功能 4]
- [功能 5]

技术栈：
- Python
- [Streamlit / FastAPI / SQLite / pytest / 其他]

工程要求：
- 采用 UI / Service / API / Infra 分层
- 数据访问走 manager/service
- 参数化 SQL
- 用户数据按 user_id 隔离
- 测试使用 pytest
- 推送前跑全量测试

输出要求：
1. 先创建目录结构
2. 再实现核心数据层
3. 再实现主页面
4. 再实现增强功能
5. 最后补测试、文档和发布说明
```

## Feature Planning Template

以后你定义新项目时，可以先把下面这张表填一下：

| 项目项 | 内容 |
| --- | --- |
| 项目名 | [填写] |
| 核心场景 | [填写] |
| 必须功能 | [填写] |
| 数据实体 | [填写] |
| 用户体系 | [填写] |
| 页面列表 | [填写] |
| API 列表 | [填写] |
| 是否需要导出 | [是/否] |
| 是否需要统计 | [是/否] |
| 是否需要 AI 辅助 | [是/否] |
| 是否需要多端 | [是/否] |

## Release Checklist

- `main` 工作区干净
- 测试通过
- 启动入口可用
- 发布标签已准备
- 标签描述已写
- 远端分支状态正常

## Notes

如果以后你只想“快速让 AI 开项目”，最实用的组合是：

1. `APP_BLUEPRINT.md`
2. 这份 `APP_GENERIC_TEMPLATE.md`
3. 你自己的新需求描述

其中：

- `APP_BLUEPRINT.md` 负责讲清“成熟架构长什么样”
- `APP_GENERIC_TEMPLATE.md` 负责讲清“新项目该怎么填空”
