# 开发优先级

[English](DEVELOPMENT_PLAN.md)

当前里程碑是做出可重复演示的 **Credit Cards**。PDF 上传、提取、对账、单笔分类和商户描述规则已经实现。 [实现说明](DOCUMENT_ANALYSIS.zh-CN.md)

- [ ] 确认本轮改动通过现有 GitHub Actions，确定可复现的试玩版本如何交付。
- [ ] 用两期虚构账单走通完整流程。分析第一份 PDF，查看余额和原文页码，修改一笔交易并应用商户描述规则，再用第二份 PDF 验证规则。刷新检查记录是否保留。
- [ ] 用标注过的 PDF 评估真实模型，记录漏提或重复的交易、金额和借贷方向准确性、人工分类修正次数以及对账差额。
- [ ] 录制简短演示，准备好后放到首页 README。

**Finance** 页面已经可以汇总信用卡账单和手动支出（含周期性支出）的月度花销。[Finance](FINANCE.zh-CN.md)**Assistant** 可以在聊天里记录手动支出（确认后保存），并回答花销和文档的问题。[Assistant](ASSISTANT.zh-CN.md)**Assets & Liabilities** 页面可以按日期记录账户余额并画出净资产趋势。[资产和负债](ASSETS.zh-CN.md)下一步：用真实月度花销做收入和房贷 offset 还款模拟，并作为工具提供给 Assistant。

更完整的[家庭财务看板](FAMILY_FINANCE_DASHBOARD.zh-CN.md)，包括房贷抵扣账户和养老金预测，留到后续。最初的产品范围见[初始规格](SPEC.zh-CN.md)。
