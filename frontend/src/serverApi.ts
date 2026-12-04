export async function loadFromBackend<T>(path: string): Promise<T> {
  const origin = process.env.MYPRIVATEAI_API_PROXY_TARGET ?? 'http://127.0.0.1:8000'
  const response = await fetch(origin.replace(/\/$/, '') + path, {
    cache: 'no-store',
    signal: AbortSignal.timeout(10_000),
  })
  if (!response.ok) throw new Error('Could not read the local API.')
  return response.json() as Promise<T>
}
