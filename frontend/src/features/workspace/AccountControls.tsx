'use client'

import { Suspense, useId, useState } from 'react'
import { useSearchParams } from 'next/navigation'
import type { CustomerSession } from '@/lib/customerSession'

const hostedNotice = 'MyPrivateAI is a personal experimental project. The hosted version is provided as is and may be unavailable. Data security and recovery are not guaranteed. Please upload only synthetic or redacted test files and avoid uploading real financial statements, identity documents, or other sensitive information.'

export function HostedNotice() {
  return <p className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs leading-5 text-amber-900">
    {hostedNotice}
  </p>
}

function LoginStatus() {
  const status = useSearchParams().get('auth')
  if (!status) return null
  const message = status === 'already-linked'
    ? 'That account already has its own library. Open a separate browser session to sign in and keep this guest library available.'
    : status === 'unavailable'
      ? 'The identity provider is unavailable. Try again later.'
      : 'Sign-in failed or expired. Try again.'
  return <p role="status" className="mt-3 text-sm text-destructive">{message}</p>
}

export function AccountFeedback() {
  return <Suspense fallback={null}><LoginStatus /></Suspense>
}

const buttonStyle = 'inline-flex min-h-9 cursor-pointer items-center whitespace-nowrap rounded-lg px-3 text-sm font-medium focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary'
const primaryButton = `${buttonStyle} bg-primary text-primary-foreground hover:bg-primary/90`

export function AccountControls({ session }: { session: CustomerSession | null }) {
  if (session?.kind === 'registered') {
    return <form action="/api/auth/logout" method="post">
      <button className={`${buttonStyle} border border-border text-primary hover:bg-muted`}>Sign out</button>
    </form>
  }
  if (session?.oidc_enabled) {
    return <form action="/api/auth/login" method="post">
      <button type="submit" className={primaryButton}>
        {session.oidc_provider === 'google' ? 'Sign in with Google' : 'Sign in'}
      </button>
    </form>
  }
  return <GuestSignIn available={session !== null} />
}

function GuestSignIn({ available }: { available: boolean }) {
  const [open, setOpen] = useState(false)
  const panelId = useId()
  return <div className="relative">
    <button type="button" className={primaryButton} aria-expanded={open} aria-controls={panelId}
      onClick={() => setOpen(!open)}>Sign in</button>
    <div id={panelId} hidden={!open}
      className="absolute right-0 z-20 mt-2 w-80 max-w-[calc(100vw-2.5rem)] space-y-3 rounded-xl border border-border bg-popover p-4 shadow-lg">
      <p role="status" className="text-sm text-muted-foreground">
        {available ? 'This instance is in guest mode. Configure OIDC to enable sign-in.'
          : 'The app server is unavailable. Try again shortly.'}
      </p>
    </div>
  </div>
}
