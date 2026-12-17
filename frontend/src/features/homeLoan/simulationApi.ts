import { parseAmount } from '@/features/finance/expenseApi'
import { apiErrorMessage } from '@/lib/apiErrors'

export type LoanTerms = {
  annual_rate_percent: number
  monthly_repayment_cents: number
  monthly_income_cents: number
  monthly_spending_cents: number | null
}

export type ProjectionPoint = { month: string; loan_cents: number; offset_cents: number }

export type Simulation = {
  points: ProjectionPoint[]
  covered_month: string | null
  paid_off_month: string | null
  offset_empty_month: string | null
  total_interest_cents: number
  interest_without_offset_cents: number
  loan_cents: number
  offset_cents: number
  monthly_spending_cents: number
  spending_months: number
}

/** What the form holds, as typed: a blank spending means the average of recent months. */
export type TermsForm = { rate: string; repayment: string; income: string; spending: string }

export const emptyTerms: TermsForm = { rate: '', repayment: '', income: '', spending: '' }

const storageKey = 'myprivateai.homeLoanTerms'

const parseZeroOrMore = (value: string) => (value.trim().replace(/[$,\s]/g, '').match(/^0+(\.0{1,2})?$/) ? 0 : parseAmount(value))

/** Turn the typed form into terms for the API, or an error message for the first field that is not valid. */
export function parseTerms(form: TermsForm): LoanTerms | string {
  const rate = Number(form.rate.trim().replace(/%$/, ''))
  if (!form.rate.trim() || !Number.isFinite(rate) || rate <= 0 || rate > 30) return 'Enter an interest rate between 0 and 30, such as 6.1.'
  const repayment = parseAmount(form.repayment)
  if (repayment === null) return 'Enter the monthly repayment, such as 3800.'
  const income = parseZeroOrMore(form.income)
  if (income === null) return 'Enter the monthly take-home pay, or 0.'
  const spending = form.spending.trim() ? parseZeroOrMore(form.spending) : null
  if (form.spending.trim() && spending === null) return 'Enter monthly spending, or leave it blank to use your average.'
  return { annual_rate_percent: rate, monthly_repayment_cents: repayment, monthly_income_cents: income, monthly_spending_cents: spending }
}

export function loadTerms(): TermsForm {
  try {
    return { ...emptyTerms, ...JSON.parse(window.localStorage.getItem(storageKey) ?? '{}') as Partial<TermsForm> }
  } catch {
    return emptyTerms
  }
}

export function saveTerms(form: TermsForm) {
  window.localStorage.setItem(storageKey, JSON.stringify(form))
}

export async function simulateHomeLoan(terms: LoanTerms): Promise<Simulation> {
  const response = await fetch('/api/finance/home-loan/simulation', {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(terms),
  })
  if (!response.ok) throw new Error(await apiErrorMessage(response, 'Could not run the simulation.'))
  return response.json() as Promise<Simulation>
}
