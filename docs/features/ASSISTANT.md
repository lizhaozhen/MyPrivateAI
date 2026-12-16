# Assistant: chat that uses tools

[简体中文](ASSISTANT.zh-CN.md)

The **Assistant** page is a chat. The model answers by calling tools that read the user's data or propose a change. Nothing is written until the user confirms it on a card. [Assistant page](../../frontend/src/features/assistant/AssistantChat.tsx) · [Backend package](../../backend/app/assistant)

## How a message is answered

1. The browser sends the whole conversation (`role` and `content` of each message) to `POST /api/assistant/messages`. The server keeps no chat history; it resets when the page is reloaded. Each assistant message also carries a note on what happened to its cards, such as `[add_manual_expense card: cancelled]`, so the model knows whether a proposal was saved.
2. [The loop](../../backend/app/assistant/agent.py) sends the conversation, today's date and the tool list to the model. When the model calls tools, the loop runs them and sends back their results. It repeats until the model replies in text, for at most 6 rounds.
3. The reply carries the text, any document citations and any proposed actions.

Model calls go through [`chat_with_tools`](../../backend/app/providers/tool_chat.py), which turns one neutral message shape into OpenAI Responses API function calls or Ollama `/api/chat` tools. A local Ollama model must support tool calling, for example Qwen 2.5 or Llama 3.1.

## Tools

| Tool | Kind | What it does |
| --- | --- | --- |
| `search_documents` | Read | Searches indexed PDFs and numbers the passages so the reply can cite them as [1], [2]. |
| `list_manual_expenses` | Read | Lists manual expenses with schedules, next due dates and monthly equivalents. |
| `get_monthly_summary` | Read | Monthly totals from cards and manual expenses, by category, optionally between two months. |
| `add_manual_expense` | Write | Proposes a manual expense. It is saved only after the user confirms. |

A tool is a [`Tool`](../../backend/app/assistant/tools.py): a name, a description for the model, a Pydantic model for its arguments, its kind and the function that runs it. The argument schema is generated from the Pydantic model, and the same model validates what the model sends. When validation fails, the error goes back to the model so it can fix the call or ask the user. The `category` argument lists the user's own categories. The customer always comes from the session, never from tool arguments. To add a capability, write a tool and add it to [`registry.TOOLS`](../../backend/app/assistant/registry.py). The description is how the model picks a tool, so name the questions it answers; then run the [assistant evaluation](../ai/ASSISTANT_EVALUATION.md). Each call logs the tool name and its outcome (`ok`, `invalid` or `failed`), never the arguments.

## Confirming changes

A write tool does not change data. It stores a proposed action in `assistant_actions` with the normalised arguments and returns it to the page, which shows a card with **Confirm** and **Cancel**. [Actions](../../backend/app/assistant/actions.py)

| Endpoint | Effect |
| --- | --- |
| `POST /api/assistant/actions/{id}/confirm` | Runs the tool's `execute` with the stored arguments and returns the saved record. |
| `POST /api/assistant/actions/{id}/cancel` | Cancels a pending action. |

Confirming uses exactly the stored arguments shown on the card, never a new model reply. An action moves from `pending` to `running` before it runs, so a double click cannot save it twice; a failure returns it to `pending`. Actions belong to one customer, expire after one hour and return 409 when already handled. The table also records what the assistant changed.

## Tests

[Assistant tests](../../backend/tests/test_assistant.py) replace the model with a scripted one to check confirmation, cancellation, isolation between customers, invalid arguments and the step limit. [Provider tests](../../backend/tests/test_tool_chat.py) check both request formats. The [end-to-end test](../../e2e/tests/assistant.spec.ts) uses the fake model, which calls `add_manual_expense` when asked about a haircut.

## Later

Saved conversations, streamed replies, more tools such as editing or deleting expenses, changing categories and loan calculations, and a chat panel on every page.
