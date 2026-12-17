export const sectionPaths = {
  overview: '/',
  spending: '/spending',
  cards: '/spending/credit-cards',
  manual: '/spending/manual',
  categories: '/spending/categories',
  homeLoan: '/home-loan',
  netWorth: '/net-worth',
  assistant: '/assistant',
  documents: '/documents',
} as const

export type SectionId = keyof typeof sectionPaths

export function sectionForPath(pathname: string): SectionId {
  return (Object.keys(sectionPaths) as SectionId[])
    .find((section) => sectionPaths[section] === pathname) ?? 'overview'
}
