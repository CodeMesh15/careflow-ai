import path from 'node:path';
import { defineConfig, devices } from '@playwright/test';


const backendRoot = path.resolve('../backend');
export default defineConfig({
  testDir: './tests/e2e',
  timeout: 30_000,
  expect: { timeout: 8_000 },
  fullyParallel: false,
  workers: 1,
  reporter: [['list'], ['html', { open: 'never', outputFolder: 'test-report' }]],
  use: {
    baseURL: 'http://127.0.0.1:5180',
    trace: 'retain-on-failure',
    screenshot: 'only-on-failure',
  },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    {
      name: 'mobile',
      use: { ...devices['Desktop Chrome'], viewport: { width: 390, height: 844 }, isMobile: true },
    },
  ],
  webServer: [
    {
      command: 'python -m uvicorn main:app --host 127.0.0.1 --port 8010',
      cwd: backendRoot,
      url: 'http://127.0.0.1:8010/health/ready',
      timeout: 120_000,
      reuseExistingServer: !process.env.CI,
      env: {
        DATABASE_URL: 'sqlite:///./data/e2e.db',
        DEMO_MODE: 'true',
        ENVIRONMENT: 'development',
      },
    },
    {
      command: 'npm run dev -- --host 127.0.0.1 --port 5180',
      url: 'http://127.0.0.1:5180',
      timeout: 120_000,
      reuseExistingServer: !process.env.CI,
      env: { VITE_PROXY_TARGET: 'http://127.0.0.1:8010' },
    },
  ],
});
