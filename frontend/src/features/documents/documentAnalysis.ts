import type { CategoryNames, TransactionCategory } from '@/features/billing/transactionCategories'
import type { Document, DocumentType } from '@/features/workspace/workspace'

export const documentTypeLabels: Record<DocumentType, string> = {
  resume: 'Resume',
  identity_document: 'ID document',
  credit_card_statement: 'Credit card statement',
  bank_statement: 'Bank statement',
  bill: 'Bill',
  invoice: 'Invoice',
  receipt: 'Receipt',
  insurance_document: 'Insurance document',
  other: 'Other document',
  unknown: 'Unknown type',
}

export type AnalysisDraft = {
  summary: {
    kind: DocumentType
    issuer: string | null
    currency: string | null
    period_start: string | null
    period_end: string | null
    due_date: string | null
    amount_due_cents: number | null
    minimum_payment_cents: number | null
    closing_balance_cents: number | null
  }
  transactions: {
    date: string | null
    description: string
    amount_cents: number
    kind: string
    category: TransactionCategory | null
    excerpt: string
    page_number: number
    source_matched: boolean
  }[]
  balance_difference_cents: number | null
}

export type DocumentAnalysis = {
  document: Document
  analysis: AnalysisDraft | null
  analysis_error: string | null
  category_names?: CategoryNames
}


export type SavedStatement = {
  document_id: string
  filename: string
  analysis: AnalysisDraft
}
