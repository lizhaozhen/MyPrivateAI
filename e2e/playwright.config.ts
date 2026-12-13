import { defineConfig, devices } from '@playwright/test'

// `npm test` recreates the isolated Docker stack in docker-compose.yml before the tests
// and removes it afterwards (see global-setup.ts and global-teardown.ts).
export default defineConfig({
  testDir: './tests',
  timeout: 60_000,
  // Generous: on a fresh container the Next dev server compiles client code during the test.
  expect: { timeout: 30_000 },
  fullyParallel: false,
  reporter: [['list'], ['html', { open: 'never' }]],
  use: {
    baseURL: 'http://127.0.0.1:5174',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  globalSetup: './global-setup.ts',
  globalTeardown: './global-teardown.ts',
})
