// Sign-in, sign-out and form submission (design system: TextInput / Button / UIShell / InlineNotification).
const { test, expect } = require('@playwright/test');
const h = require('../helpers');

test.describe('ログインしていないとき', () => {
  test('画面はログイン画面へ、API は 401、/health は 200', async ({ page }) => {
    await page.goto('/devices/1');
    await expect(page).toHaveURL(/\/login\?next=%2Fdevices%2F1/);
    expect(await h.status(page, '/api/devices')).toBe(401);
    expect(await h.status(page, '/health')).toBe(200);
  });

  test('ログイン前の画面にメニューと右側の操作が出ない', async ({ page }) => {
    await page.goto('/login');
    await h.ready(page);
    await expect(page.locator('cds-side-nav, cds-header-menu-button, .cds--header__global')).toHaveCount(0);
  });

  test('ユーザー名の欄：autocapitalize=none・spellcheck=false・autocomplete が中の input に付く', async ({ page }) => {
    await page.goto('/login');
    await h.ready(page);
    await expect.poll(() => page.evaluate(() => document.querySelector('#f-username').shadowRoot.querySelector('input').getAttribute('autocapitalize'))).toBe('none');
    const attrs = await page.evaluate(() => {
      const u = document.querySelector('#f-username').shadowRoot.querySelector('input');
      const p = document.querySelector('#f-password').shadowRoot.querySelector('input');
      return [u.getAttribute('spellcheck'), u.getAttribute('autocomplete'), p.getAttribute('autocomplete')];
    });
    expect(attrs).toEqual(['false', 'username', 'current-password']);
  });
});

test.describe('ログインとログアウト', () => {
  test('パスワードの誤りはエラー通知（role=alert）で出る', async ({ page }) => {
    const { viewer } = h.accounts();
    expect(await h.login(page, viewer.username, 'wrong-password-123')).toBe(false);
    expect(await h.notifications(page)).toContain('正しくありません');
    await expect(page.locator('cds-inline-notification')).toHaveAttribute('role', 'alert');
    await expect(page.locator('cds-inline-notification')).toHaveAttribute('kind', 'error');
    // a successful sign-in clears the failure count (5 failures in a row lock the IP for 15 minutes)
    expect(await h.login(page, viewer.username, viewer.password)).toBe(true);
  });

  for (const how of ['click', 'enter', 'space']) {
    test(`ログイン（${{ click: 'マウス', enter: 'パスワード欄で Enter', space: 'ボタンで Space' }[how]}）とログアウト`, async ({ page }) => {
      const { viewer } = h.accounts();
      expect(await h.login(page, viewer.username, viewer.password, how)).toBe(true);
      await h.ready(page);
      const logout = page.locator('form[action="/logout"] cds-button');
      if (how === 'click') await Promise.all([page.waitForURL(/\/login/), logout.click()]);
      else { await logout.focus(); await Promise.all([page.waitForURL(/\/login/), page.keyboard.press(how === 'enter' ? 'Enter' : ' ')]); }
      await expect(page).toHaveURL(/\/login/);
    });
  }

  test('日本語変換を確定する Enter では送信しない', async ({ page, context }) => {
    const { viewer } = h.accounts();
    await page.goto('/login');
    await h.ready(page);
    await page.fill('#f-username input', viewer.username);
    await page.fill('#f-password input', viewer.password);
    await page.evaluate(() => {
      const input = document.querySelector('#f-password').shadowRoot.querySelector('input');
      input.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', isComposing: true, bubbles: true, composed: true }));
    });
    await page.waitForTimeout(1000);
    await expect(page).toHaveURL(/\/login/);
    const cdp = await context.newCDPSession(page);
    await page.fill('#f-username input', '');
    await page.focus('#f-username input');
    await cdp.send('Input.imeSetComposition', { text: 'あ', selectionStart: 1, selectionEnd: 1 });
    await page.keyboard.press('Enter');
    await page.waitForTimeout(1000);
    await expect(page).toHaveURL(/\/login/);
  });

  test('ログイン後の移動先に外のサイトは指定できない（next=//evil）', async ({ page }) => {
    const { viewer } = h.accounts();
    await page.goto('/login?next=//evil.example');
    await h.ready(page);
    await page.fill('#f-username input', viewer.username);
    await page.fill('#f-password input', viewer.password);
    await Promise.all([page.waitForURL((u) => !u.pathname.startsWith('/login')), page.click('main cds-button[type=submit]')]);
    expect(new URL(page.url()).pathname).toBe('/devices');
  });

  test('CSRF の値がないログインは 400', async ({ page }) => {
    const { viewer } = h.accounts();
    await page.goto('/login');
    expect(await h.status(page, '/login', { username: viewer.username, password: viewer.password })).toBe(400);
  });
});
