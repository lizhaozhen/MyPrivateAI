import assert from 'node:assert/strict'
import { test } from 'vitest'

import { sectionForPath, sectionPaths } from './routes.ts'

test('each section path maps back to its section', () => {
  for (const [section, path] of Object.entries(sectionPaths)) {
    assert.equal(sectionForPath(path), section)
  }
})

test('spending pages are their own sections', () => {
  assert.equal(sectionForPath('/spending/credit-cards'), 'cards')
  assert.equal(sectionForPath('/spending/categories'), 'categories')
})

test('unknown paths fall back to the overview', () => {
  assert.equal(sectionForPath('/missing'), 'overview')
})
