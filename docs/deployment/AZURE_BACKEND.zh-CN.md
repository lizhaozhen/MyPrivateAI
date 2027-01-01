# 后端存储与 Azure 发布

[English](AZURE_BACKEND.md)

## 独立选择文件存储和数据库

| 配置项 | 本地默认配置 | Azure |
| --- | --- | --- |
| `MYPRIVATEAI_PDF_STORAGE` | `local`，PDF 存到 `MYPRIVATEAI_DATA_DIR/documents` | `azure`，设置 `MYPRIVATEAI_BLOB_ACCOUNT_URL` 和 `MYPRIVATEAI_BLOB_CONTAINER` |
| `MYPRIVATEAI_DATABASE_URL` | 留空，文档和账单使用 SQLite，向量使用 Chroma | 填写 PostgreSQL 连接 URL，使用启用了 pgvector 的 Azure Database for PostgreSQL Flexible Server |

在后端环境中改配置，重启应用即可切换。Docker Compose 会传入这些变量，见[配置示例](../../.env.example)。本机开发需要连接 Azure Blob 时，可以用具备文档容器 **Storage Blob Data Contributor** 权限的身份执行 `az login`。Container Apps 使用分配给它的托管身份。Azure 之外的 Compose 环境可以通过示例中的 SDK 环境变量使用 Azure 服务主体。

FastAPI 的文档路由用 `Depends(get_pdf_storage)` 填充存储参数。工厂函数选择一个实现 `PdfStorage` 协议的对象，相当于 C# 端点注入一个接口类型。FastAPI 测试可以通过 `app.dependency_overrides` 替换这个工厂。数据库操作共用 `database()` 事务上下文，由配置的 URL 决定使用 SQLite 还是 psycopg。

上传时会创建临时文件用于解析。重新分析时从当前存储读取原始 PDF。PostgreSQL 保存文档元数据、文本分块、账单、分类和向量。切换驱动会使用新配置的存储。已有数据需要单独迁移，PDF 和对应数据库记录要一起迁移。变更向量模型供应商，或将现有 Chroma 文档库迁移到 PostgreSQL 后，需要重新索引。

## 合并前验证

创建拉取请求并等待 CI 通过。CI 会运行 SQLite 和临时 pgvector 数据库测试，构建 Docker 镜像，并在关闭远程状态后端的情况下校验两套 Terraform 配置。

## 首次部署 Azure 后端

