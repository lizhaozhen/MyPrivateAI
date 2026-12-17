# 路线图

[English](ROADMAP.md)

目标是打通一个闭环：从银行账单，到真实的月度花销，再到房贷何时还清。应用首先给家庭自用，其次作为作品集项目。

## 已完成

- **Documents 与 Credit Cards：** PDF 上传、逐页提取、对账、分类修改和描述规则。[详情](features/CREDIT_CARDS.zh-CN.md)
- **Overview 与 Spending：** 介绍页，以及汇总信用卡账单和手动支出（含周期性支出）、可筛选的月度花销。[详情](features/FINANCE.zh-CN.md)
- **Net worth 与 Home loan：** 按日期记录账户余额和月末净资产，房贷和 offset 有单独页面。[详情](features/ASSETS.zh-CN.md)
- **Assistant：** 会调用工具的聊天助手，回答花销和文档问题，确认后记录支出。[详情](features/ASSISTANT.zh-CN.md)
- **平台：** 访客与 OIDC 账号、SQLite 或带 pgvector 的 PostgreSQL、OpenAI 或 Ollama、CI、端到端测试和 Azure 部署。

## 当前：评估与演示

- [x] **提取评估。** 8 份合成账单，一条命令即可运行，结果见[提取评估](ai/EXTRACTION_EVALUATION.zh-CN.md)。
- [x] **提取时保留列位置。** 账单分析读取按文字位置排好的行；评估中 142 个金额现已全部正确。
- [ ] **比较模型。** 用一个更小的托管模型和一个本地 Ollama 模型跑评估，比较准确率、延迟和 token。
- [x] **Assistant 评估。** 用虚构数据提 17 个问题，结果见 [Assistant 评估](ai/ASSISTANT_EVALUATION.zh-CN.md)。
- [ ] **检索评估。** 用标注问题测 recall@k，并检查引用是否支撑答案。
- [ ] **可重复的演示。** 用两期虚构账单走完整流程：分析第一份、修改一笔交易、应用描述规则，再用第二份验证规则并刷新确认。为 README 录一段简短演示。

## 下一步：房贷模拟

- [x] 用真实月度花销以及 Home loan 页面显示的房贷和 offset 余额，做收入与房贷 offset 还款模拟。[详情](features/ASSETS.zh-CN.md#还款模拟)
- [ ] 把模拟、净资产和余额更新作为工具提供给 Assistant，让它能回答「每月多存 $500 到 offset，什么时候能覆盖贷款？」。
- [ ] 从上传的账单读取信用卡欠款，不再手动录入。

## 以后

- 每位家庭成员的养老金（superannuation）预测。
- 账单和到期日。
- Assistant 改进：保存对话、流式回复，以及在每个页面都能打开的聊天面板。
- 可配置的看板。见归档的[家庭财务看板方案](archive/FAMILY_FINANCE_DASHBOARD.zh-CN.md)。

最初的产品范围见归档的[初始规格](archive/SPEC.zh-CN.md)。
