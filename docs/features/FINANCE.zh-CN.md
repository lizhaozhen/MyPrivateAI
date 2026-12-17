# Overview 与 Spending

[English](FINANCE.md)

## 页面

侧边栏按要回答的问题给和钱有关的页面分组：

| 页面 | 路径 | 显示内容 |
| --- | --- | --- |
| Overview | `/` | 应用介绍、上手步骤，以及链接到每个功能的卡片。不显示任何数字。[Overview.tsx](../../frontend/src/features/overview/Overview.tsx) |
| Spending → Summary | `/spending` | 可筛选的月度花销，见下文。 |
| Spending → Credit cards | `/spending/credit-cards` | 已保存的账单和交易。[详情](CREDIT_CARDS.zh-CN.md) |
| Spending → Manual expenses | `/spending/manual` | 手动支出，见下文。 |
| Spending → Categories | `/spending/categories` | 两类来源共用的分类清单和描述规则。[详情](CREDIT_CARDS.zh-CN.md) |
| Home loan | `/home-loan` | 房贷和 offset 账户。[详情](ASSETS.zh-CN.md#房贷) |
| Net worth | `/net-worth` | 所有账户和净资产。[详情](ASSETS.zh-CN.md) |

旧地址（`/finance`、`/credit-cards`、`/credit-cards/categories`、`/bills`、`/assets`）会重定向到新地址。

Spending 合并两类花销：

- **信用卡**：已保存账单中的交易，应用当前分类规则。[PDF 与信用卡账单实现](CREDIT_CARDS.zh-CN.md)
- **手动支出**：不在信用卡上的支出，例如现金、银行转账、直接扣款和 BPAY 账单。

## 手动支出

每笔手动支出包含名称、金额、分类（与信用卡共用同一套分类）、频率和日期。频率有：一次性、每周、每两周、每月、每季度、每半年和每年。一次性支出的日期是付款当天；周期性支出的日期是第一次付款日，可以再设一个结束日期来停止。金额按 AUD 保存。

每月、每季度、每半年和每年的付款，保持第一次付款所在的日。如果某个月没有这一天，就落在该月最后一天，所以 1 月 31 日开始的月付会落在 2 月 28 日和 3 月 31 日。每周和每两周的付款分别间隔 7 天和 14 天。[周期实现](../../backend/app/finance/schedule.py) · [测试](../../backend/tests/test_schedule.py)

列表显示每笔支出的下一次到期日；周期性支出还显示折算到每月的金额，算法是金额 × 每年次数 ÷ 12。每两周 $500 约等于每月 $1,083，而不是 $1,000。标题处把这些加总，作为每月的固定开销。

| 方法和路径 | 用途 |
| --- | --- |
| `GET /api/finance/expenses` | 列出当前用户的手动支出，含 `monthly_equivalent_cents` 和 `next_date` |
| `POST /api/finance/expenses` | 新增一笔支出。和第一次上传 PDF 一样，第一笔会创建访客会话 |
| `PUT /api/finance/expenses/{id}` | 修改一笔支出 |
| `DELETE /api/finance/expenses/{id}` | 删除一笔支出 |

支出保存在 `manual_expenses` 表中，由第 2 号数据库迁移创建。[实现](../../backend/app/finance/expenses.py) · [测试](../../backend/tests/test_manual_expenses.py)

## 月度花销

`GET /api/finance/monthly-summary?start=YYYY-MM&end=YYYY-MM` 按自然月和币种各返回一条记录。两个参数都可省略，包含边界月份。[实现](../../backend/app/finance/monthly_summary.py)

- 信用卡交易按交易日期所在月份统计，而不是按账单周期，所以跨两个月的账单会分别计入两个月。
- 手动支出从第一次付款到今天，每个到期日计一次。未来的付款暂不计入花销。如果手动支出的分类已被删除，计入 Others。

每个月返回：

- `card_spending_cents`：信用卡消费减去退款；
- `manual_spending_cents`：当月到期的手动支出；
- `spending_cents`：两者之和，`categories` 中按分类 ID 给出小计，并分成 `card_categories` 和 `manual_categories`；
- `fees_cents`：信用卡手续费和利息；
- `payments_cents`：信用卡还款，以正数表示。还款不算花销；
- `transaction_count`：信用卡交易笔数加手动付款次数。

如果两份不同账单里有日期、描述、金额和类型都相同的信用卡交易（例如账单周期重叠，或同一 PDF 上传了两次），只计一次，并计入 `duplicate_transactions`。同一份账单内的重复交易保留。没有日期的信用卡交易不计入，数量记在 `undated_transactions`。

Summary 顶部的筛选可以只看最近 3、6 或 12 个月（或全部），只看一种来源（信用卡或手动支出），只看一个分类。筛选在浏览器里按分来源的分类小计计算；**Clear filters** 恢复默认。按来源或分类筛选时，每月合计只算符合条件的花销，手续费利息仍是所显示月份里全部的信用卡手续费。[spendingFilter.ts](../../frontend/src/features/finance/spendingFilter.ts)

页面用卡片显示最近一个月、月均花销和手续费利息。堆叠柱状图按月显示信用卡和手动支出；点击柱子或月份按钮，会用环形图显示该月各分类的占比和金额，以及信用卡和手动支出各自的合计。图表使用 [Recharts](https://recharts.org/)，代码在 [SpendingCharts.tsx](../../frontend/src/features/finance/SpendingCharts.tsx)。接口返回普通 JSON，之后的 AI 查询可以把它们当作工具调用。[月度汇总测试](../../backend/tests/test_monthly_summary.py)
