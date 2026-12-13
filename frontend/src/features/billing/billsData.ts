import type { SavedStatement } from '@/features/documents/documentAnalysis'
import type { CategorySettings } from './transactionCategories'

export type TransactionView = 'time' | 'category'

export type BillsData = { statements: SavedStatement[]; settings: CategorySettings }
