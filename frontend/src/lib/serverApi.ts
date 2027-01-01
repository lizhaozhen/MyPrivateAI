import { cookies } from 'next/headers'

// The Azure backend scales to zero, so the first request may wait for a container to start.
const BACKEND_TIMEOUT_MS = 60_000

export async function loadFromBackend<T>(path: string): Promise<T> {
  const origin = process.env.MYPRIVATEAI_API_PROXY_TARGET ?? 'http://127.0.0.1:8000'
  const jar = await cookies()
  const sessionCookies = jar.getAll().filter(
    ({ name }) => name === '__Host-myprivateai_session' || name === 'myprivateai_session',
  )
  const cookie = sessionCookies.map(({ name, value }) => `${name}=${encodeURIComponent(value)}`).join('; ')
  const response = await fetch(origin.replace(/\/$/, '') + path, {
    cache: 'no-store',
    headers: cookie ? { cookie } : undefined,
    signal: AbortSignal.timeout(BACKEND_TIMEOUT_MS),
  })
  if (!response.ok) throw new Error('Could not read the local API.')
  return response.json() as Promise<T>
}
