import { apiErrorMessage } from '@/lib/apiErrors'
import type { Citation } from '@/features/workspace/workspace'

export type ChatRole = 'user' | 'assistant'

export type ActionStatus = 'pending' | 'running' | 'confirmed' | 'cancelled'

/** A change the assistant proposed. It runs only when the user confirms its card. */
export type AssistantAction = {
  id: string
  tool: string
  status: ActionStatus
  arguments: Record<string, unknown>
  result: Record<string, unknown> | null
}

export type AssistantReply = { reply: string; citations: Citation[]; actions: AssistantAction[] }

export type ChatTurn = { role: ChatRole; content: string; citations?: Citation[]; actions?: AssistantAction[] }

async function postJSON<T>(url: string, body?: unknown): Promise<T> {
  const response = await fetch(url, {
    method: 'POST',
    headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!response.ok) throw new Error(await apiErrorMessage(response, 'The assistant could not answer. Try again.'))
  return response.json() as Promise<T>
}

/** What happened to each card, so the model knows whether a proposal was saved or cancelled. */
function withActionNotes({ role, content, actions = [] }: ChatTurn) {
  const notes = actions.map((action) => `[${action.tool} card: ${action.status}]`)
  return { role, content: [content, ...notes].join('\n') }
}

/** Send the whole conversation; the server keeps no history between messages. */
export function sendConversation(turns: ChatTurn[]) {
  const messages = turns.map(withActionNotes)
  return postJSON<AssistantReply>('/api/assistant/messages', { messages })
}

export function decideAction(id: string, decision: 'confirm' | 'cancel') {
  return postJSON<AssistantAction>(`/api/assistant/actions/${id}/${decision}`)
}
