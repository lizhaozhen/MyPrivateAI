# MyPrivateAI 架构

[English](ARCHITECTURE_FLOW.md)

前端使用 React、TypeScript 和 Next.js。Credit Cards 采用固定响应式布局，分类管理独立在 `/credit-cards/categories`。前端通过本地 `/api` 路由调用 FastAPI。Docker Compose 分别运行前后端，端口仅绑定本机回环地址。

下图展示默认的本地模式。Azure 模式使用 Blob Storage 存 PDF，使用带 pgvector 的 PostgreSQL 保存业务数据和向量索引。[后端配置](AZURE_BACKEND.zh-CN.md)

```mermaid
flowchart LR
    UI[文档和账单页面] --> API[FastAPI]
    API --> PDF[本地 PDF]
    API --> PARSE[PyMuPDF 提取文字]
    PARSE --> DB[(SQLite 文档记录和切片)]
    PARSE --> AI[配置的聊天模型]
    AI --> CHECK[结构校验和对账]
    CHECK --> STATEMENTS[(SQLite 账单和交易)]
    API --> RULES[(SQLite 分类和规则)]
    STATEMENTS --> BILLS[账单视图]
    RULES --> BILLS
    DB --> EMBED[配置的向量模型]
    EMBED --> CHROMA[(本地 Chroma)]
    CHROMA --> RAG[带引用的文档问答]
    RAG --> AI
```

## 主要流程

| 流程 | 接口 | 行为 |
| --- | --- | --- |
| PDF 分析 | `POST /api/documents/analyze`、`POST /api/documents/{id}/analyze` | 保存或复用 PDF，判断文件类型，从支持的文件提取交易草稿。识别为信用卡账单时自动保存草稿。 |
| 账单 | `GET /api/bills/statements` | 读取草稿，并应用当前的分类清单和描述规则。 |
| 月度花销 | `GET /api/finance/monthly-summary?start=YYYY-MM&end=YYYY-MM` | 把已分类的信用卡交易和手动支出按自然月和币种汇总。[Finance](FINANCE.zh-CN.md) |
| 手动支出 | `GET`、`POST /api/finance/expenses`，`PUT`、`DELETE /api/finance/expenses/{id}` | 把不在信用卡上的一次性或周期性支出存入配置的数据库。 |
| 资产和负债 | `GET`、`POST /api/finance/accounts`，`PUT`、`DELETE /api/finance/accounts/{id}`，`POST /api/finance/accounts/{id}/balances`，`DELETE /api/finance/accounts/{id}/balances/{date}`，`GET /api/finance/net-worth` | 保存账户和按日期记录的余额，并按月末汇总净资产。[资产和负债](ASSETS.zh-CN.md) |
| 分类编辑 | `GET /api/bills/categories`、`PUT /api/bills/categories`、`PATCH /api/bills/statements/{id}/transactions/{index}/category` | 分类定义和批量规则存入配置的数据库，单笔修改存入交易记录。原始金额和描述保留。 |
| Assistant | `POST /api/assistant/messages`、`POST /api/assistant/actions/{id}/confirm`、`POST /api/assistant/actions/{id}/cancel` | 对浏览器发来的对话运行工具调用循环。只读工具直接读取用户数据；写入工具先保存待确认操作，用户确认后才执行。[Assistant](ASSISTANT.zh-CN.md) |
| 文档检索与问答 | `POST /api/documents/{id}/index`、`POST /api/search`、`POST /api/rag/query` | 本地使用 Chroma，PostgreSQL 模式使用 pgvector 对文本切片建立向量索引。问答检索相关片段，并在响应中附上原文页码。 |

## 错误处理

service、provider 和存储代码抛出 [`app/core/errors.py`](../backend/app/core/errors.py) 中的领域异常，例如 `NotFoundError`、`InvalidInputError`、`ProviderResponseError` 和 `ServiceUnavailableError`，不引入 FastAPI 的 `HTTPException`。每个异常类自带 `status_code`。[`app/api/errors.py`](../backend/app/api/errors.py) 把所有 `AppError` 转成对应状态码的 `{"detail": "..."}` 响应，格式与前端现在读取的一致。只有路由和 FastAPI 依赖函数直接使用 `HTTPException`。需要捕获下层错误的代码捕获 `AppError` 或具体的子类。

## 存储与模型调用边界

- **SQLite** 保存文档记录、文本切片、文档类型、索引状态、信用卡账单、交易，以及用户的分类清单和规则。仓库里的 JSON 提供初始分类清单。
- **本地文件**中，原 PDF 放在 `documents/`，已有的旧账单 JSON 保留在 `finance/statements/`，Chroma 索引存于 `vectors/`。Docker 把这些路径挂载在 `/data` 下。
- **模型服务**可分别配置聊天和向量模型。默认 OpenAI，两者也支持 Ollama。配置云端 OpenAI 时，账单分析发送提取后的页面文本，建索引发送切片，问答发送问题和检索片段。
- **校验**包括结构化输出校验、原页摘录匹配和整数分对账。余额对上只代表合计吻合，Credit Cards 会将结果标作待核对草稿。

详见 [PDF 与 Credit Cards 实现](DOCUMENT_ANALYSIS.zh-CN.md)、[RAG 基础](RAG_BASICS.zh-CN.md)和[开发者指南](DEVELOPMENT.zh-CN.md)。

前端使用 Next.js App Router。首页路径为 `/`，其他工作区页面为 `/assistant`、`/documents`、`/credit-cards`、`/finance` 和 `/assets`。旧的 `/bills` 路径会跳转到 `/credit-cards`。前端将 `/api/*` 请求转发给 FastAPI。

Credit Cards 在服务端收到页面请求时读取 FastAPI 的账单和分类设置，设有超时，且关闭缓存。空列表显示「No saved statements」，读取失败则显示错误和重试入口。

Documents 也在服务端收到页面请求时读取 FastAPI 的文档元数据。要将本机目录挂载到 `/data`，参见[开发者指南](DEVELOPMENT.zh-CN.md#把-docker-数据迁到-mac-文件夹)。
