# MyPrivateAI

[English](README.md) | [简体中文](README.zh-CN.md)

MyPrivateAI 是一个本地优先的个人 AI 助手，用于搜索个人文档、理解财务记录和复用个人信息。聊天模型可以配置为本地模型或云端模型。

这也是一个循序渐进的学习项目，涉及本地大模型、RAG、LangChain、LangGraph、向量/SQL 混合检索和 Chrome 扩展。当前优先完成可用的本地 PDF 问答。

## 隐私原则

- 原始文档、索引、交易记录和个人资料默认保存在本地。
- 聊天和 Embedding 可以分别配置提供方。Ollama 可在本机运行这两类模型，OpenAI 仍可作为云端选项。
- PDF、索引和 SQLite 数据保存在本地。使用 OpenAI 时，提取的切片以及 RAG 问题和片段会发送给 OpenAI；聊天和 Embedding 都配置为 Ollama 时，则在这台 Mac 本机运行。
- UI 会说明使用托管模型以及哪些文档片段会离开本机；不会静默回退到其他提供方。
- 自动填写个人信息等敏感操作必须由用户确认；扩展永远不会提交网页表单。
- 日志和错误信息不得泄露私有内容；本地 API 必须限制和验证访问。

## 规划能力

1. **文档问答：** 导入本地文档，搜索并回答问题，提供来源和页码。
2. **个人财务：** 导入交易记录，使用 SQL 精确计算消费问题。
3. **任务代理：** 通过多步骤流程组合文档和财务工具，并设置审批点。
4. **浏览器辅助：** 根据本地资料建议并填写网页表单，填写前由用户审核。

产品范围和技术方案见 [SPEC](docs/SPEC.zh-CN.md)；开发顺序见[开发计划](docs/DEVELOPMENT_PLAN.zh-CN.md)。

浏览器辅助的第一个小功能是本地 Chrome 侧边栏，用于查看并填写求职申请字段。安装方法见[中文版说明](docs/CHROME_EXTENSION.zh-CN.md)或 [English guide](docs/CHROME_EXTENSION.md)。

## 计划架构

```text
React + TypeScript UI ─── FastAPI 本地 REST API
Chrome 扩展 ───────────────┤
                            ├── 文档 / RAG
                            ├── 财务 / SQL
                            ├── Agent 工作流
                            └── 个人资料
                                 │
       可配置聊天模型 + 本地 Embedding + 本地文件
       OpenAI API              ChromaDB + SQLite
```

后端把文档处理、检索、模型编排、财务、个人资料和 Agent 逻辑拆成小模块。先手动实现易理解的 RAG 流程，再在确有价值时使用 LangChain；多步骤工作流阶段再引入 LangGraph。

## 第一阶段目标

本地运行应用、上传 PDF、询问文档并获得有引用依据的回答。当前使用 OpenAI 生成向量和回答，UI 会说明哪些内容将发送给 OpenAI。

## 模型配置

默认仍是 OpenAI。要用 Ollama 在本机运行聊天和 Embedding，请按[本地模型设置说明](docs/LOCAL_MODELS.zh-CN.md)操作，其中包括适合这台 8 GB Apple Silicon Mac 的模型和后端启动命令。`.env` 包含私密配置，不要提交到 Git。

## 本地开发

需要 Python 3.11+（当前环境使用 Python 3.12）、Node.js 20+、npm，以及已启用 API 访问权限的 OpenAI API Key。

```bash
# 终端 1：API
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# 终端 2：Web UI
cd frontend
npm install
npm run dev
```

API 默认绑定本机回环地址。前端使用系统字体，并只访问本地 `/api` 路由。

PDF 在本地逐页解析，文本切片保存在 SQLite。索引时将切片发送给 OpenAI Embeddings，向量保存在本地 Chroma。`POST /api/documents/{document_id}/index` 建索引，`POST /api/search` 检索，`POST /api/rag/query` 会检索片段并发送问题和片段给 OpenAI，返回回答和引用。详见 [RAG 基础](docs/RAG_BASICS.md)。

后端以 JSON 行格式将日志写到标准输出。请求日志记录路由模板、方法、状态码和耗时；文档事件只记录字节数、页数和切片数。日志不记录请求正文、文件名或文档内容。Docker 中可用 `docker compose logs -f backend` 查看。

## Docker Compose

Compose 当前运行 FastAPI 后端和 React/Vite 前端，端口只绑定本机 `127.0.0.1`。SQLite 文件、PDF 和 Chroma 索引都写入命名卷 `myprivateai_data`。SQLite 是嵌入式数据库，不需要独立容器；Chroma 当前以 Python 持久化客户端嵌入后端容器，也没有独立服务。

```bash
cp .env.example .env
docker compose up --build
```

浏览 `http://localhost:5173`。停止服务运行 `docker compose down`；只删除数据卷时运行 `docker compose down -v`。Compose 会将 `.env` 中的 OpenAI API Key 传给后端，不需要下载模型。

## CI/CD

GitHub Actions 会在每次 push 和 pull request 时运行后端测试、前端生产构建和 Docker 镜像构建。目前不会发布镜像或部署到服务器；这些步骤要等部署目标确定后再配置。

开发时如需自动更新，先运行 `docker compose up --build -d`，再在终端运行 `docker compose watch` 并保持它运行。后端 Python 代码变更会重建后端镜像；前端源文件变更会由 Vite 热更新；依赖或 Dockerfile 变更会重建对应镜像。Docker Compose Watch 要求 Compose 2.22.0 或更高版本。

当前 Compose 包含 `backend` 和 `frontend` 两个服务。Chroma 作为持久化 Python 客户端运行在后端容器中，SQLite 是后端直接读取的数据库文件；二者都保存在 `/data` 命名卷，不需要独立服务。后端通过 HTTPS 调用 OpenAI 生成 Embedding 和回答。

## 状态

已完成 PDF 上传、本地逐页解析、SQLite 切片、OpenAI Embedding、持久化 Chroma 搜索，以及带引用的问答 API。UI 已支持上传、索引和文档问答。