1. 在本地 bootstrap 变量中设置 `enable_backend = true`，执行 [Azure 基础设施 bootstrap](AZURE_INFRASTRUCTURE.zh-CN.md)。它会创建独立的后端发布身份、运行身份和后端 Key Vault。执行 `terraform -chdir=infra/azure-bootstrap output -raw backend_key_vault_name` 可以取得 Vault 名称。
2. 创建或选择 Azure Database for PostgreSQL Flexible Server。创建应用数据库及专用登录角色，并允许该角色在应用 schema 中建表。将 `vector` 加入服务参数 `azure.extensions` 的允许列表，再以管理员身份在应用数据库执行 `CREATE EXTENSION IF NOT EXISTS vector;`。按 [PostgreSQL 网络配置](#postgresql-网络配置) 设置访问规则。[在 Azure 启用 pgvector](https://learn.microsoft.com/en-us/azure/postgresql/extensions/how-to-use-pgvector)
3. 在后端 Key Vault 中添加 `database-url` 作为应用的 PostgreSQL 连接 URL，并添加 `ghcr-pull-token` 作为具有 `read:packages` 权限的 GitHub classic PAT。PAT 所属账户需与 `AZURE_GHCR_USERNAME` 一致，并拥有后端 GHCR 软件包的读取权限。PostgreSQL URL 使用 TLS 主机名验证，例如 `postgresql://USER:PASSWORD@SERVER.postgres.database.azure.com:5432/DATABASE?sslmode=verify-full&sslrootcert=/etc/ssl/certs/ca-certificates.crt`。用户名和密码中的特殊字符需要做 URL 百分号编码。[Azure PostgreSQL TLS 配置](https://learn.microsoft.com/en-us/azure/postgresql/flexible-server/how-to-connect-tls-ssl)
4. 保持 `AZURE_BACKEND_APP` 未设置，在 GitHub 的 `main` 分支运行 **Deploy Azure backend**，构建、测试并发布初始后端镜像。将运行摘要中的镜像摘要引用写入仓库 Actions 变量 `AZURE_BACKEND_IMAGE`。保留现有的 `AZURE_FRONTEND_IMAGE` 和 `AZURE_GHCR_USERNAME`。
5. 在 `main` 运行 **Deploy Azure infrastructure**。Terraform 会在现有环境中创建内部后端 Container App、包含私有 `documents` 和 `build-sources` 容器的 Storage Account，以及所需的作用域权限。等待 Azure RBAC 生效，将运行摘要中的四个后端变量加入仓库 Actions 变量。然后再运行一次 **Deploy Azure backend**，归档 Dockerfile 并验证配置后的部署。

后端使用 Consumption 计划，每个副本 0.5 vCPU、1 GiB 内存，副本数为零到一。保持后端地址仅在内部可用。公开前端一旦代理后端请求，外部就可以通过代理访问后端路由。前端代理支持独立客户会话、访客上传和可选的 OIDC 登录。开放测试部署前，先配置公开来源并分配已有数据。 [账号配置](../features/ACCOUNTS.zh-CN.md)

## 缩到零与冷启动

| 设置 | 值 | 位置 |
| --- | --- | --- |
| 副本数 | `min_replicas = 0`，`max_replicas = 1` | [`backend_app.tf`](../../infra/azure-app/backend_app.tf) |
| 就绪检查 | `GET /api/ready` 成功一次即就绪，每 10 秒检查一次，最多失败 12 次 | [`backend_app.tf`](../../infra/azure-app/backend_app.tf) |
| 服务端渲染页面的请求 | 超时 60 秒 | [`serverApi.ts`](../../frontend/src/lib/serverApi.ts) |
| 代理的 `/api/*` 请求 | `proxyTimeout` 为 60 秒 | [`next.config.mjs`](../../frontend/next.config.mjs) |

约五分钟没有请求后（冷却时间 300 秒），Azure 会停止后端。下一个请求会启动容器并等待它就绪，所以闲置后第一次打开页面会比较慢。如果启动超过 60 秒，重新加载页面即可。后端停止时，内存中的限流计数会清零。文档、账单和会话都保存在容器之外。

后端以前始终保留一个副本。2026 年 12 月 6 日至 2027 年 1 月 1 日，Container Apps 账单共 A$16.66，其中闲置费用为 A$16.42，而 12 月 17 日之后后端没有收到任何请求。如果愿意付这笔费用来加快首次访问，可以设置 `min_replicas = 1`。

## PostgreSQL 网络配置

目前保留现有的 PostgreSQL IP 白名单，网络月费没有新增。仅允许后端 Container App 的 ARM 属性 `properties.outboundIpAddresses` 列出的地址及必要的管理 IP。保持 **Allow public access from any Azure service within Azure to this server** 关闭。Azure 可能变更应用的出站 IP。地址清单有变动时更新防火墙，再从 Azure 内部检查 `GET /api/ready`。[Container Apps 网络](https://learn.microsoft.com/en-us/azure/container-apps/networking) · [PostgreSQL 防火墙规则](https://learn.microsoft.com/en-us/azure/postgresql/security/security-firewall-rules)

等项目需要稳定的私网连接时再迁移。保留现有 PostgreSQL 实例，新建接入 VNet 的 Container Apps 环境，并配置 PostgreSQL Private Endpoint 和私有 DNS。先在新环境验证 `GET /api/ready`，再切换流量并关闭 PostgreSQL 公网访问。如果前端使用内部 API 地址，确认它仍能访问后端。[Container Apps VNet 配置](https://learn.microsoft.com/en-us/azure/container-apps/custom-virtual-networks) · [PostgreSQL 私有终结点](https://learn.microsoft.com/en-us/azure/postgresql/network/how-to-networking-servers-deployed-public-access-add-private-endpoint)

按 2026 年 12 月 Australia East 的价格估算，私网方案在 Standard Load Balancer 免费额度覆盖用量时，每月新增约 A$17–23，按零售价计则约 A$45–50。区间取决于 Container Apps 环境采用内部还是外部模式。NAT Gateway 加专用静态公网 IP 约 A$55/月，容器环境的网络费用另计。以上按每月 730 小时估算，按量费用另计。[Azure 免费服务](https://azure.microsoft.com/en-au/pricing/free-services/) · [Private Link 定价](https://azure.microsoft.com/en-au/pricing/details/private-link/) · [NAT Gateway 定价](https://azure.microsoft.com/en-au/pricing/details/azure-nat-gateway/)

## 配置生产 OpenAI

在 GitHub **Settings → Secrets and variables → Actions → Variables** 设置普通变量。

| 变量 | 值 |
| --- | --- |
| `AZURE_BACKEND_LLM_MODEL` | `gpt-6-luna`，用于分析和生成回答 |
| `AZURE_BACKEND_EMBEDDING_MODEL` | `text-embedding-3-small`，用于文档索引和检索 |
| `AZURE_BACKEND_MODEL_ENABLED` | 在后端 Key Vault 已保存 `llm-api-key` 后设为 `true` |

模型名称留空时，后端沿用镜像默认值。直接在后端 Key Vault 创建 `llm-api-key`，填入生产 OpenAI API key。Terraform 将密钥引用注入 `MYPRIVATEAI_LLM_API_KEY`，Container App 使用运行身份解析该引用。保存变量后，在 `main` 上运行 **Deploy Azure infrastructure** 应用设置。部署后可从内部调用 `GET /api/health`，检查 `model_provider` 和 `model_configuration_complete`，再用合成 PDF 验证模型调用。[OpenAI 模型目录](https://developers.openai.com/api/docs/models)

## 后续发布

`main` 上的 `backend/**`、根目录 Docker 构建忽略文件或任一后端工作流变更会触发后端 CD。工作流使用临时 pgvector 数据库和 Blob 客户端替身运行测试，在 Docker 镜像中验证上传和删除，再将私有镜像发布到 GHCR。随后，GitHub Actions 使用 Azure OIDC，将 `backend/Dockerfile` 上传到 `build-sources/backend/<提交 SHA>/Dockerfile`，并按镜像摘要部署。运行身份可以访问文档容器，发布身份可以访问构建归档容器和更新后端应用。

修订版本必须通过 `GET /api/ready`，它会检查数据库和 PDF 存储是否可用。`GET /api/health` 报告应用和模型配置。Terraform 管理部署配置，后端 CD 工作流更新镜像。
