import type { SavedStatement } from './documentAnalysis'
import type { CategorySettings } from './transactionCategories'

export type TransactionView = 'time' | 'category'

export type BillsData = { statements: SavedStatement[]; settings: CategorySettings }
