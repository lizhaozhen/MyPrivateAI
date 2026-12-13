import { execSync } from 'node:child_process'

// Set E2E_KEEP_STACK=1 to leave the stack running for debugging at http://127.0.0.1:5174.
export default function globalTeardown() {
  if (process.env.E2E_KEEP_STACK === '1') return
  execSync('docker compose down', { cwd: __dirname, stdio: 'inherit' })
}
