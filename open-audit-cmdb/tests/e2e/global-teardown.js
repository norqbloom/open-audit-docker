// After the tests: delete the temporary accounts (and any other e2e-* account).
const fs = require('fs');
const { chromium } = require('@playwright/test');
const h = require('./helpers');

module.exports = async (config) => {
  if (!fs.existsSync(h.stateFile('admin'))) return;
  const { baseURL, launchOptions } = config.projects[0].use;
  const browser = await chromium.launch(launchOptions);
  const page = await (await browser.newContext({ baseURL, ignoreHTTPSErrors: true })).newPage();
  if (await h.login(page, process.env.CMDB_ADMIN_USER, process.env.CMDB_ADMIN_PASSWORD)) {
    await page.goto('/admin/users');
    const names = await page.$$eval('table cds-link', (ls) => ls.map((l) => l.textContent.trim()).filter((n) => n.startsWith('e2e-')));
    for (const name of names) await h.deleteAccount(page, name);
  }
  await browser.close();
  fs.rmSync(h.AUTH_DIR, { recursive: true, force: true });
};
