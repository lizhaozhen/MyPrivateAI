import { render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'

import { sectionPaths } from '@/lib/routes'
import { Overview } from './Overview'

vi.mock('next/link', () => ({ default: ({ href, children }: { href: string; children: React.ReactNode }) => <a href={href}>{children}</a> }))

test('introduces the app and links to every section except itself', () => {
  render(<Overview />)
  const links = screen.getAllByRole('link').map((link) => link.getAttribute('href'))
  const sections = Object.values(sectionPaths).filter((path) => path !== sectionPaths.overview)
  expect(links.sort()).toEqual([...sections].sort())
  expect(screen.getByRole('heading', { name: 'Getting started' })).toBeTruthy()
})
