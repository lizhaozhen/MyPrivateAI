import assert from 'node:assert/strict'
import { test } from 'node:test'

import { apiErrorMessage, rateLimitMessage } from './apiErrors.ts'

function response(status: number, body: unknown, headers: Record<string, string> = {}) {
  return new Response(JSON.stringify(body), { status, headers })
}

test('rate limit message uses the Retry-After seconds', () => {
  assert.equal(rateLimitMessage(response(429, {}, { 'Retry-After': '1' })), 'Too many requests. Try again in 1 second.')
  assert.equal(rateLimitMessage(response(429, {}, { 'Retry-After': '2.2' })), 'Too many requests. Try again in 3 seconds.')
})

test('rate limit message falls back when Retry-After is missing or invalid', () => {
  assert.equal(rateLimitMessage(response(429, {})), 'Too many requests. Try again shortly.')
  assert.equal(rateLimitMessage(response(429, {}, { 'Retry-After': 'soon' })), 'Too many requests. Try again shortly.')
})

test('api error message prefers the server detail', async () => {
  assert.equal(await apiErrorMessage(response(400, { detail: 'Bad file.' })), 'Bad file.')
})

test('api error message uses the fallback or status for other payloads', async () => {
  assert.equal(await apiErrorMessage(response(500, { detail: ['x'] }), 'Upload failed.'), 'Upload failed.')
  assert.equal(await apiErrorMessage(new Response('not json', { status: 502 })), 'Request failed (502).')
})

test('api error message reports rate limits before reading the body', async () => {
  const limited = response(429, { detail: 'ignored' }, { 'Retry-After': '5' })
  assert.equal(await apiErrorMessage(limited), 'Too many requests. Try again in 5 seconds.')
})
