# Azure 基础设施 CD

[English](AZURE_INFRASTRUCTURE.md)

## 预览 Terraform 状态存储

`infra/azure-bootstrap` 定义基础设施工作流要用的 Terraform 状态存储。它使用澳洲东部的独立资源组和标准 LRS Blob Storage，容器名为 `tfstate`，访问级别为私有。存储禁用共享密钥和匿名访问，启用 Blob 版本控制，并将删除的 Blob 保留七天。AzAPI 通过 Azure Resource Manager 管理这些资源，无需读取存储密钥。

在已登录 Azure 的本机终端运行：

```sh
terraform -chdir=infra/azure-bootstrap init
terraform -chdir=infra/azure-bootstrap plan
```

这套配置从 Git 忽略的 `terraform.tfvars` 读取订阅 ID。在新签出的仓库里，创建该文件并填写目标订阅的 `subscription_id`。首次计划会显示新增四项，分别是资源组、存储账户、Blob 服务设置和容器。初始化用的 Terraform 状态文件也应保存在版本控制之外。

执行 apply 时，AzAPI 可以在新订阅中注册 `Microsoft.Storage`。如果 Azure 仍报 `MissingSubscriptionRegistration`，运行 `az provider register --namespace Microsoft.Storage --wait` 等待注册完成，再回到同一目录重试 apply。Terraform 会从已有状态继续。

## 授权基础设施 CD

将初始化配置的 `github_oidc_subject` 设置为已核对的 `main` 分支 subject，即 `repo:lizhaozhen@3349789/MyPrivateAI@1473828595:ref:refs/heads/main`。部署其他仓库时，使用 GitHub 为该仓库 `main` 分支签发的完整 subject。用 Azure Owner 登录本机终端，注册 Container Apps，预览并应用初始化计划。

```sh
az provider register --namespace Microsoft.App --wait
terraform -chdir=infra/azure-bootstrap plan
terraform -chdir=infra/azure-bootstrap apply
```

基础设施身份能写入 `tfstate`，也能管理专用的前端资源组。它只能把 **Container Apps Contributor** 角色分配给独立的前端发布身份。初始化资源组保存托管身份和采用 RBAC 的私有镜像 Key Vault。容器托管身份可以读取这个保管库，Azure Owner 在这里存放镜像读取令牌。

用 `terraform -chdir=infra/azure-bootstrap output github_infrastructure_variables` 获取 GitHub 仓库的 Actions **Variables**。工作流靠这些标识符通过 OIDC 连接 Azure Blob 状态后端。初次运行时，若镜像变量留空，工作流会检查状态连接和 Terraform 配置。Terraform 使用仓库锁定的 provider 版本，Linux runner 所需的校验值会记录在 runner 上。

## 自动应用基础设施变更

在 `main` 推送修改 `infra/azure-bootstrap/**`、`infra/azure-app/**` 或基础设施工作流的提交会运行共享的 Terraform 工作流。`infra/azure-app` 包含整个应用栈：Container Apps 环境、前后端应用和后端存储。它最初叫 `infra/azure-frontend`，所以远程状态的 key 仍是 `azure-frontend.tfstate`。请保留这个 key：改了它，Terraform 会读到空状态并重建所有资源。前端尚未配置时，工作流会验证初始化配置。首次填写镜像变量后，也可以手动运行一次。Terraform 计划退出码为 2 时应用这份保存的计划，无变更时跳过 apply，出错时停止。首次部署后的镜像更新由独立的[前端工作流](AZURE_FRONTEND.zh-CN.md)处理。

基础设施和应用发布共用一个队列，避免镜像更新与 Terraform 同时修改应用。

拉取请求的 CI 会分别用各自锁定的 provider schema 校验 bootstrap 和应用配置。

## 启用后端 CD

Azure 所有者可以在应用 bootstrap 时设置 `enable_backend = true`。启用后，基础设施身份可在现有资源组内为后端发布身份分配 Container Apps Contributor，并为后端发布和运行身份分配 Storage Blob Data Contributor。设置 `AZURE_BACKEND_IMAGE` 后，现有基础设施工作流会部署后端应用和存储。[后端部署步骤](AZURE_BACKEND.zh-CN.md)

[Terraform 的 Azure Blob 状态后端](https://developer.hashicorp.com/terraform/language/backend/azurerm)
