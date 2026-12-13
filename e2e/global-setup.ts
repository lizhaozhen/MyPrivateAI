import { execSync } from 'node:child_process'

// Rebuild and recreate the isolated stack so every run starts from empty data and the current code.
export default function globalSetup() {
  execSync('docker compose up --build --wait --force-recreate --detach', { cwd: __dirname, stdio: 'inherit' })
}
