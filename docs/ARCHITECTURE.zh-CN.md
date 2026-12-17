# MyPrivateAI 架构

[English](ARCHITECTURE.md)

前端使用 React、TypeScript 和 Next.js。侧边栏按分组排列页面：Overview（`/`）；Spending（`/spending`），下面有 `/spending/…` 下的 Credit cards、Manual expenses 和 Categories；Home loan（`/home-loan`）；Net worth（`/net-worth`）；以及 Assistant 和 Documents。旧地址如 `/finance`、`/credit-cards` 和 `/assets` 在 `next.config.mjs` 里永久重定向。前端通过本地 `/api` 路由调用 FastAPI。Docker Compose 分别运行前后端，端口仅绑定本机回环地址。

本地模式下，PDF 是文件，记录存在 SQLite，向量存在 Chroma。Azure 模式使用 Blob Storage 存 PDF，使用带 pgvector 的 PostgreSQL 保存记录和向量索引。每处模型调用如何校验，见 [AI 设计](ai/AI_DESIGN.zh-CN.md)。[后端配置](deployment/AZURE_BACKEND.zh-CN.md)

```mermaid
flowchart LR
    UI[Next.js 页面] --> API[FastAPI]
    API --> FILES[PDF 存储：本地文件或 Azure Blob]
    API --> PARSE[PyMuPDF 提取文字]
    PARSE --> EXTRACT[聊天模型：账单提取]
    EXTRACT --> CHECK[结构、摘录和余额校验]
    CHECK --> DB[(SQLite 或 PostgreSQL)]
    PARSE --> EMBED[Embedding 模型]
    EMBED --> VEC[(Chroma 或 pgvector)]
    API --> AGENT[Assistant 工具循环]
    AGENT <--> CHAT[聊天模型：工具调用]
    AGENT --> TOOLS[带类型的工具]
    TOOLS --> DB
    TOOLS --> VEC
    API --> FIN[花销、资产和分类]
    FIN --> DB
```

## 主要流程

| 流程 | 接口 | 行为 |
| --- | --- | --- |
| PDF 分析 | `POST /api/documents/analyze`、`POST /api/documents/{id}/analyze` | 保存或复用 PDF，判断文件类型，从支持的文件提取交易草稿。识别为信用卡账单时自动保存草稿。 |
| 账单 | `GET /api/bills/statements` | 读取草稿，并应用当前的分类清单和描述规则。 |
| 月度花销 | `GET /api/finance/monthly-summary?start=YYYY-MM&end=YYYY-MM` | 把已分类的信用卡交易和手动支出按自然月和币种汇总。[Finance](features/FINANCE.zh-CN.md) |
| 手动支出 | `GET`、`POST /api/finance/expenses`，`PUT`、`DELETE /api/finance/expenses/{id}` | 把不在信用卡上的一次性或周期性支出存入配置的数据库。 |
| 资产和负债 | `GET`、`POST /api/finance/accounts`，`PUT`、`DELETE /api/finance/accounts/{id}`，`POST /api/finance/accounts/{id}/balances`，`DELETE /api/finance/accounts/{id}/balances/{date}`，`GET /api/finance/net-worth` | 保存账户和按日期记录的余额，并按月末汇总净资产。[资产和负债](features/ASSETS.zh-CN.md) |
| 分类编辑 | `GET /api/bills/categories`、`PUT /api/bills/categories`、`PATCH /api/bills/statements/{id}/transactions/{index}/category` | 分类定义和批量规则存入配置的数据库，单笔修改存入交易记录。原始金额和描述保留。 |
| Assistant | `POST /api/assistant/messages`、`POST /api/assistant/actions/{id}/confirm`、`POST /api/assistant/actions/{id}/cancel` | 对浏览器发来的对话运行工具调用循环。只读工具直接读取用户数据；写入工具先保存待确认操作，用户确认后才执行。[Assistant](features/ASSISTANT.zh-CN.md) |
| 文档检索与问答 | `POST /api/documents/{id}/index`、`POST /api/search`、`POST /api/rag/query` | 本地使用 Chroma，PostgreSQL 模式使用 pgvector 对文本切片建立向量索引。问答检索相关片段，并在响应中附上原文页码。 |

## 前端路由

前端使用 Next.js App Router。首页 Overview 路径为 `/`，Spending 页面为 `/spending`、`/spending/credit-cards`、`/spending/manual` 和 `/spending/categories`，其他页面为 `/home-loan`、`/net-worth`、`/assistant` 和 `/documents`。旧的 `/bills`、`/credit-cards`、`/finance` 和 `/assets` 地址会跳转到对应的新页面。前端将 `/api/*` 请求转发给 FastAPI。

Credit cards 页面在服务端收到页面请求时读取 FastAPI 的账单和分类设置，设有超时，且关闭缓存。空列表显示「No saved statements」，读取失败则显示错误和重试入口。

Documents 也在服务端收到页面请求时读取 FastAPI 的文档元数据。要将本机目录挂载到 `/data`，参见[开发者指南](DEVELOPMENT.zh-CN.md#把-docker-数据迁到-mac-文件夹)。

## 错误处理

service、provider 和存储代码抛出 [`app/core/errors.py`](../backend/app/core/errors.py) 中的领域异常，例如 `NotFoundError`、`InvalidInputError`、`ProviderResponseError` 和 `ServiceUnavailableError`，不引入 FastAPI 的 `HTTPException`。每个异常类自带 `status_code`。[`app/api/errors.py`](../backend/app/api/errors.py) 把所有 `AppError` 转成对应状态码的 `{"detail": "..."}` 响应，格式与前端现在读取的一致。只有路由和 FastAPI 依赖函数直接使用 `HTTPException`。需要捕获下层错误的代码捕获 `AppError` 或具体的子类。

## 存储与模型调用边界

- **SQLite** 保存文档记录、文本切片、文档类型、索引状态、信用卡账单、交易，以及用户的分类清单和规则。仓库里的 JSON 提供初始分类清单。
- **本地文件**中，原 PDF 放在 `documents/`，已有的旧账单 JSON 保留在 `finance/statements/`，Chroma 索引存于 `vectors/`。Docker 把这些路径挂载在 `/data` 下。
- **模型服务**可分别配置聊天和向量模型。默认 OpenAI，两者也支持 Ollama。配置云端 OpenAI 时，账单分析发送提取后的页面文本，建索引发送切片，问答发送问题和检索片段。
- **校验**包括结构化输出校验、原页摘录匹配和整数分对账。余额对上只代表合计吻合，Credit Cards 会将结果标作待核对草稿。

详见 [PDF 与 Credit Cards 实现](features/CREDIT_CARDS.zh-CN.md)、[AI 设计](ai/AI_DESIGN.zh-CN.md)、[RAG 流程](ai/RAG.zh-CN.md)和[开发者指南](DEVELOPMENT.zh-CN.md)。
