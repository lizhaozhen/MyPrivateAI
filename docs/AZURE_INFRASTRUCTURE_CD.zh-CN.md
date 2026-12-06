# Azure 基础设施 CD

[English](AZURE_INFRASTRUCTURE_CD.md)

## 预览 Terraform 状态存储

`infra/azure-bootstrap` 定义基础设施工作流要用的 Terraform 状态存储。它使用澳洲东部的独立资源组和标准 LRS Blob Storage，容器名为 `tfstate`，访问级别为私有。存储禁用共享密钥和匿名访问，启用 Blob 版本控制，并将删除的 Blob 保留七天。AzAPI 通过 Azure Resource Manager 管理这些资源，无需读取存储密钥。

在已登录 Azure 的本机终端运行：

```sh
terraform -chdir=infra/azure-bootstrap init
terraform -chdir=infra/azure-bootstrap plan
```

这套配置从 Git 忽略的 `terraform.tfvars` 读取订阅 ID。在新签出的仓库里，创建该文件并填写目标订阅的 `subscription_id`。首次计划会显示新增四项，分别是资源组、存储账户、Blob 服务设置和容器。初始化用的 Terraform 状态文件也应保存在版本控制之外。

执行 apply 时，AzAPI 可以在新订阅中注册 `Microsoft.Storage`。如果 Azure 仍报 `MissingSubscriptionRegistration`，运行 `az provider register --namespace Microsoft.Storage --wait` 等待注册完成，再回到同一目录重试 apply。Terraform 会从已有状态继续。

## 预览 GitHub Actions 的状态访问权限

状态存储创建后，把[前端部署指南](AZURE_FRONTEND.zh-CN.md#首次部署)中已核对的仓库 `main` 分支 subject 填入初始化目录的 `terraform.tfvars`，变量名为 `github_oidc_subject`。再次运行 `terraform -chdir=infra/azure-bootstrap plan`。计划会新增一个托管身份、一条 GitHub 联合凭据，以及只覆盖 `tfstate` 容器的 **Storage Blob Data Contributor** 角色授权。

`github_infrastructure_variables` 输出提供基础设施工作流用到的标识符。部署应用资源的权限单独配置。发布前端镜像继续使用独立的[前端工作流](AZURE_FRONTEND.zh-CN.md)。

[Terraform 的 Azure Blob 状态后端](https://developer.hashicorp.com/terraform/language/backend/azurerm)
