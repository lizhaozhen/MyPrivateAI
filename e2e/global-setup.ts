import { execSync } from 'node:child_process'

const baseURL = 'http://127.0.0.1:5174'
// The Next dev server compiles a page on its first request, which can outlast an expect timeout.
const pagesUsedByTests = ['/documents', '/spending/credit-cards', '/assistant', '/spending/manual']

// Rebuild and recreate the isolated stack so every run starts from empty data and the current code.
export default async function globalSetup() {
  execSync('docker compose up --build --wait --force-recreate --detach', { cwd: __dirname, stdio: 'inherit' })
  for (const path of pagesUsedByTests) {
    const started = Date.now()
    const response = await fetch(baseURL + path)
    if (!response.ok) throw new Error(`Warming up ${path} failed with HTTP ${response.status}`)
    console.log(`Compiled ${path} in ${Date.now() - started} ms`)
  }
}
