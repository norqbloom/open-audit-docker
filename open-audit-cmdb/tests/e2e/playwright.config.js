// Browser tests for the CMDB (see README.md). Settings come from environment variables.
const { defineConfig } = require('@playwright/test');

const args = [];
// CMDB_E2E_RESOLVE="cmdb.test.local=127.0.0.1": reach a test host name without DNS.
if (process.env.CMDB_E2E_RESOLVE) {
  const [host, ip] = process.env.CMDB_E2E_RESOLVE.split('=');
  args.push(`--host-resolver-rules=MAP ${host} ${ip}`);
}
// CMDB_E2E_NO_PROXY=1: do not send the browser's requests through a proxy.
if (process.env.CMDB_E2E_NO_PROXY === '1') args.push('--no-proxy-server');

module.exports = defineConfig({
  testDir: './specs',
  // The tests change data (accounts, device fields) and share them: run one at a time.
  workers: 1,
  fullyParallel: false,
  retries: 0,
  timeout: 90_000,
  expect: { timeout: 10_000 },
  reporter: [['list'], ['html', { open: 'never' }]],
  globalSetup: require.resolve('./global-setup.js'),
  globalTeardown: require.resolve('./global-teardown.js'),
  use: {
    baseURL: process.env.CMDB_BASE_URL,
    ignoreHTTPSErrors: true,
    viewport: { width: 1440, height: 900 },
    locale: 'ja-JP',
    trace: 'off',
    launchOptions: { args },
  },
});
