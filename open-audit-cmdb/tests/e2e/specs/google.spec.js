// Google sign-in against the fake server in fake-google/ (runs only when CMDB_E2E_GOOGLE_URL is set).
const { test, expect } = require('@playwright/test');
const h = require('../helpers');

const fake = process.env.CMDB_E2E_GOOGLE_URL;
test.skip(!fake, 'CMDB_E2E_GOOGLE_URL がないので Google ログインは確かめない');

const signInAs = async (page, who) => {
  await page.goto(`${fake}/set?who=${who}`);
  await page.goto('/login'); await h.ready(page);
  await page.click('text=Google アカウントでログイン');
  await page.waitForLoadState('load');
};

test('登録済みのメールアドレスなら、そのアカウントでログインする', async ({ page }) => {
  const { editor } = h.accounts();
  await signInAs(page, 'code-e2e');
  await expect(page).toHaveURL(/\/devices/);
  await page.goto('/account'); await h.ready(page);
  await expect(page.locator('main')).toContainText(editor.username);
});

for (const [who, why] of [['code-carol', '登録されていないアドレス'], ['code-dave', '許可されていないドメイン'], ['code-unverified', '確認されていないアドレス']]) {
  test(`${why}はログインできず、エラー通知が出る`, async ({ page }) => {
    await signInAs(page, who);
    await expect(page).toHaveURL(/\/login/);
    await expect(page.locator('cds-inline-notification[kind=error]')).toHaveCount(1);
  });
}

test.afterAll(async ({ request }) => { await request.get(`${fake}/set?who=code-e2e`); });
