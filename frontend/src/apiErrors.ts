export function rateLimitMessage(response: Response) {
  const seconds = Math.ceil(Number(response.headers.get('Retry-After')))
  const wait = Number.isFinite(seconds) && seconds > 0
    ? `in ${seconds} ${seconds === 1 ? 'second' : 'seconds'}`
    : 'shortly'
  return `Too many requests. Try again ${wait}.`
}

export async function apiErrorMessage(response: Response, fallback?: string) {
  if (response.status === 429) return rateLimitMessage(response)
  const payload = await response.json().catch(() => null) as { detail?: unknown } | null
  if (typeof payload?.detail === 'string') return payload.detail
  return fallback ?? `Request failed (${response.status}).`
}
