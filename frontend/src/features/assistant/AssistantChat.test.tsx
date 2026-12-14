import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'

import { AssistantChat } from './AssistantChat'

vi.mock('next/link', () => ({ default: ({ href, children }: { href: string; children: React.ReactNode }) => <a href={href}>{children}</a> }))

const action = {
  id: 'a1', tool: 'add_manual_expense', status: 'pending', result: null,
  arguments: { name: 'Haircut', amount_cents: 3500, category: 'others', frequency: 'once', start_date: '2026-12-13', end_date: null },
}

function reply(body: unknown, status = 200) {
  return Promise.resolve(new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } }))
}

afterEach(() => vi.unstubAllGlobals())

test('sends the conversation and confirms a proposed expense from its card', async () => {
  const fetch = vi.fn()
    .mockReturnValueOnce(reply({ reply: 'Ready to confirm.', citations: [], actions: [action] }))
    .mockReturnValueOnce(reply({ ...action, status: 'confirmed', result: { id: 'e1' } }))
  vi.stubGlobal('fetch', fetch)
  render(<AssistantChat categories={{ others: 'Others' }} />)

  fireEvent.change(screen.getByLabelText('Message'), { target: { value: 'Haircut 35 yesterday' } })
  fireEvent.click(screen.getByRole('button', { name: 'Send' }))
  const card = await screen.findByRole('article', { name: 'Proposed change' })
  expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual({ messages: [{ role: 'user', content: 'Haircut 35 yesterday' }] })
  expect(within(card).getByText('AUD 35.00')).toBeTruthy()
  expect(within(card).getByText('Others')).toBeTruthy()

  fireEvent.click(within(card).getByRole('button', { name: 'Confirm' }))
  await waitFor(() => expect(within(card).getByText('Saved')).toBeTruthy())
  expect(fetch.mock.calls[1][0]).toBe('/api/assistant/actions/a1/confirm')
  expect(within(card).queryByRole('button', { name: 'Confirm' })).toBeNull()
})

test('a suggestion starts the conversation and errors are shown', async () => {
  vi.stubGlobal('fetch', vi.fn().mockReturnValue(reply({ detail: 'Set MYPRIVATEAI_LLM_API_KEY to enable OpenAI.' }, 503)))
  render(<AssistantChat categories={{}} />)
  fireEvent.click(screen.getByRole('button', { name: /How much did I spend last month/ }))
  expect((await screen.findByRole('alert')).textContent).toContain('MYPRIVATEAI_LLM_API_KEY')
  expect(screen.getByText('How much did I spend last month?')).toBeTruthy()
})

test('later messages tell the model what happened to earlier cards', async () => {
  const fetch = vi.fn()
    .mockReturnValueOnce(reply({ reply: 'Check the card.', citations: [], actions: [action] }))
    .mockReturnValueOnce(reply({ ...action, status: 'cancelled' }))
    .mockReturnValueOnce(reply({ reply: 'Nothing was saved.', citations: [], actions: [] }))
  vi.stubGlobal('fetch', fetch)
  render(<AssistantChat categories={{ others: 'Others' }} />)
  fireEvent.change(screen.getByLabelText('Message'), { target: { value: 'Haircut 35' } })
  fireEvent.click(screen.getByRole('button', { name: 'Send' }))
  fireEvent.click(await screen.findByRole('button', { name: 'Cancel' }))
  await screen.findByText('Cancelled')
  fireEvent.change(screen.getByLabelText('Message'), { target: { value: 'Was it saved?' } })
  fireEvent.click(screen.getByRole('button', { name: 'Send' }))
  await screen.findByText('Nothing was saved.')
  const { messages } = JSON.parse(fetch.mock.calls[2][1].body)
  expect(messages[1]).toEqual({ role: 'assistant', content: 'Check the card.\n[add_manual_expense card: cancelled]' })
})
