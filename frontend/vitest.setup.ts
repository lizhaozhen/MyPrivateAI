import { cleanup } from '@testing-library/react'
import { afterEach } from 'vitest'

// Unmount rendered components so each test starts with an empty document.
afterEach(() => cleanup())
