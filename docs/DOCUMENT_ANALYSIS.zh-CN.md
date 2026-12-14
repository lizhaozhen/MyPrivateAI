# PDF 分析与信用卡账单

[English](DOCUMENT_ANALYSIS.md)

## 已实现的流程

| 步骤 | 接口与代码 | 当前行为 |
| --- | --- | --- |
| 上传 | [Documents 路由](../backend/app/api/routes/documents.py) · [PDF 存储](../backend/app/documents/service.py) | 网页的 Choose PDF 调用 `POST /api/documents/analyze`。后端验证 PDF，保存原文件和文档记录，并提取带页码的文字。 |
| 再分析 | [分析入口](../backend/app/billing/upload.py) | 已上传的文件点 Analyse，调用 `POST /api/documents/{document_id}/analyze`，读取原 PDF。 |
| 文件分类与字段提取 | [分析与对账](../backend/app/billing/extraction.py) · [模型调用](../backend/app/providers/openai_api.py) | 用配置的聊天模型看前两页，判断是信用卡账单、普通账单、简历、身份证明等哪种文件。信用卡账单、账单和发票会继续逐页提取明细。 |
| 校验与保存 | [分析与对账](../backend/app/billing/extraction.py) · [账单存储](../backend/app/billing/store.py) | 后端校验模型输出格式，核对每笔摘录是否出现在原页。有期初和期末余额时，计算「期末余额 −（期初余额＋交易净额）」。识别出的信用卡账单自动保存为待核对草稿，同一文档再次分析会更新原记录。 |
| 展示 | [Documents 预览](../frontend/src/features/documents/DocumentAnalysisPreview.tsx) · [Credit Cards 看板](../frontend/src/features/billing/BillingDashboard.tsx) | Documents 显示本次分析，Credit Cards 通过 `GET /api/bills/statements` 加载已保存的信用卡账单，展示余额、到期日、消费分类汇总和明细。 |

默认 Docker 存储下，PDF 放在 `/data/documents/<document_id>.pdf`，文件类型和索引状态保存在 `/data/myprivateai.sqlite3`，信用卡账单草稿和交易分别存在同一个 SQLite 文件的 `credit_card_statements` 和 `credit_card_transactions` 表。配置 Azure 存储后，Blob Storage 保存 PDF，PostgreSQL 保存相同的账单和交易表。已有的旧文件 `/data/finance/statements/<document_id>.json` 保留到对应文档被删除为止。删除文档时，账单和交易记录由数据库级联删除。分析失败时，已保存的 PDF 仍在 Documents，界面显示失败原因。当前支持带可选中文字的 PDF，扫描件需要另外接入 OCR。使用 OpenAI 时，分析接口将相关页面的提取文字发送给配置的模型。 [后端配置](AZURE_BACKEND.zh-CN.md)

现有[接口测试](../backend/tests/test_document_analysis.py)使用虚构 PDF 和模拟模型响应，覆盖分析、原文匹配、对账差额、文件类型持久化、Credit Cards 落盘与读回，以及重复分析更新同一份记录。对账差额为零只说明总额吻合，逐笔准确性仍需和 PDF 核对。

模型返回的 JSON 未通过格式校验时，分析会重试一次。OpenAI 明确报告达到输出上限时，客户端会提高上限并重试一次。交易提取仍失败时，Documents 显示对应页码，校验日志记录页码和错误类型。

## 消费分类

[分类配置](../backend/app/billing/transaction_categories.json)定义八个分类及其适用范围。后端逐页提取交易时，把分类清单一并发给配置的 AI。AI 为消费和退款返回 `category`；缺失或无效分类由后端归为 Others。还款、手续费、利息和其他非消费交易保留原交易类型。

| 分类 | 示例 |
| --- | --- |
| 交通与车辆 | 公交、打车、车用燃油、过路费、停车、车辆注册和车险 |
| 公用事业 | 电费、水费、家庭燃气、网费和电话费 |
| 儿童活动与教育 | 学费、补习、托育、音乐课、游泳课和其他课外活动 |
| 买菜与日常食品 | 超市、蔬菜水果和在家用的食品 |
| 外食 | 餐厅、咖啡店、外卖 |
| 健康 | 药品、门诊、牙科和健康保险 |
| 购物 | 衣服、电子产品和能明确识别的日用零售商品 |
| 其他 | 无法辨认用途或不属于上述分类的消费 |

