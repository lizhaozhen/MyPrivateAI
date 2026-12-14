export const sectionPaths = {
  overview: '/',
  assistant: '/assistant',
  documents: '/documents',
  billing: '/credit-cards',
  finance: '/finance',
  assets: '/assets',
} as const

export const billsCategoriesPath = `${sectionPaths.billing}/categories`

export type SectionId = keyof typeof sectionPaths

export function sectionForPath(pathname: string): SectionId {
  if (pathname === billsCategoriesPath) return 'billing'
  return (Object.keys(sectionPaths) as SectionId[])
    .find((section) => sectionPaths[section] === pathname) ?? 'overview'
}
