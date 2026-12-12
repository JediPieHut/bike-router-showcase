import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  testMatch: '**/*.spec.mjs',
  reporter: 'list',
  timeout: 12_000,
  use: {
    baseURL: 'http://127.0.0.1:18473',
    viewport: { width: 1440, height: 1000 },
    launchOptions: process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {},
  },
  webServer: {
    command: 'python3 -m http.server 18473 --bind 127.0.0.1 --directory site',
    url: 'http://127.0.0.1:18473/',
    reuseExistingServer: false,
  },
});
