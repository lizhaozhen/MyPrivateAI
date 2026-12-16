# 技术栈

[English](TECH_STACK.md)

**一览：** Python 3.12 · FastAPI · Pydantic · OpenAI Responses API · Ollama · 工具调用 · RAG · Chroma · pgvector · PostgreSQL · SQLite · PyMuPDF · TypeScript · React 19 · Next.js 16 · Tailwind CSS 4 · shadcn/ui · Recharts · pytest · Vitest · Playwright · Docker Compose · GitHub Actions · Terraform · Azure Container Apps · Azure Blob Storage · OIDC

每一项都说明它在本项目里做什么。AI 部分为什么这样设计，见 [AI 设计](ai/AI_DESIGN.zh-CN.md)。

## AI 与大模型

| 技术 | 用途 | 位置 |
| --- | --- | --- |
| OpenAI Responses API | 账单提取、问答回答和 Assistant 的工具调用 | [`providers/openai_api.py`](../backend/app/providers/openai_api.py) |
| OpenAI Embeddings（`text-embedding-3-small`） | 为文档切片和问题生成向量 | [`providers/openai_api.py`](../backend/app/providers/openai_api.py) |
| Ollama | 本地运行聊天和 Embedding 模型，数据不出本机 | [`providers/ollama_api.py`](../backend/app/providers/ollama_api.py) · [本地模型](ai/LOCAL_MODELS.zh-CN.md) |
| 函数 / 工具调用 | 不依赖 Agent 框架、与服务商无关的 Agent 循环，工具带类型，写入前需确认 | [`assistant/`](../backend/app/assistant) · [`providers/tool_chat.py`](../backend/app/providers/tool_chat.py) |
| Pydantic 结构化输出 | 按 Schema 校验提取结果，JSON 无效时重试，生成工具参数 Schema | [`billing/extraction.py`](../backend/app/billing/extraction.py) |
| RAG | 按页切片、按归属过滤的向量检索、带引用的回答 | [`ingestion/chunking.py`](../backend/app/ingestion/chunking.py) · [`rag/service.py`](../backend/app/rag/service.py) · [RAG 流程](ai/RAG.zh-CN.md) |
| Chroma | 本地持久化向量索引 | [`retrieval/chroma_vectors.py`](../backend/app/retrieval/chroma_vectors.py) |
| pgvector | 云端部署时在 PostgreSQL 上做向量检索 | [`retrieval/postgres_vectors.py`](../backend/app/retrieval/postgres_vectors.py) |
| PyMuPDF | 逐页提取 PDF 文字，并为账单生成保留列位置的行 | [`ingestion/parser.py`](../backend/app/ingestion/parser.py) |

## 后端

| 技术 | 用途 |
| --- | --- |
| Python 3.12、FastAPI、Uvicorn | REST API，用依赖注入提供存储和会话，`/docs` 提供 OpenAPI 文档 |
| Pydantic | 请求、响应、提取结果和工具参数模型 |
| SQLite 与 PostgreSQL（psycopg 3） | 同一套存储层，两种数据库都用原生 SQL，不用 ORM |
| 编号的数据库迁移 | 两种数据库共用的版本化迁移，在一个事务里执行，PostgreSQL 用 advisory lock 防止并发执行 |
| Authlib | OIDC 登录（授权码 + PKCE），例如 Google |
| SlowAPI 与 limits | 按进程和按用户的限流，以及并发限制 |
| httpx2 | 调用模型服务的 HTTP 客户端 |
| 结构化 JSON 日志 | 事件日志，不记录请求体、文件名或文档内容 |

## 前端

| 技术 | 用途 |
| --- | --- |
| TypeScript、React 19、Next.js 16（App Router） | 工作区页面、服务端数据加载，以及到 FastAPI 的 `/api` 代理 |
| Tailwind CSS 4、shadcn/ui、Radix UI、lucide-react | 设计系统和无障碍组件 |
| Recharts | 月度花销和净资产图表 |
| Chrome 插件（Manifest V3） | 侧边栏，根据已索引的文档给求职申请表建议填写内容 |

## 测试与质量

| 技术 | 用途 |
| --- | --- |
| pytest | 147 个后端测试，使用虚构 PDF 和预设模型响应，CI 中分别在 SQLite 和真实 pgvector 数据库上运行 |
| Vitest 与 Testing Library | 前端组件和工具函数测试 |
| 提取评估 | 带精确答案的合成账单，统计召回率、金额正确率和对账，并记录每个模型的 token 和延迟 |
| Assistant 评估 | 用虚构数据把固定问题交给真实的工具调用循环，检查工具选择、参数、数字和拒绝编造 |
| Playwright | 通过真实前后端、对接假模型服务的端到端测试 |
| Ruff、ESLint、TypeScript | 代码检查和类型检查 |
| 代码规模限制 | 每个文件不超过 200 行、每个函数不超过 50 行，CI 检查 |

## DevOps 与云

| 技术 | 用途 |
| --- | --- |
| Docker 与 Docker Compose | 本地环境、Compose Watch 热更新、隔离的端到端测试环境 |
| GitHub Actions | CI、镜像构建和冒烟测试、依赖审计，前端、后端和基础设施分别 CD |
| Dependabot | 每周更新 pip、npm、Actions 和 Docker 镜像 |
| Terraform（azurerm、AzAPI） | 用代码管理远程状态、身份、Key Vault、Container Apps 和存储 |
| Azure Container Apps | 托管前端和仅内网可访问的后端 |
| Azure Blob Storage、Azure Database for PostgreSQL | 云端的 PDF 存储、业务数据和向量 |
| GitHub OIDC 登录 Azure、托管身份、Key Vault | 部署和运行时访问都不保存云端凭据 |
| GitHub Container Registry | 私有镜像，按 digest 部署 |

## 安全与隐私

- 访客与 OIDC 账号，HTTP-only 会话 Cookie，每次查询都限定在当前用户。
- 修改状态的请求检查来源，模型和上传接口有限流。
- 提示词把文档当作不可信输入。Assistant 提议的写入需要用户确认。
- 默认本地优先：使用 Ollama 时，文档和问题都留在本机。
