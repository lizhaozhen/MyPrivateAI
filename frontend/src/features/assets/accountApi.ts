import { apiErrorMessage } from '@/lib/apiErrors'

export type Side = 'asset' | 'liability'

export const kindLabels: Record<Side, Record<string, string>> = {
  asset: {
    cash: 'Cash & savings', offset: 'Offset account', superannuation: 'Superannuation', property: 'Property',
    investment: 'Investments', vehicle: 'Vehicle', other: 'Other asset',
  },
  liability: {
    mortgage: 'Mortgage', credit_card: 'Credit card', car_loan: 'Car loan', personal_loan: 'Personal loan', other: 'Other debt',
  },
}

export type Balance = { as_of: string; amount_cents: number }

export type Account = {
  id: string
  name: string
  side: Side
  kind: string
  currency: string
  balance_cents: number
  as_of: string
  history: Balance[]
}

export type NetWorthPoint = { month: string; assets_cents: number; liabilities_cents: number; net_worth_cents: number }

export type NetWorth = {
  currency: string
  assets_cents: number
  liabilities_cents: number
  net_worth_cents: number
  months: NetWorthPoint[]
}

export type NewAccount = { name: string; side: Side; kind: string; balance: Balance }

const accountsPath = '/api/finance/accounts'

async function send<T>(url: string, method: string, body: unknown, failure: string): Promise<T> {
  const response = await fetch(url, {
    method, headers: { 'Content-Type': 'application/json' }, body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!response.ok) throw new Error(await apiErrorMessage(response, failure))
  return (response.status === 204 ? undefined : response.json()) as Promise<T>
}

export const createAccount = (account: NewAccount) =>
  send<Account>(accountsPath, 'POST', account, 'Could not add the account.')

export const renameAccount = (id: string, change: { name: string; kind: string }) =>
  send<Account>(`${accountsPath}/${id}`, 'PUT', change, 'Could not save the account.')

export const deleteAccount = (id: string) =>
  send<void>(`${accountsPath}/${id}`, 'DELETE', undefined, 'Could not delete the account.')

export const recordBalance = (id: string, balance: Balance) =>
  send<Account>(`${accountsPath}/${id}/balances`, 'POST', balance, 'Could not save the balance.')

export const deleteBalance = (id: string, asOf: string) =>
  send<Account>(`${accountsPath}/${id}/balances/${asOf}`, 'DELETE', undefined, 'Could not delete the balance.')

/** A whole-dollar amount with thousands separators, such as $1,250,000. */
export function dollars(cents: number) {
  return new Intl.NumberFormat('en-AU', { style: 'currency', currency: 'AUD', maximumFractionDigits: 0 }).format(cents / 100)
}

/** Today's date as YYYY-MM-DD in the browser's time zone. */
export function today() {
  const now = new Date()
  return new Date(now.getTime() - now.getTimezoneOffset() * 60_000).toISOString().slice(0, 10)
}

/** Parse a dollar amount such as "1,200.50" into cents; zero is allowed, so a paid-off loan can be recorded. */
export function parseBalance(value: string): number | null {
  const cleaned = value.replace(/[$,\s]/g, '')
  if (!/^\d+(\.\d{1,2})?$/.test(cleaned)) return null
  return Math.round(Number(cleaned) * 100)
}
