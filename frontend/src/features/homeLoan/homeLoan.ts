import type { Account } from '@/features/assets/accountApi'

export type LoanPoint = { as_of: string; loan_cents: number; offset_cents: number; net_cents: number }

export type HomeLoan = {
  loans: Account[]
  offsets: Account[]
  loan_cents: number
  offset_cents: number
  /** What is still owed once the offset balance is taken off, never below zero. */
  net_cents: number
  history: LoanPoint[]
}

const sum = (accounts: Account[]) => accounts.reduce((total, account) => total + account.balance_cents, 0)

/** An account's balance on a day: its latest recorded balance on or before that day, or zero before the first one. */
function balanceOn(account: Account, day: string) {
  return account.history
    .filter((balance) => balance.as_of <= day)
    .reduce((latest, balance) => (!latest || balance.as_of > latest.as_of ? balance : latest), null as Account['history'][number] | null)
    ?.amount_cents ?? 0
}

function history(loans: Account[], offsets: Account[]): LoanPoint[] {
  const days = [...new Set([...loans, ...offsets].flatMap((account) => account.history.map((balance) => balance.as_of)))].sort()
  return days.map((day) => {
    const loan = loans.reduce((total, account) => total + balanceOn(account, day), 0)
    const offset = offsets.reduce((total, account) => total + balanceOn(account, day), 0)
    return { as_of: day, loan_cents: loan, offset_cents: offset, net_cents: Math.max(0, loan - offset) }
  })
}

/** Mortgage and offset accounts from Net worth, with their combined balances over time. */
export function homeLoanFrom(accounts: Account[]): HomeLoan {
  const loans = accounts.filter((account) => account.side === 'liability' && account.kind === 'mortgage')
  const offsets = accounts.filter((account) => account.side === 'asset' && account.kind === 'offset')
  const loan = sum(loans)
  const offset = sum(offsets)
  return {
    loans, offsets, loan_cents: loan, offset_cents: offset,
    net_cents: Math.max(0, loan - offset), history: history(loans, offsets),
  }
}
