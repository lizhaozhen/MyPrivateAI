export const sectionPaths = {
  overview: '/',
  documents: '/documents',
  billing: '/bills',
  finance: '/finance',
  jobs: '/jobs',
  tasks: '/tasks',
} as const

export type SectionId = keyof typeof sectionPaths

export function sectionForPath(pathname: string): SectionId {
  return (Object.keys(sectionPaths) as SectionId[])
    .find((section) => sectionPaths[section] === pathname) ?? 'overview'
}
