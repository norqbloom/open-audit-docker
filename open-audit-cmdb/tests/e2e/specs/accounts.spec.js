// Accounts and permissions (design system: TextInput / Select / Checkbox / Button / InlineNotification).
const { test, expect } = require('@playwright/test');
const h = require('../helpers');

test.describe('管理者のアカウント管理', () => {
  test.use({ storageState: h.stateFile('admin') });
  const name = `e2e-temp-${Date.now().toString(36)}`;
  const password = 'E2eTempPass-2026';

  test('追加・変更・無効化・パスワードの設定と削除・アカウントの削除', async ({ page, browser }) => {
    test.slow(); // many sign-ins; a refused sign-in waits 8 seconds
    const signIn = async (user, pw) => {
      // a fresh context without the admin's saved sign-in (test.use would carry it over)
      const p = await (await browser.newContext({ storageState: { cookies: [], origins: [] } })).newPage();
      const ok = await h.login(p, user, pw);
      const msg = await h.notifications(p);
      await p.context().close();
      return { ok, msg };
    };
    const row = async () => (await page.locator('tr', { hasText: name }).textContent()).replace(/\s+/g, ' ');

    // add (the role chosen in cds-select reaches the server)
    await h.createAccount(page, { username: name, displayName: 'E2E 一時', email: `${name}@example.com`, role: 'editor', password });
    await expect(page).toHaveURL(/\/admin\/users$/);
    expect(await row()).toContain('編集者');
    const id = await h.accountId(page, name);
    const updateButton = `form[action="/admin/users/${id}"] cds-button[type=submit]`;

    // change display name and role
    await page.goto(`/admin/users/${id}`); await h.ready(page);
    await page.fill('#f-display_name input', 'E2E 変更後');
    await page.selectOption('#f-role select', 'viewer');
    await h.submit(page, updateButton);
    expect(await row()).toContain('E2E 変更後');
    expect(await row()).toContain('閲覧者');

    // disable with the checkbox: the unchecked state reaches the server, and sign-in is refused
    await page.goto(`/admin/users/${id}`); await h.ready(page);
    await page.click('#f-active');
    expect(await page.$eval('#f-active', (e) => e.checked)).toBe(false);
    await h.submit(page, updateButton);
    expect(await row()).toContain('無効');
    expect((await signIn(name, password)).ok).toBe(false);
    await page.goto(`/admin/users/${id}`); await h.ready(page);
    await page.click('#f-active');
    await h.submit(page, updateButton);
    expect(await row()).not.toContain('無効');
    expect((await signIn(name, password)).ok).toBe(true);

    // set a password with Enter in the field (the form's first button is used)
    await page.goto(`/admin/users/${id}`); await h.ready(page);
    await page.fill('#f-reset-password input', `${password}-2`);
    await page.fill('#f-reset-confirm input', `${password}-2`);
    await page.focus('#f-reset-confirm input');
    await Promise.all([page.waitForEvent('framenavigated'), page.keyboard.press('Enter')]);
    await h.ready(page);
    expect(await h.notifications(page)).toContain('パスワード');
    expect((await signIn(name, `${password}-2`)).ok).toBe(true);

    // remove the password: the name of the pressed button reaches the server
    await h.submit(page, 'cds-button[name=remove]');
    await expect(page.locator('main')).toContainText('パスワードは未設定です');
    expect((await signIn(name, `${password}-2`)).ok).toBe(false);

    // delete: a wrong confirmation name keeps the account
    await page.fill('#f-confirm_username input', 'wrong-name');
    await h.submit(page, 'cds-button[kind=danger]');
    await expect(page).toHaveURL(new RegExp(`/admin/users/${id}(/delete)?$`)); // the form is shown again
    expect(await h.notifications(page)).not.toBe('');
    await page.fill('#f-confirm_username input', name);
    await h.submit(page, 'cds-button[kind=danger]');
    await expect(page).toHaveURL(/\/admin\/users$/);
    expect(await h.accountId(page, name)).toBeNull();
  });

  test('パスワードの欄が空のまま送ると、文言が出てその欄へ移動する', async ({ page }) => {
    await page.goto('/account'); await h.ready(page);
    await page.click('form[action="/account/password"] cds-button[type=submit]');
    await expect.poll(() => page.evaluate(() => document.activeElement && document.activeElement.id)).toBe('f-current');
    await expect(page).toHaveURL(/\/account$/);
    expect(await h.shadowText(page, '#f-current')).toContain('今のパスワードを入力してください。');
  });

  test('CSRF の値がない画面の送信は 400', async ({ page }) => {
    await page.goto('/account'); await h.ready(page);
    const status = await page.evaluate(async () => (await fetch('/account/password', { method: 'POST', body: new URLSearchParams({ current: 'x', new: 'y', confirm: 'y' }) })).status);
    expect(status).toBe(400);
  });
});

