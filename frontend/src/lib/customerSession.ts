import { rateLimitMessage } from './apiErrors'

export type CustomerSession = {
  customer_id: string | null
  kind: 'guest' | 'registered' | null
  oidc_enabled: boolean
  oidc_provider: 'google' | null
  hosted: boolean
}

export async function prepareGuestSession() {
  const response = await fetch('/api/auth/guest', { method: 'POST' })
  if (response.status === 429) throw new Error(rateLimitMessage(response))
  if (!response.ok) throw new Error('Could not start a guest session. Try again.')
}