新分析的分类与交易一起写入配置的数据库。Credit Cards 用一张表显示日期、描述、分类和金额。**By category** 在同一张表里加分组标题，每组末尾显示 Total。小计按该组交易的有符号整数分加总，退款冲减对应小计。**By time** 按日期倒序。切换视图时，`/credit-cards` 的 URL 会记录视图和选中的账单，刷新后会恢复两者。独立的 Purchases by category 概览统计消费。退款和还款也显示在交易明细里。读取旧账单时会将已有分类合并到新分类，缺少分类的旧交易用本地规则补算。想让 AI 重新判断已有账单，可以在 Documents 对原文件点 **Analyse**。

[分类测试](../backend/tests/test_transaction_categories.py)验证 AI 收到分类清单、返回类别的校验、旧账单文件保留，以及分类前后的金额和对账差额一致。

### 手动修改分类

Credit Cards 的交易明细在 **By time** 和 **By category** 都可用下拉框修改消费或退款的分类。保存后会立即更新分组和相关小计。金额、日期和原始描述保持只读。交易类型和 PDF 原页摘录仍可在 Documents 预览查看。后端通过 `PATCH /api/bills/statements/{document_id}/transactions/{index}/category` 保存分类，并校验原交易身份，避免对已变更的账单改错行。每笔手动分类写入交易记录。重分析时，如果原交易和新交易能唯一匹配，会保留手动分类。此修改仅应用于当前交易。

### 分类管理和描述规则

Credit Cards 用固定响应式布局显示账单摘要、消费分类小计和交易明细。点 **Manage categories** 会打开独立页面 `/credit-cards/categories`，点 **Back to statements** 返回。初始分类来自后端默认 JSON，用户保存过的分类清单和描述规则存入 `billing_categories` 表。分类使用固定 ID，改名不会改变 ID。可新增、改名或删除分类，Others 作为兜底分类保留。删除分类后，仍在该分类下且未移走的交易显示为 Others。

把描述拖到另一分类，或用描述旁的下拉框选择目标，再点 **Apply changes**。一次操作会更新所有已保存账单里描述相同的消费和退款，包括之前的单笔分类。匹配忽略大小写和多余空格。以前被分到不同类别的同一描述会出现在 **Mixed categories**，等用户决定是否统一。之后的新账单仍使用 AI 提取和建议分类，AI 收到用户当前的分类清单，匹配的描述规则会覆盖 AI 建议。批量应用后再单独编辑某笔交易，新的单笔分类保留。

`GET /api/bills/categories` 读取当前设置，`PUT /api/bills/categories` 提交分类清单和待移动的描述。批量结果由持久化规则在读取或分析时计算，交易记录中的金额和原始描述不受影响。[分类管理测试](../backend/tests/test_category_manager.py)覆盖旧账单、新账单、单笔例外、删除回退和并发修改冲突。

## 月度花销

**Finance** 页面读取 `GET /api/bills/monthly-summary`（[实现](../backend/app/billing/monthly_summary.py)）。后端读取已保存账单并应用当前分类规则，按交易日期所在月份汇总，而不是按账单周期，所以跨两个月的账单会分别计入两个月。每个月份和币种返回：

- `spending_cents`：消费减去退款，并按分类 ID 给出小计；
- `fees_cents`：手续费和利息；
- `payments_cents`：信用卡还款，以正数表示。还款不算花销。

如果两份不同账单里有日期、描述、金额和类型都相同的交易（例如账单周期重叠，或同一 PDF 上传了两次），只计一次，并计入 `duplicate_transactions`。同一份账单内的重复交易保留。没有日期的交易不计入，数量记在 `undated_transactions`。页面显示最近一个月、月均花销和每个月的分类明细。接口返回普通 JSON，之后的 AI 查询可以把它当作工具调用。[测试](../backend/tests/test_monthly_summary.py)
