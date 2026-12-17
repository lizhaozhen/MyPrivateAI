# 文档

[English](README.md)

先看[架构](ARCHITECTURE.zh-CN.md)了解各部分怎么配合，再看 [AI 设计](ai/AI_DESIGN.zh-CN.md)了解应用如何使用语言模型。

## 总览

| 文档 | 内容 |
| --- | --- |
| [架构](ARCHITECTURE.zh-CN.md) | 组件、接口、存储和数据流向 |
| [AI 设计](ai/AI_DESIGN.zh-CN.md) | 账单提取、调用工具的助手、RAG、模型服务和防护措施 |
| [技术栈](TECH_STACK.zh-CN.md) | 用到的每项技术及其用途 |
| [开发者指南](DEVELOPMENT.zh-CN.md) | 本地运行、代码结构、测试、CI、数据库迁移和故障排查 |
| [路线图](ROADMAP.zh-CN.md) | 已完成、下一步和后续计划 |

## 功能

| 文档 | 内容 |
| --- | --- |
| [Documents 与 Credit Cards](features/CREDIT_CARDS.zh-CN.md) | PDF 上传、提取、对账、分类和描述规则 |
| [Overview 与 Spending](features/FINANCE.zh-CN.md) | 页面编排、Overview、月度花销、筛选、手动支出和周期规则 |
| [净资产与房贷](features/ASSETS.zh-CN.md) | 账户、余额历史、净资产和房贷页面 |
| [Assistant](features/ASSISTANT.zh-CN.md) | 聊天、工具和确认修改 |
| [访客与 OIDC 账号](features/ACCOUNTS.zh-CN.md) | 会话、登录、数据归属和限流 |
| [Chrome 插件](features/CHROME_EXTENSION.zh-CN.md) | 根据已索引的个人资料自动填写求职申请 |

## AI

| 文档 | 内容 |
| --- | --- |
| [AI 设计](ai/AI_DESIGN.zh-CN.md) | 每一处模型调用以及围绕它的校验 |
| [提取评估](ai/EXTRACTION_EVALUATION.zh-CN.md) | 合成账单、打分方法和当前结果 |
| [Assistant 评估](ai/ASSISTANT_EVALUATION.zh-CN.md) | 针对工具调用 Assistant 的固定问题、检查项和结果 |
| [RAG 流程](ai/RAG.zh-CN.md) | 切片、Embedding、向量索引和检索 |
| [本地模型](ai/LOCAL_MODELS.zh-CN.md) | 用 Ollama 运行聊天和 Embedding 模型 |

## 部署

| 文档 | 内容 |
| --- | --- |
| [Azure 基础设施](deployment/AZURE_INFRASTRUCTURE.zh-CN.md) | Terraform 状态、初始身份和基础设施 CD |
| [Azure 前端](deployment/AZURE_FRONTEND.zh-CN.md) | 把 Next.js 镜像部署到 Container Apps |
| [Azure 后端](deployment/AZURE_BACKEND.zh-CN.md) | Blob Storage、带 pgvector 的 PostgreSQL、模型配置和后端 CD |

## 归档

早期方案，仅供参考，不代表当前系统。

- [初始规格](archive/SPEC.zh-CN.md)
- [家庭财务看板方案](archive/FAMILY_FINANCE_DASHBOARD.zh-CN.md)

## 文档约定

每份文档都有英文版和对应的中文版（以 `.zh-CN.md` 结尾）。修改代码时，在同一次改动里同步更新两种语言的文档。功能文档先写行为，再写接口，最后写实现和测试。
