# 使用 Ollama 运行本地模型

[English](LOCAL_MODELS.md) | [简体中文](LOCAL_MODELS.zh-CN.md)

这套配置通过 Ollama 在 Mac 本机运行聊天模型和文档 Embedding，不需要 OpenAI API Key。你的设备是 8 GB 内存的 Apple M1 MacBook Air，建议先用小模型。

## 1. 安装 Ollama 并下载模型

从 [Ollama 官方下载页](https://ollama.com/download/mac)安装 Apple Silicon 版 macOS 应用并打开。然后在终端运行：

```bash
ollama pull qwen3.5:2b
ollama pull embeddinggemma
ollama list
```

`qwen3.5:2b` 负责聊天，`embeddinggemma` 把文档片段转换成可搜索的向量。Ollama 标出的模型文件大小约为 2.7–3.1 GB 和 622 MB，还需要额外的运行内存和磁盘空间。首次下载需要联网；之后的推理在本机完成。

8 GB 内存运行时，建议先关闭占内存较多的应用。Ollama 默认会在模型闲置一段时间后才卸载，所以连续请求会更快；聊天和 Embedding 模型在这段时间内可能同时占用内存。观察“活动监视器”的内存压力；若持续显示红色或 Mac 无响应，可停止 Ollama 或缩短模型保留时间。模型下载大小不等于运行时需要的总内存。

## 2. 用本地模型启动后端

确保 Ollama 正在运行，然后从项目根目录执行：

```bash
cd backend
MYPRIVATEAI_LLM_PROVIDER=ollama \
MYPRIVATEAI_LLM_MODEL=qwen3.5:2b \
MYPRIVATEAI_LLM_BASE_URL=http://127.0.0.1:11434 \
MYPRIVATEAI_EMBEDDING_PROVIDER=ollama \
MYPRIVATEAI_EMBEDDING_MODEL=embeddinggemma \
MYPRIVATEAI_EMBEDDING_BASE_URL=http://127.0.0.1:11434 \
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

不需要设置 API Key。再开一个终端启动前端：

```bash
cd frontend
npm run dev
```

浏览 `http://localhost:5173`。可以通过 `http://127.0.0.1:11434/api/tags` 检查 Ollama；应用健康检查应显示 provider 为 `ollama`、scope 为 `local`。

## Docker 里已有的数据

在 macOS 上，为使用 Apple GPU 加速，建议 Ollama 和后端都在 Mac 本机运行。Docker Desktop 不会把 Mac GPU 直接交给 Linux 容器。本机后端的数据目录可能与 Compose 的 `myprivateai_data` 命名卷不同，所以 Docker 中已上传的文件不会自动出现在本机运行的应用里；需要在本机版本重新上传。`docker compose down` 会保留命名卷。

Ollama 默认只监听本机回环地址。请保持地址为 `127.0.0.1`，不要把没有认证的 API 暴露到 `0.0.0.0`。Ollama 的[隐私 FAQ](https://docs.ollama.com/faq)介绍了用 `OLLAMA_NO_CLOUD=1` 关闭 Ollama 云功能的方法。

## 更换 Embedding 模型

向量与 Embedding 模型绑定。应用会按 Embedding 提供方和模型使用不同的 Chroma collection。更换任一配置后，需要在 Library 中重新索引每个文件。旧向量仍保留在旧 collection 中；当前 collection 中没有向量的文档会显示为已解析，可以重新索引。
