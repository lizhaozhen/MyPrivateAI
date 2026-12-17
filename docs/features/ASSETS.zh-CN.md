# 净资产和房贷

[English](ASSETS.md)

**Net worth** 页面（`/net-worth`）记录家里拥有的和欠下的，并显示净资产随时间的变化。目前所有余额都要手动录入，信用卡欠款也一样，还不会从已上传的账单里自动读取。

## 账户和余额

每个账户有名称、方向（资产或负债）和类型。方向在创建时确定，之后不能改；类型可以改，但只能在同一方向内选。

| 方向 | 类型 |
| --- | --- |
| 资产 | 现金和储蓄、offset 账户、养老金（superannuation）、房产、投资、车辆、其他 |
| 负债 | 房贷、信用卡、车贷、个人贷款、其他 |

创建账户时要填期初余额和日期。**Update** 记录一笔新余额。每笔余额都按日期保留，形成账户的历史；同一天再记一次会覆盖原来那笔。**History** 按从新到旧列出记录，记错的可以删掉。账户至少保留一笔余额，想删掉最后一笔就直接删除账户。

金额都是正数：资产写价值，负债写还欠的金额。允许填 0，比如已经还清的贷款。日期范围从 2000 年到今天。金额都按 AUD 记。[实现](../../backend/app/finance/accounts.py) · [余额](../../backend/app/finance/balances.py)

## 净资产

净资产 = 各项资产最新余额之和 − 各项负债最新余额之和。趋势图显示从最早一笔余额所在的月份到当前月份，每个月末的资产、负债和净资产。计算某个月末时，每个账户取当天或之前最近的一笔余额；在第一笔余额之前按 0 计。当前月份按今天计算。至少有两个月的数据时才显示图表。[实现](../../backend/app/finance/net_worth.py) · [测试](../../backend/tests/test_net_worth.py)

## API

| 方法和路径 | 用途 |
| --- | --- |
| `GET /api/finance/accounts` | 列出账户，带最新余额和完整历史 |
| `POST /api/finance/accounts` | 新增账户和期初余额。和第一笔手动支出一样，第一次新增会创建访客会话 |
| `PUT /api/finance/accounts/{id}` | 修改账户名称或类型 |
| `DELETE /api/finance/accounts/{id}` | 删除账户及其所有余额 |
| `POST /api/finance/accounts/{id}/balances` | 记录一笔余额，同一天已有的会被覆盖 |
| `DELETE /api/finance/accounts/{id}/balances/{YYYY-MM-DD}` | 删除一笔余额；如果是最后一笔，返回 409 |
| `GET /api/finance/net-worth` | 当前合计和每月月末数值 |
| `POST /api/finance/home-loan/simulation` | 推算房贷和 offset 直到还清。没有房贷时返回 422 |

第 4 号数据库迁移新增了 `net_worth_accounts` 和 `account_balances` 两张表。

## 房贷

**Home loan** 页面（`/home-loan`）读取同样的账户。它把所有类型为 Mortgage 的负债和所有类型为 Offset account 的资产分别加总，显示房贷余额、offset，以及扣掉 offset 后还欠多少（最低为 0）。有两个日期的余额后会显示三者随时间变化的图：每个日期上，每个账户取当天或之前最近的一笔余额，第一笔之前按 0 计。页面还列出这些账户和最后更新日期。余额仍在 Net worth 页面录入。[homeLoan.ts](../../frontend/src/features/homeLoan/homeLoan.ts) · [测试](../../frontend/src/features/homeLoan/homeLoan.test.ts)

### 还款模拟

同一页面上的 **Payoff simulation** 卡片按月推算房贷，直到还清。需要输入年利率、每月还款额和每月到手收入。每月花销可以不填：不填时，取 Spending 页面上最近 6 个有花销的完整月份的平均值（信用卡加手动支出）。页面会在当前浏览器里记住这些输入。

模拟从当前月份最新的房贷和 offset 余额开始。每个月：

1. 利息 = 房贷余额减去 offset（最低为 0），乘以年利率的十二分之一。
2. 还款先付利息，再还本金。最后一笔只还剩下的部分。
3. 收入进入 offset，花销和还款从 offset 里出。offset 不会低于 0；如果会低于 0，页面会提示 offset 在哪个月用完。

结果显示 offset 第一次覆盖房贷的月份、最后一笔还款还清房贷的月份，以及和同样的还款但没有 offset 相比，offset 省下多少利息。图表显示推算的房贷和 offset 余额。推算最长 50 年，所以还款额低于利息时房贷永远还不清。利率、收入和花销都按输入保持不变：不考虑通胀、利率变化或按日计息。运行模拟不会修改任何数据。[模拟](../../backend/app/finance/loan_simulation.py) · [从你的数据取输入](../../backend/app/finance/home_loan.py) · [测试](../../backend/tests/test_loan_simulation.py) · [页面](../../frontend/src/features/homeLoan/LoanSimulator.tsx)

## 暂未支持

- 从已上传的账单读取信用卡欠款。
- Assistant 工具，比如回答“我的净资产是多少”，或在聊天里记录余额。
- 在服务器上保存房贷的利率和还款额，以及从 Assistant 运行模拟。
