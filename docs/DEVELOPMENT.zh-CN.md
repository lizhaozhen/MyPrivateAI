# 开发者指南

[English](DEVELOPMENT.md)

## 本地开发

从仓库根目录运行 `docker compose up --build --watch`。前端源码同步到 Next.js，后端改动触发重建。开发期间保持终端运行。前端位于 [5173 端口](http://127.0.0.1:5173/)，后端 API 调试页面位于 [8000 端口](http://127.0.0.1:8000/docs)。首次配置见[首页说明](../README.zh-CN.md)。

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

## 代码目录

前端的 Next.js 路由放在 `frontend/src/app`，通用工具放在 `frontend/src/lib`，各板块的界面和数据处理放在 `frontend/src/features/<板块>`（`workspace`、`documents`、`billing`、`finance`、`assets`、`assistant`）。来自 [shadcn/ui](https://ui.shadcn.com/) 的通用界面组件放在 `frontend/src/components/ui`，需要更多组件时运行 `npx shadcn@latest add <名称>`，并保证每个文件不超过行数限制。`native-select.tsx` 是项目自己写的小组件，把普通 `<select>` 做成和其他输入框一致的样式；表单需要原生下拉框时使用它。颜色是 `frontend/src/style.css` 里的 CSS 变量（`primary`、`muted-foreground`、`border`、`chart-1` 到 `chart-5` 等），请使用 `text-muted-foreground`、`bg-primary` 这类类名，不要写固定的十六进制颜色。图标使用 `lucide-react`。跨目录引用使用 `@/` 别名，例如 `@/lib/routes`；同一目录内使用 `./`。后端在 `backend/app` 下按板块分包：`assistant`（调用工具的聊天）、`billing`、`customers`、`documents`、`finance`（支出、汇总、账户和净资产）、`ingestion`、`jobs`（表单自动填写）、`rag`、`retrieval` 和 `providers`；HTTP 路由在 `api`，共用的基础设施在 `core`。`backend/evals` 存放离线模型评估，不会复制进 Docker 镜像。见[提取评估](ai/EXTRACTION_EVALUATION.zh-CN.md)和 [Assistant 评估](ai/ASSISTANT_EVALUATION.zh-CN.md)。

## 检查与交付

在后端目录运行 `python -m ruff check .` 和 `python -m pytest -q`。在前端目录运行 `npm run lint`、`npm run typecheck`、`npm test`，以及生产构建 `npm run build`。前端测试放在被测代码旁边，命名为 `*.test.ts`，React 组件的测试命名为 `*.test.tsx`。测试用 [Vitest](https://vitest.dev/) 在 jsdom 环境中运行；组件测试用 [Testing Library](https://testing-library.com/docs/react-testing-library/intro/) 渲染，并像用户那样按角色和可见文字查找元素。安装新的前端依赖请用 npm 11（`npx npm@11 install ...`）：npm 10.9 安装这套依赖时会报 `Cannot read properties of null (reading 'edgesOut')`，但它的 `npm ci` 可以正常安装生成的 lockfile。依赖版本都有范围限制：后端 requirements 允许在下一个大版本之前做小版本和补丁更新；前端使用 `^` 范围，`package-lock.json` 记录精确版本。后端使用 `httpx2`（Authlib 和 Starlette 也用它），不要再加回 `httpx`。界面改动要从应用正常入口走一遍对应流程。对应的中英文文档在同一次改动里同步更新。

在仓库根目录运行 `python3 scripts/check_code_size.py`，检查 AGENTS.md 的行数限制：每个源码文件不超过 200 行，每个 Python 函数不超过 50 行；前端文件和函数的同样限制由 ESLint 检查。

[GitHub Actions](../.github/workflows/ci.yml) 在推送或提交拉取请求时运行这些检查，构建 Docker 镜像，构建前端生产镜像并做冒烟测试，并用 `npm audit --omit=dev` 审计前端运行时依赖。后端依赖审计暂未加入 CI，因为 chromadb 还有尚无修复版本的安全公告。[Dependabot](../.github/dependabot.yml) 每周为 pip、npm、GitHub Actions 和 Docker 基础镜像提交更新拉取请求。[前端](deployment/AZURE_FRONTEND.zh-CN.md)和[后端](deployment/AZURE_BACKEND.zh-CN.md)分别通过各自的工作流发布镜像和部署到 Azure；两者在构建发布镜像前都会先跑与 CI 相同的验证。测试使用虚构 PDF 和模拟模型响应。真实模型的准确率需要单独评估。

## 端到端测试

[`e2e/`](../e2e/tests) 里的 [Playwright](https://playwright.dev/) 测试会驱动 Chromium，经由真实的前端和后端走完整流程。它们只在本地运行，不在 CI 里运行，需要 Docker 正在运行。第一次使用时安装依赖和浏览器：

```bash
cd e2e && npm install && npx playwright install chromium
```

之后在 `e2e/` 目录运行 `npm test`。每次运行都会重新构建并创建一个独立的 Docker 栈（`myprivateai-e2e`，端口 5174 和 8001），数据放在 tmpfs 里、每次都是空的，跑完自动删除，所以不会碰到 5173 上的应用和它的数据卷。这个栈里的后端连接的是[假模型服务](../e2e/fake_model/server.py)而不是 OpenAI：它识别文档分析的提示词，返回 [`statement_data.py`](../e2e/fixtures/statement_data.py) 里的虚构账单，所以测试不会产生付费请求，结果也始终一致。修改这些数据后，用 `backend/.venv/bin/python e2e/fixtures/generate_statement.py` 重新生成 `statement.pdf`。开始测试前，它会先请求一次测试会用到的每个页面，因为 Next 开发服务器会在页面第一次被请求时才编译。运行失败时，截图和 trace 保存在 `e2e/test-results`，可用 `npx playwright show-report` 打开报告。设置 `E2E_KEEP_STACK=1` 可在测试后保留 http://127.0.0.1:5174 上的栈用于调试，之后用 `npm run stack:down` 删除。

目前的测试在 Documents 上传虚构账单并检查分析预览，再打开 Spending → Credit cards 检查账单摘要、分类汇总和交易明细。

在 Claude Code 中，[`.claude/settings.json`](../.claude/settings.json) 里的项目级 Stop hook 会在 Claude 每轮结束时运行 [`scripts/e2e_stop_hook.py`](../scripts/e2e_stop_hook.py)。它对 `frontend/`、`backend/` 和 `e2e/` 下的文件计算指纹（忽略 `.gitignore` 忽略的文件），只有和上一次通过时不同才运行 `npm test`，通过记录保存在 `.git/e2e-stop-hook.json`。测试失败会阻止 Claude 结束，并把测试输出交给 Claude 去修；如果 Claude 没改代码又一次结束，hook 不会重复运行。Docker 没有运行或缺少 `e2e/node_modules` 时，它会跳过并给出提示。删除这个状态文件可以强制重新运行。

## 数据库结构迁移

[`backend/app/core/migrations`](../backend/app/core/migrations/__init__.py) 里按编号排列的迁移负责在 SQLite 和 PostgreSQL 中建表和修改表结构。每个进程第一次访问数据库时，会在同一个事务里执行尚未执行的迁移，并把每一个记录到 `schema_migrations` 表。PostgreSQL 还会加 advisory lock，避免 Azure 上同时启动的多个版本重复执行。版本 1（`v0001_baseline.py`）是引入版本号之前的表结构，同时负责升级旧版本留下的数据库。如果数据库记录的版本比代码认识的更新，访问数据库会失败，并提示换用更新的版本。

修改表结构时，新增 `vNNNN_<name>.py` 并实现 `upgrade(connection)`，按下一个版本号追加到 `MIGRATIONS`，同时补测试。SQL 要么两种数据库都能运行，要么用 `connection.postgres` 分支处理。已经发布的迁移不要再修改，因为已执行过的数据库不会再执行它。

## 故障排查

- **浏览器还是旧版。** 构建镜像后，需要让 Compose 应用新镜像才会替换运行容器。运行 `docker compose up -d --build`，或使用 Watch 模式。两个服务启动后再刷新。
- **页面能打开，但按钮和上传没有反应。** Next.js 开发服务器只向 `frontend/next.config.mjs` 中 `allowedDevOrigins` 列出的来源提供热更新连接，缺少这个连接时页面无法进入可交互状态。当前配置允许 `127.0.0.1` 和 `localhost`。如果通过其他主机名访问开发服务器，请把它加入该配置并重启前端。
- **上传后分析失败。** PDF 仍在 Documents。先看界面提示，修复模型或提取问题后点 **Analyse**。已保存的文件无需重传。
- **后端日志。** 用 `docker compose logs -f backend`。应用 JSON 日志默认使用 UTC。把 `MYPRIVATEAI_LOG_TIMEZONE` 设为 IANA 时区（例如 `Australia/Sydney`）即可显示带偏移的当地时间；无法识别的时区会回退到 UTC。日志省略请求正文、文件名和文档内容。向量索引无法打开时，Documents 仍可列出已保存文件及上次的索引状态。
- **数据存储。** Docker 使用 `myprivateai_data` 数据卷。停止或重建容器会保留数据卷。具体路径见[架构](ARCHITECTURE.zh-CN.md)。

## 把 Docker 数据迁到 Mac 文件夹

默认命名卷在删除或重建容器后也会保留。若想直接在 Mac 上查看和备份数据，可以用 [本机目录配置](../docker-compose.local-data.yml) 把 `~/.myprivateai-docker` 挂到容器的 `/data`。先在项目根目录复制**完整**数据，一起保留 PDF、SQLite、已有的旧账单 JSON 和索引。

```bash
data_dir="$HOME/.myprivateai-docker"
mkdir -m 700 "$data_dir" &&
  docker compose stop backend &&
  docker compose cp backend:/data/. "$data_dir/" &&
  test -s "$data_dir/myprivateai.sqlite3"
```

如果目录已经存在，先核对里面是否已有数据。复制失败时用 `docker compose start backend` 恢复原服务。复制并检查数据库文件成功后，再用本机目录配置启动：

```bash
export MYPRIVATEAI_HOST_UID="$(id -u)" MYPRIVATEAI_HOST_GID="$(id -g)"
docker compose -f docker-compose.yml -f docker-compose.local-data.yml run --rm --no-deps backend \
  sh -c 'test -w /data && test -w /data/myprivateai.sqlite3' &&
docker compose -f docker-compose.yml -f docker-compose.local-data.yml up -d --build
```

刷新 Documents 和 Spending → Credit cards，核对文件与账单。原命名卷继续保留。以后重建容器时沿用同一个配置组合和本机目录；开发时可用相同的两个 `-f` 参数加 `up --build --watch`。 [Docker 复制说明](https://docs.docker.com/reference/cli/docker/container/cp/)
