# MyPrivateAI

[English](README.md)

MyPrivateAI 是一个本地优先的银行 PDF 账单工具。上传信用卡账单，就能对照原文核对提取出的交易，并建立后续账单也能沿用的消费分类规则。

## 现在能做什么

- **Documents** 自动识别文件类型，展示提取出的账单明细、原文页码和对账差额。
- **Credit Cards** 将识别出的信用卡账单保存为草稿。可以按时间或分类看交易，改单笔分类，也可以把银行交易描述拖到另一分类，将规则应用到多期账单。
- **Finance** 按自然月和分类统计花销，合并已保存的信用卡账单和手动支出（例如现金或直接扣款）。手动支出可以是一次性的，也可以按每周、每两周、每月、每季度、每半年或每年重复。
- **Assets & Liabilities** 按日期记录你拥有的和欠下的余额，并画出每个月末的净资产。
- **Assistant** 是一个聊天助手，可以记录手动支出、回答月度花销问题，并引用已索引的 PDF。它提议的修改都要你确认后才会保存。

## 启动应用

安装 Docker Desktop 或带 Compose 的 Docker。首次配置时，从示例文件创建本地配置。使用 OpenAI 时，填入 API Key 并选择账户可用的模型。 [配置示例](.env.example) · [本地模型配置](docs/LOCAL_MODELS.zh-CN.md)

```bash
test -f .env || cp .env.example .env
docker compose up --build
```

打开 [MyPrivateAI](http://127.0.0.1:5173/)，进入 **Documents**，上传可选中文字的信用卡 PDF。然后到 **Credit Cards** 打开保存的草稿，用 **Manage categories** 建立分类规则。公开演示使用虚构或脱敏 PDF。

默认情况下，原始 PDF 和保存后的记录都在本地 Docker 数据卷。配置 OpenAI 时，后端会发送提取出的页面文字供模型分析。搜索索引和问答使用各自配置的模型服务。 [架构与数据流](docs/ARCHITECTURE_FLOW.zh-CN.md)

## 文档

| 文档 | 内容 |
| --- | --- |
| [访客与 OIDC 账号](docs/USER_ACCOUNTS.zh-CN.md) | 访客会话、注册、托管和旧数据 |
| [架构](docs/ARCHITECTURE_FLOW.zh-CN.md) | 组件、接口、存储和模型调用边界 |
| [PDF 与 Credit Cards 实现](docs/DOCUMENT_ANALYSIS.zh-CN.md) | 提取、校验、人工修改和分类规则 |
| [开发者指南](docs/DEVELOPMENT.zh-CN.md) | 本地运行、Docker Watch、测试、CI 和故障排查 |
| [Finance](docs/FINANCE.zh-CN.md) | 月度花销、手动支出和周期规则 |
| [Assistant](docs/ASSISTANT.zh-CN.md) | 聊天、工具、确认修改和新增工具 |
| [资产和负债](docs/ASSETS.zh-CN.md) | 账户、余额历史和净资产 |
| [开发优先级](docs/DEVELOPMENT_PLAN.zh-CN.md) | Credit Cards 打磨、评估和演示交付 |

[将前端部署到 Azure](docs/AZURE_FRONTEND.zh-CN.md) · [将后端部署到 Azure](docs/AZURE_BACKEND.zh-CN.md)
