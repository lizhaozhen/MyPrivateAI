'use client'

import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from 'react'
import { Bot, Loader2, Send } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import type { CategoryNames } from '@/features/billing/transactionCategories'
import { cn } from '@/lib/utils'
import { ActionCard } from './ActionCard'
import { sendConversation, type AssistantAction, type ChatTurn } from './assistantApi'

const suggestions = [
  'I paid $35 cash for a haircut yesterday',
  'Add car insurance, $1,200 a year from 1 July',
  'How much did I spend last month?',
  'What does my latest statement say about interest?',
]

export function AssistantChat({ categories }: { categories: CategoryNames }) {
  const [turns, setTurns] = useState<ChatTurn[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const end = useRef<HTMLDivElement>(null)
  useEffect(() => {
    end.current?.scrollIntoView?.({ block: 'end' })
  }, [turns, busy])

  async function send(text: string) {
    const content = text.trim()
    if (!content || busy) return
    const next: ChatTurn[] = [...turns, { role: 'user', content }]
    setTurns(next)
    setBusy(true)
    setError('')
    try {
      const reply = await sendConversation(next)
      setTurns([...next, { role: 'assistant', content: reply.reply, citations: reply.citations, actions: reply.actions }])
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : 'The assistant could not answer. Try again.')
    } finally {
      setBusy(false)
    }
  }

  function updateAction(updated: AssistantAction) {
    setTurns((items) => items.map((turn) => ({
      ...turn, actions: turn.actions?.map((action) => action.id === updated.id ? updated : action),
    })))
  }

  return <Card className="mt-6 h-[calc(100vh-8rem)] min-h-[28rem] gap-0 overflow-hidden py-0">
    <div className="flex-1 overflow-y-auto px-5 py-5" role="log" aria-label="Conversation" aria-live="polite">
      {turns.length ? turns.map((turn, index) => <Message key={index} turn={turn} categories={categories} onAction={updateAction} />)
        : <Welcome onPick={send} />}
      {busy && <p className="flex items-center gap-2 text-sm text-muted-foreground"><Loader2 className="size-4 animate-spin" />Thinking…</p>}
      {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
      <div ref={end} />
    </div>
    <Composer busy={busy} onSend={send} />
  </Card>
}

function Welcome({ onPick }: { onPick: (text: string) => void }) {
  return <div className="mx-auto flex max-w-lg flex-col items-center py-10 text-center">
    <span className="grid size-11 place-items-center rounded-xl bg-accent text-accent-foreground"><Bot className="size-5" /></span>
    <h2 className="mt-4 text-lg font-semibold">What can I help with?</h2>
    <p className="mt-1 text-sm text-muted-foreground">Record cash or other spending, ask about your monthly totals, or ask about your indexed documents. Nothing is saved until you confirm it.</p>
    <div className="mt-6 grid w-full gap-2 sm:grid-cols-2">
      {suggestions.map((text) => <button key={text} type="button" onClick={() => onPick(text)}
        className="cursor-pointer rounded-lg border bg-background px-3 py-2.5 text-left text-sm hover:border-primary/40 hover:bg-accent/40">{text}</button>)}
    </div>
  </div>
}

function Message({ turn, categories, onAction }: {
  turn: ChatTurn; categories: CategoryNames; onAction: (action: AssistantAction) => void
}) {
  const mine = turn.role === 'user'
  return <div className={cn('mb-4 flex', mine ? 'justify-end' : 'justify-start')}>
    <div className={cn('max-w-[85%]', mine && 'rounded-2xl rounded-br-sm bg-primary px-4 py-2.5 text-primary-foreground')}>
      <p className="whitespace-pre-wrap text-sm leading-relaxed">{turn.content}</p>
      {turn.actions?.map((action) => <ActionCard key={action.id} action={action} categories={categories} onChange={onAction} />)}
      {turn.citations?.map((citation, index) => <details key={`${citation.document_id}-${index}`} className="mt-2 rounded-lg bg-muted px-3 py-2">
        <summary className="cursor-pointer text-xs font-medium text-primary">[{index + 1}] {citation.filename} · page {citation.page_number}</summary>
        <p className="mt-2 whitespace-pre-wrap text-xs leading-relaxed text-muted-foreground">{citation.excerpt}</p>
      </details>)}
    </div>
  </div>
}

function Composer({ busy, onSend }: { busy: boolean; onSend: (text: string) => Promise<void> }) {
  const [text, setText] = useState('')
  function submit(event?: FormEvent) {
    event?.preventDefault()
    if (!text.trim() || busy) return
    void onSend(text)
    setText('')
  }
  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) submit(event)
  }
  return <form onSubmit={submit} className="flex items-end gap-2 border-t bg-muted/30 p-3">
    <textarea value={text} onChange={(event) => setText(event.target.value)} onKeyDown={onKeyDown} rows={1} maxLength={4000}
      placeholder="Message the assistant…  (Enter to send, Shift+Enter for a new line)" aria-label="Message"
      className="max-h-40 min-h-10 flex-1 resize-none rounded-md border border-input bg-background px-3 py-2 text-sm shadow-xs focus-visible:border-ring focus-visible:outline-none focus-visible:ring-[3px] focus-visible:ring-ring/50" />
    <Button type="submit" disabled={busy || !text.trim()} aria-label="Send"><Send /></Button>
  </form>
}
