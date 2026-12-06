# 在 Azure 部署前端

[English](AZURE_FRONTEND.md)

生产 Docker 镜像运行在 Azure Container Apps，默认区域为 Australia East。Consumption 计划每个副本使用 0.25 vCPU 和 0.5 GiB 内存，副本数为零到一。Azure 提供 `azurecontainerapps.io` 下的 HTTPS 地址。缩到零副本后，第一次打开页面可能较慢。

同一 Azure 订阅下的 Container Apps 共享每月 200 万次请求、180,000 vCPU 秒和 360,000 GiB 秒的免费额度。GHCR 目前免收容器镜像的存储和传输费用。Key Vault 操作与 GitHub Actions 用量分别计费。应用使用日志流。

[Container Apps 计费](https://learn.microsoft.com/azure/container-apps/billing) · [GHCR 计费](https://docs.github.com/en/billing/concepts/product-billing/github-packages) · [Key Vault 价格](https://azure.microsoft.com/en-au/pricing/details/key-vault/)

## 首次部署

1. 用 Azure CLI 登录并选择订阅。按需注册 `Microsoft.App`、`Microsoft.KeyVault` 和 `Microsoft.ManagedIdentity`。执行 Terraform 的账户需要有创建资源和分配 Azure 角色的权限。
2. 在 `infra/azure-frontend` 创建 `terraform.tfvars`，填写 `subscription_id`、全局唯一的 `key_vault_name`，以及 GitHub OIDC 的 `github_oidc_subject = "repo:lizhaozhen@3349789/MyPrivateAI@1473828595:ref:refs/heads/main"`。这个仓库使用 GitHub 的[固定 ID 格式](https://docs.github.com/en/actions/reference/security/oidc#immutable-subject-claims)。部署其他仓库时，填写 GitHub 为该仓库 `main` 分支签发的完整 subject。运行 `terraform init`、`terraform plan` 和 `terraform apply`，创建环境、Key Vault 和身份。Terraform 本地状态文件保存在版本控制之外。
3. 把工作流放到 GitHub 的 `main` 分支，保持仓库 Actions 变量 `AZURE_FRONTEND_APP` 未设置，手动运行 **Deploy Azure frontend**。工作流构建镜像，等容器首页可访问后将镜像发布到私有 GHCR。从运行摘要复制带摘要的镜像地址。
4. 用有权读取镜像的 GitHub 账户创建带 `read:packages` 权限的经典个人访问令牌。在 Azure 门户把令牌值直接写入 Key Vault 的 `ghcr-pull-token`。在 `terraform.tfvars` 中将该 GitHub 用户名填入 `ghcr_username`，将镜像地址填入 `frontend_image`。再次运行 `terraform plan` 和 `terraform apply`。
5. 运行 `terraform output -json github_actions_variables`，将五个输出填为 GitHub 仓库的 Actions 变量。再次运行工作流，或合并前端改动到 `main`。GitHub 通过 OIDC 登录 Azure，按镜像摘要部署，等新版本就绪并验证 HTTPS 首页。网址可以从运行摘要或 `terraform output -raw frontend_url` 获取。

初次部署后，在 Terraform 中保留 `frontend_image` 的值。镜像版本由 CD 更新，应用配置由 Terraform 管理。

## 在本地运行生产镜像

```sh
docker build -f frontend/Dockerfile.production -t myprivateai-frontend frontend
docker run --rm -p 127.0.0.1:8080:8080 myprivateai-frontend
```

打开[前端页面](http://127.0.0.1:8080/)。在 Azure 上，先访问 HTTPS 地址唤醒应用，再用门户的 **Console** 或 `az containerapp exec --name <app> --resource-group <group>` 进入正在运行的容器。

## 后续接入后端

FastAPI、数据库和 PDF 的 Blob Storage 分开部署。仅部署前端时可以访问工作区界面，上传、分析和账单数据需要后端。连接含真实账单的 API 前，先配置登录和访问权限。

在 GitHub 仓库变量 `MYPRIVATEAI_API_PROXY_TARGET` 和 Terraform 变量 `backend_origin` 中填写同一个后端地址。前者用于构建时配置 API 转发，后者用于运行时的服务端读取。后端使用单独的 Azure 身份和 Key Vault 来注入 `MYPRIVATEAI_LLM_API_KEY`。
