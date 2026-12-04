# 开发者指南

[English](DEVELOPMENT.md)

## 本地开发

从仓库根目录运行 `docker compose up --build --watch`。前端源码同步到 Vite，后端改动触发重建。开发期间保持终端运行。前端位于 [5173 端口](http://127.0.0.1:5173/)，后端 API 调试页面位于 [8000 端口](http://127.0.0.1:8000/docs)。首次配置见[首页说明](../README.zh-CN.md)。

直接在本机开发时使用 Python 3.12 和 Node.js 22。后端依赖装在虚拟环境里，前端使用已有锁文件。在两个终端分别启动前后端。

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

```bash
cd frontend
npm ci
npm run dev
```

## 检查与交付

在后端目录运行 `python -m pytest -q`，在前端目录运行 `npm run build`。界面改动要从应用正常入口走一遍对应流程。对应的中英文文档在同一次改动里同步更新。

[GitHub Actions](../.github/workflows/ci.yml) 在推送或提交拉取请求时运行检查并构建 Docker 镜像。自动部署和镜像发布待实现。测试使用虚构 PDF 和模拟模型响应。真实模型的准确率需要单独评估。

## 故障排查

- **浏览器还是旧版。** 构建镜像后，需要让 Compose 应用新镜像才会替换运行容器。运行 `docker compose up -d --build`，或使用 Watch 模式。两个服务启动后再刷新。
- **上传后分析失败。** PDF 仍在 Documents。先看界面提示，修复模型或提取问题后点 **Analyse**。已保存的文件无需重传。
- **后端日志。** 用 `docker compose logs -f backend`。应用 JSON 日志使用霍巴特当地时间，并带 UTC 偏移。日志省略请求正文、文件名和文档内容。向量索引无法打开时，Documents 仍可列出已保存文件及上次的索引状态。
- **数据存储。** Docker 使用 `myprivateai_data` 数据卷。停止或重建容器会保留数据卷。具体路径见[架构](ARCHITECTURE_FLOW.zh-CN.md)。
