# 在 Azure 部署前端

[English](AZURE_FRONTEND.md)

生产 Docker 镜像运行在 Azure Container Apps，默认区域为 Australia East。Consumption 计划每个副本使用 0.25 vCPU 和 0.5 GiB 内存，副本数为零到一。Azure 提供 `azurecontainerapps.io` 下的 HTTPS 地址。缩到零副本后，第一次打开页面可能较慢，因为[后端也会缩到零](AZURE_BACKEND.zh-CN.md#缩到零与冷启动)。

同一 Azure 订阅下的 Container Apps 共享每月 200 万次请求、180,000 vCPU 秒和 360,000 GiB 秒的免费额度。GHCR 目前免收容器镜像的存储和传输费用。Key Vault 操作与 GitHub Actions 用量分别计费。应用使用日志流。

[Container Apps 计费](https://learn.microsoft.com/azure/container-apps/billing) · [GHCR 计费](https://docs.github.com/en/billing/concepts/product-billing/github-packages) · [Key Vault 价格](https://azure.microsoft.com/en-au/pricing/details/key-vault/)

## 首次部署

1. 完成[基础设施 CD 的初始化授权](AZURE_INFRASTRUCTURE.zh-CN.md#授权基础设施-cd)。Azure Owner 执行一次初始化，之后由 GitHub Actions 管理前端资源。
2. 如果还没有初始镜像，在 GitHub 的 **Actions → Deploy Azure frontend** 中选择 `main` 运行，保持 `AZURE_FRONTEND_APP` 未设置。工作流构建镜像，等容器首页可访问后将镜像发布到私有 GHCR。从运行摘要复制带摘要的镜像地址。
3. 用有权读取镜像的 GitHub 账户创建带 `read:packages` 权限的经典个人访问令牌。在 Azure 门户把令牌值直接写入初始化阶段创建的 Key Vault，密钥名为 `ghcr-pull-token`。用 `terraform -chdir=infra/azure-bootstrap output -raw frontend_key_vault_name` 查看保管库名称。
4. 在 GitHub 仓库的 Actions **Variables** 中，将带摘要的镜像地址填入 `AZURE_FRONTEND_IMAGE`，将令牌所属账户的用户名填入 `AZURE_GHCR_USERNAME`。在 `main` 运行 **Deploy Azure infrastructure**。它预览并部署前端、验证 HTTPS 首页，然后把网址和前端 Actions 变量显示在运行摘要中。
5. 把摘要中的前端应用名、资源组和 Client ID 填入仓库 Actions 变量。以后前端改动合入 `main`，工作流会自动构建镜像并通过 OIDC 更新应用。Terraform 管理应用配置，前端发布工作流管理后续镜像版本。

## 在本地运行生产镜像

```sh
docker build -f frontend/Dockerfile.production -t myprivateai-frontend frontend
docker run --rm -p 127.0.0.1:8080:8080 myprivateai-frontend
```

打开[前端页面](http://127.0.0.1:8080/)。在 Azure 上，先访问 HTTPS 地址唤醒应用，再用门户的 **Console** 或 `az containerapp exec --name <app> --resource-group <group>` 进入正在运行的容器。

## 连接后端

按[后端部署指南](AZURE_BACKEND.zh-CN.md)设置 FastAPI、PostgreSQL 和 PDF Blob Storage。连接后端前，先配置客户会话和公开来源。 [账号配置](../features/ACCOUNTS.zh-CN.md)

将内部 API 地址设置在 GitHub 仓库变量 `MYPRIVATEAI_API_PROXY_TARGET` 中用于构建时的转发规则，同时通过 Terraform 变量 `backend_origin` 配置服务端读取。
