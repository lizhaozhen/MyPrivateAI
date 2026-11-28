# MyPrivateAI 端到端流程

[English](ARCHITECTURE_FLOW.en.md) | [简体中文](ARCHITECTURE_FLOW.zh-CN.md)

本图描述当前 PDF RAG 实现。标记 **可配置** 的参数由环境变量或请求提供；标记 **可选/规划** 的能力不是当前已实现的组件。

```mermaid
flowchart TD
    USER[用户] --> UI[React 前端]
    UI -->|上传 PDF| API[FastAPI 后端]
    API --> PARSE[本地提取 PDF 文本<br/>逐页保留页码]
    PARSE --> CHUNK[文本切片<br/>当前：900 字符，重叠 120 字符]
    CHUNK --> SQL[(SQLite<br/>文档目录和文本块)]
    API --> PDF[(本地 PDF 文件)]

    UI -->|建立索引| API
    SQL -->|读取文本块| API
    API -->|文本块| EMBED[Embedding API<br/>当前：OpenAI]
    EMBED -->|向量| API
    API --> VDB[(本地 Chroma<br/>向量、文本副本和元数据)]

    UI -->|问题| API
    API -->|问题| EMBED
    EMBED -->|问题向量| API
    API -->|相似度检索 top-k<br/>当前默认 5，可由请求调整| VDB
    VDB -->|匹配文本块、页码、距离| API
    API -->|问题和匹配片段| LLM[回答模型 API<br/>当前：OpenAI Responses]
    LLM -->|回答| API
    API -->|回答和引用| UI

    CFG[可配置：模型名称、API 地址、API Key、数据目录、上传大小] -.-> EMBED
    CFG -.-> LLM
    CFG -.-> SQL
    OPT[可选/规划：本地模型或其他兼容 Provider、OCR、独立 Chroma 服务] -.-> API
```

## 当前实现与可配置项

- **模型提供方：** 配置项允许设置 Provider 名称，但当前代码只支持 `openai`。本地模型或其他兼容 API 尚未实现。
- **回答模型：** `MYPRIVATEAI_LLM_MODEL` 和 `MYPRIVATEAI_LLM_BASE_URL`；默认使用 OpenAI Responses API。
- **Embedding 模型：** `MYPRIVATEAI_EMBEDDING_MODEL` 和 `MYPRIVATEAI_EMBEDDING_BASE_URL`；默认使用 `text-embedding-3-small`。回答和 Embedding 可分别配置。
- **API Key：** 通过 `MYPRIVATEAI_LLM_API_KEY` 提供给后端。Embedding 当前也使用这个配置的 Key。
- **本地数据：** `MYPRIVATEAI_DATA_DIR` 控制 PDF、SQLite 和 Chroma 数据目录；Docker Compose 默认挂载到 `/data`。
- **上传上限：** `MYPRIVATEAI_MAX_UPLOAD_MB`，默认 50 MB。
- **文本切片：** 当前实现固定为每块目标 900 字符、重叠 120 字符，不是环境变量配置项。
- **检索数量：** 检索接口默认返回 5 个结果；请求可以提供 `limit` 调整。
- **OCR：** 当前不支持扫描版 PDF 的 OCR。
- **部署形态：** 当前 Chroma 是后端内嵌的持久化客户端，SQLite 是本地数据库文件；两者都不需要独立容器。独立 Chroma 服务属于可选部署方向。
