# Assistant：会调用工具的聊天

[English](ASSISTANT.md)

**Assistant** 页面是一个聊天界面。模型通过调用工具来回答：读取用户的数据，或者提议一项修改。所有写入都要用户在卡片上确认后才会执行。[Assistant 页面](../../frontend/src/features/assistant/AssistantChat.tsx) · [后端代码](../../backend/app/assistant)

## 一条消息怎么得到回复

1. 浏览器把整段对话（每条消息的 `role` 和 `content`）发到 `POST /api/assistant/messages`。服务器不保存聊天记录，刷新页面就清空。每条助手消息还会附上它的卡片后来的状态，例如 `[add_manual_expense card: cancelled]`，这样模型知道提议是否已经保存。
2. [对话循环](../../backend/app/assistant/agent.py)把对话、今天的日期和工具列表发给模型。模型调用工具时，循环执行工具并把结果交回模型，直到模型用文字回复，最多 6 轮。
3. 回复包含文字、文档引用，以及提议的操作。

模型调用统一走 [`chat_with_tools`](../../backend/app/providers/tool_chat.py)，它把中立的消息格式转换成 OpenAI Responses API 的 function calling，或 Ollama `/api/chat` 的 tools。本地 Ollama 模型需要支持工具调用，例如 Qwen 2.5 或 Llama 3.1。

## 工具

| 工具 | 类型 | 作用 |
| --- | --- | --- |
| `search_documents` | 只读 | 搜索已索引的 PDF，给段落编号，回复里用 [1]、[2] 引用。 |
| `list_manual_expenses` | 只读 | 列出手动支出，包括周期、下次到期日和折算到每月的金额。 |
| `get_monthly_summary` | 只读 | 信用卡和手动支出的月度合计和分类明细，可以指定起止月份。 |
| `add_manual_expense` | 写入 | 提议一笔手动支出，用户确认后才保存。 |

每个工具是一个 [`Tool`](../../backend/app/assistant/tools.py)：名称、给模型看的说明、参数的 Pydantic 模型、类型和执行函数。参数格式由 Pydantic 模型生成，模型传来的参数也用同一个 Pydantic 模型校验。校验失败时错误会交回模型，让它修正或者追问用户。`category` 参数列出的是用户自己的分类。用户身份只从会话里取，不会作为工具参数。要增加能力，写一个工具并加进 [`registry.TOOLS`](../../backend/app/assistant/registry.py)。模型靠说明来选工具，所以说明里要写清楚它能回答哪些问题；改完后运行 [Assistant 评估](../ai/ASSISTANT_EVALUATION.zh-CN.md)。每次调用都会记录工具名和结果（`ok`、`invalid` 或 `failed`），但从不记录参数。

## 确认修改

写入工具不会直接改数据。它把规范化后的参数存进 `assistant_actions`，返回给页面，页面显示一张带 **Confirm** 和 **Cancel** 按钮的卡片。[待确认操作](../../backend/app/assistant/actions.py)

| 接口 | 作用 |
| --- | --- |
| `POST /api/assistant/actions/{id}/confirm` | 用保存的参数执行工具的 `execute`，返回保存后的记录。 |
| `POST /api/assistant/actions/{id}/cancel` | 取消待确认的操作。 |

确认时只使用卡片上显示的、已保存的参数，不会让模型重新生成。执行前状态先从 `pending` 改成 `running`，所以连点两次也不会保存两次；执行失败会退回 `pending`。操作只属于一个用户，一小时后过期，已处理过的再操作返回 409。这张表同时记录了 Assistant 改过什么。

## 测试

[Assistant 测试](../../backend/tests/test_assistant.py)用按脚本回复的假模型，检查确认、取消、用户隔离、参数错误和轮数上限。[模型接口测试](../../backend/tests/test_tool_chat.py)检查两种请求格式。[端到端测试](../../e2e/tests/assistant.spec.ts)使用假模型：提到理发（haircut）时，它会调用 `add_manual_expense`。

## 以后

保存对话记录、流式回复、更多工具（修改或删除支出、改分类、贷款计算），以及在每个页面都能打开的聊天面板。
