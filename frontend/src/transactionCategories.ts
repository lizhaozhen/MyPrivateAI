export const categoryLabels: Record<string, string> = {
  transport: 'Transport & Vehicles',
  utilities: 'Utilities',
  education: 'Kids Activities & Education',
  groceries: 'Groceries',
  eating_out: 'Eating Out',
  health: 'Health',
  shopping: 'Shopping',
  others: 'Others',
}

export type TransactionCategory = string

export type CategoryNames = Record<string, string>
export type CategorySettings = {
  revision: number
  categories: CategoryNames
  rules: Record<string, { category: string; revision: number }>
}
