import assert from 'node:assert/strict'
import { test } from 'node:test'

import { billsCategoriesPath, sectionForPath, sectionPaths } from './routes.ts'

test('each section path maps back to its section', () => {
  for (const [section, path] of Object.entries(sectionPaths)) {
    assert.equal(sectionForPath(path), section)
  }
})

test('the categories page belongs to the billing section', () => {
  assert.equal(sectionForPath(billsCategoriesPath), 'billing')
})

test('unknown paths fall back to the overview', () => {
  assert.equal(sectionForPath('/missing'), 'overview')
})
