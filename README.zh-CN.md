# MyPrivateAI

[English](README.md)

MyPrivateAI 是一个本地优先的银行 PDF 账单工具。上传信用卡账单，就能对照原文核对提取出的交易，并建立后续账单也能沿用的消费分类规则。

## 现在能做什么

- **Documents** 自动识别文件类型，展示提取出的账单明细、原文页码和对账差额。
- **Overview** 介绍这个应用，列出上手步骤，并链接到每个功能。
- **Spending** 按自然月和分类统计花销，合并信用卡账单和手动支出，可以按月份范围、来源和分类筛选。下面有几个子页面：
  - **Credit cards** 将识别出的信用卡账单保存为草稿。可以按时间或分类看交易，改单笔交易的分类。
  - **Manual expenses** 记录现金、转账和直接扣款，可以是一次性的，也可以按每周、每两周、每月、每季度、每半年或每年重复。
  - **Categories** 编辑分类清单，把银行交易描述移到某个分类，并应用到多期账单。
- **Home loan** 显示房贷、offset，以及扣掉 offset 后还欠多少，并显示它们的历史变化；还能模拟 offset 什么时候覆盖房贷、房贷什么时候还清。
- **Net worth** 按日期记录你拥有的和欠下的余额，并画出每个月末的净资产。
- **Assistant** 是一个聊天助手，可以记录手动支出、回答月度花销问题，并引用已索引的 PDF。它提议的修改都要你确认后才会保存。

## 如何使用 AI

- **账单提取：** 聊天模型把每一页 PDF 转成带类型的交易，再由代码校验结构、把每一行与原页文字比对，并用整数分对账。结果保存为待你核对的草稿。
- **调用工具的助手：** 不依赖框架、自己实现的小型 Agent 循环。工具参数由 Pydantic 校验，模型从不自己计算合计，所有写入都要你确认。
- **带引用的 RAG：** 按页切片，存入 Chroma 或 pgvector，只检索你自己的文档，回答注明文件和页码。
- **模型可选：** OpenAI 或本地 Ollama，聊天和 Embedding 分别配置。

- **有实测数据：** 在 8 份合成账单（142 笔交易）上，提取能找到每一行，所有金额完全正确。第一次运行时唯一的正负号错误被对账发现，保留列位置后已修复。[提取评估](docs/ai/EXTRACTION_EVALUATION.zh-CN.md)
- **Assistant 有评估：** 17 个固定问题覆盖记录支出、缺信息时追问、根据数据和文档回答、不编造数字。评估发现一个工具描述太含糊，改写后 51 次回答全部通过。[Assistant 评估](docs/ai/ASSISTANT_EVALUATION.zh-CN.md)

[AI 设计](docs/ai/AI_DESIGN.zh-CN.md)说明每一处模型调用以及围绕它的校验。

## 启动应用

安装 Docker Desktop 或带 Compose 的 Docker。首次配置时，从示例文件创建本地配置。使用 OpenAI 时，填入 API Key 并选择账户可用的模型。 [配置示例](.env.example) · [本地模型配置](docs/ai/LOCAL_MODELS.zh-CN.md)

```bash
test -f .env || cp .env.example .env
docker compose up --build
```

打开 [MyPrivateAI](http://127.0.0.1:5173/)，进入 **Documents**，上传可选中文字的信用卡 PDF。然后到 **Spending → Credit cards** 打开保存的草稿，在 **Spending → Categories** 建立分类规则。公开演示使用虚构或脱敏 PDF。

默认情况下，原始 PDF 和保存后的记录都在本地 Docker 数据卷。配置 OpenAI 时，后端会发送提取出的页面文字供模型分析。搜索索引和问答使用各自配置的模型服务。 [架构与数据流](docs/ARCHITECTURE.zh-CN.md)

## 文档

| 从这里开始 | |
| --- | --- |
| [架构](docs/ARCHITECTURE.zh-CN.md) | 组件、接口、存储和数据流 |
| [AI 设计](docs/ai/AI_DESIGN.zh-CN.md) | 提取、助手、RAG、模型服务、防护措施和评估 |
| [技术栈](docs/TECH_STACK.zh-CN.md) | 语言、框架、AI、测试和云 |
| [开发者指南](docs/DEVELOPMENT.zh-CN.md) | 本地运行、测试、CI 和故障排查 |
| [路线图](docs/ROADMAP.zh-CN.md) | 已完成和下一步 |

所有功能、AI 和部署文档都列在[文档索引](docs/README.zh-CN.md)里。

## 许可证

[MIT](LICENSE)
