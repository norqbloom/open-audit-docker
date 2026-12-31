// Before the tests: check the settings, remove accounts left by an earlier run, create a temporary
// editor and viewer, and save the signed-in state of admin / editor / viewer.
const fs = require('fs');
const crypto = require('crypto');
const { chromium } = require('@playwright/test');
const h = require('./helpers');

module.exports = async (config) => {
  const missing = ['CMDB_BASE_URL', 'CMDB_ADMIN_USER', 'CMDB_ADMIN_PASSWORD'].filter((k) => !process.env[k]);
  if (missing.length) throw new Error(`環境変数が足りません: ${missing.join(', ')}（README.md を参照）`);
  if (process.env.CMDB_E2E_ALLOW_WRITES !== '1') {
    throw new Error('このテストはアカウントとデバイスの値を書き換えます。テスト環境で、CMDB_E2E_ALLOW_WRITES=1 を付けて実行してください（本番では実行しない）。');
  }
  fs.mkdirSync(h.AUTH_DIR, { recursive: true });
  const { baseURL, launchOptions } = config.projects[0].use;
  const browser = await chromium.launch(launchOptions);
  const newPage = async () => (await browser.newContext({ baseURL, ignoreHTTPSErrors: true, viewport: { width: 1440, height: 900 } })).newPage();

  const admin = await newPage();
  if (!(await h.login(admin, process.env.CMDB_ADMIN_USER, process.env.CMDB_ADMIN_PASSWORD))) {
    throw new Error('管理者でログインできません（CMDB_ADMIN_USER / CMDB_ADMIN_PASSWORD を確認）。');
  }
  await admin.context().storageState({ path: h.stateFile('admin') });

  // Accounts left by an earlier run that stopped half-way.
  await admin.goto('/admin/users');
  const leftovers = await admin.$$eval('table cds-link', (ls) => ls.map((l) => l.textContent.trim()).filter((n) => n.startsWith('e2e-')));
  for (const name of leftovers) await h.deleteAccount(admin, name);

  const tag = crypto.randomBytes(3).toString('hex');
  const google = !!process.env.CMDB_E2E_GOOGLE_URL;
  const accounts = {
    editor: { username: `e2e-editor-${tag}`, password: `E2eEditor-${tag}-Pass`, displayName: 'E2E 編集者', email: google ? 'e2e-google@example.co.jp' : '' },
    viewer: { username: `e2e-viewer-${tag}`, password: `E2eViewer-${tag}-Pass`, displayName: '' },
  };
  await h.createAccount(admin, { ...accounts.editor, role: 'editor' });
  await h.createAccount(admin, { ...accounts.viewer, role: 'viewer' });
  fs.writeFileSync(`${h.AUTH_DIR}/accounts.json`, JSON.stringify(accounts, null, 2));

  for (const role of ['editor', 'viewer']) {
    const page = await newPage();
    if (!(await h.login(page, accounts[role].username, accounts[role].password))) throw new Error(`${role} でログインできません。`);
    await page.context().storageState({ path: h.stateFile(role) });
  }
  await browser.close();
};