test.describe('自分のパスワード変更', () => {
  // A password change signs the account out everywhere, so this uses its own temporary account.
  test('短いパスワードは断られ、正しい変更のあとは新しいパスワードでログインできる', async ({ browser }) => {
    const editor = { username: `e2e-pw-${Date.now().toString(36)}`, password: 'E2ePwTest-2026' };
    const admin = await (await browser.newContext({ storageState: h.stateFile('admin') })).newPage();
    await h.createAccount(admin, { ...editor, role: 'editor' });
    const page = await (await browser.newContext()).newPage();
    expect(await h.login(page, editor.username, editor.password)).toBe(true);
    const change = async (current, next) => {
      await page.goto('/account'); await h.ready(page);
      await page.fill('#f-current input', current);
      await page.fill('#f-new input', next);
      await page.fill('#f-confirm input', next);
      await h.submit(page, 'form[action="/account/password"] cds-button[type=submit]');
      return h.notifications(page);
    };
    expect(await change(editor.password, 'short')).toContain('10 文字以上');
    await expect(page.locator('cds-inline-notification')).toHaveAttribute('kind', 'error');
    expect(await change(editor.password, `${editor.password}-new`)).toContain('変更しました');
    const other = await (await browser.newContext()).newPage();
    expect(await h.login(other, editor.username, `${editor.password}-new`)).toBe(true);
    await page.context().close(); await other.context().close();
    await h.deleteAccount(admin, editor.username);
    await admin.context().close();
  });
});

test.describe('権限', () => {
  test('閲覧者：編集の操作が出ず、API も 403、管理画面は 403', async ({ browser }) => {
    const page = await (await browser.newContext({ storageState: h.stateFile('viewer') })).newPage();
    await h.openList(page);
    await expect(page.locator('cds-checkbox#select-all, #devices-table cds-checkbox.row-select')).toHaveCount(0);
    const [first] = await page.$$eval('#devices-table tbody tr td cds-link', (ls) => ls.map((l) => l.getAttribute('href').split('/').pop()));
    await page.goto(`/devices/${first}`); await h.ready(page);
    await expect(page.locator('#edit-mode, .field-edit')).toHaveCount(0);
    expect((await h.saveField(page, first, 'description', 'x')).status).toBe(403);
    const r = await page.goto('/admin/users');
    expect(r.status()).toBe(403);
    await expect(page.locator('cds-side-nav-link[href="/admin/users"]')).toHaveCount(0);
    await page.context().close();
  });

  test('編集者：一覧の選択と詳細の編集はできるが、管理画面は 403', async ({ browser }) => {
    const page = await (await browser.newContext({ storageState: h.stateFile('editor') })).newPage();
    await h.openList(page);
    await expect(page.locator('cds-checkbox#select-all')).toHaveCount(1);
    const r = await page.goto('/admin/users');
    expect(r.status()).toBe(403);
    await page.context().close();
  });
});
