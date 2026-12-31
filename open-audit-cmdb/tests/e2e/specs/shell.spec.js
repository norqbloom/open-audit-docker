// Screen frame and shared components (design system: UIShell / Button / Toast / Breadcrumb / Tag / Link).
const { test, expect } = require('@playwright/test');
const h = require('../helpers');

test.describe('ヘッダー帯とメニュー（管理者）', () => {
  test.use({ storageState: h.stateFile('admin') });

  test('幅 1440px・1056px ではメニューが常に見え、メニューボタンが出ない', async ({ page }) => {
    for (const width of [1440, 1056]) {
      await page.setViewportSize({ width, height: 800 });
      await page.goto('/devices');
      await h.ready(page);
      const box = await page.locator('cds-side-nav-link').first().boundingBox();
      expect(box.width, `幅 ${width}px`).toBeGreaterThanOrEqual(250);
      await expect(page.locator('cds-header-menu-button')).toBeHidden();
    }
  });

  test('スマホ幅でメニューを開閉でき、外側を押すと閉じる', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('/devices');
    await h.ready(page);
    const navWidth = () => page.evaluate(() => document.querySelector('cds-side-nav-link').getBoundingClientRect().width);
    expect(await navWidth()).toBeLessThan(10);
    await page.click('cds-header-menu-button');
    await expect.poll(navWidth).toBeGreaterThanOrEqual(250);
    await page.mouse.click(370, 600);
    await expect.poll(navWidth).toBeLessThan(10);
    await page.click('cds-header-menu-button');
    await expect.poll(navWidth).toBeGreaterThanOrEqual(250);
    await page.click('cds-header-menu-button');
    await expect.poll(navWidth).toBeLessThan(10);
  });

  test('移行した画面に手書きの cds--btn がなく、Primary は1つ、アイコンだけのボタンに名前がある', async ({ page }) => {
    for (const path of ['/account', '/admin/users', '/admin/users/new', '/devices']) {
      await page.goto(path);
      await h.ready(page);
      const html = await page.content();
      const legacy = (html.match(/class="cds--btn\b[^"]*"/g) || []).filter((c) => !c.includes('pagination__button'));
      expect(legacy, path).toHaveLength(0);
      const primaries = await page.$$eval('main cds-button', (bs) => bs.filter((b) => !b.getAttribute('kind') || b.getAttribute('kind') === 'primary')
        .filter((b) => !b.closest('#batch-bar') && !b.hasAttribute('pagination')).length); // the batch bar and the pager's arrows are Carbon's own
      expect(primaries, path).toBeLessThanOrEqual(1);
      const iconOnly = await page.$$eval('cds-button', (bs) => bs.filter((b) => !b.textContent.trim())
        .map((b) => (b.getAttribute('href') ? b.querySelector('svg')?.getAttribute('aria-label') : b.getAttribute('tooltip-text'))));
      expect(iconOnly.every(Boolean), path).toBe(true);
    }
  });

  test('アカウント管理の権限はタグ（管理者＝青、ほか＝グレー）、ユーザー名は等幅のリンク', async ({ page }) => {
    await page.goto('/admin/users');
    await h.ready(page);
    const tags = await page.$$eval('table cds-tag', (ts) => ts.map((t) => `${t.getAttribute('type')}:${t.textContent.trim()}`));
    expect(tags).toContain('blue:管理者');
    expect(tags.some((t) => t.startsWith('gray:'))).toBe(true);
    const font = await page.locator('table cds-link.cmdb-mono').first().evaluate((e) => getComputedStyle(e.shadowRoot.querySelector('a')).fontFamily);
    expect(font).toContain('Mono');
  });
});

test.describe('部品の読み込み前後', () => {
  test.use({ storageState: h.stateFile('editor') });

  test('JS を読み込む前は部品を出さず（一括編集の窓が一瞬見えない）、読み込み後は定義されていないタグが残らない', async ({ page }) => {
    // hold the web components bundle back to see the page as it is before the <cds-*> tags are defined
    let release;
    const held = new Promise((ok) => { release = ok; });
    await page.route('**/carbon-web-components.min.js*', async (r) => { await held; await r.continue(); });
    const nav = page.goto('/devices');
    await page.waitForSelector('#bulk-modal', { state: 'attached' });
    expect(await page.evaluate(() => customElements.get('cds-modal'))).toBeUndefined();
    expect(await page.$eval('#bulk-modal', (e) => e.getBoundingClientRect().height)).toBe(0);
    await expect(page.locator('#bulk-modal')).toBeHidden();
    await expect(page.locator('#columns-popover cds-popover-content')).toBeHidden();
    release();
    await nav;
    await page.waitForSelector('#devices-table tbody tr td cds-link');
    const undefinedTags = await page.evaluate(() => [...new Set([...document.querySelectorAll('*')]
      .filter((e) => e.localName.includes('-') && !customElements.get(e.localName)).map((e) => e.localName))]);
    expect(undefinedTags).toEqual([]);
    expect(await page.$eval('#bulk-modal', (e) => e.open)).toBe(false);
  });
});

test.describe('トーストと表示の部品', () => {
  test.use({ storageState: h.stateFile('editor') });

  test('トースト：成功・警告は約4秒、エラーは約8秒で消え、閉じるボタンでも消え、重ならない', async ({ page }) => {
    await h.openList(page);
    const life = async (kind) => {
      await page.evaluate((k) => cmdb.toast(`テスト ${k}`, k), kind);
      const t0 = Date.now();
      await page.waitForSelector('cds-toast-notification', { state: 'detached', timeout: 12_000 });
      return Date.now() - t0;
    };
    const success = await life('success'); const warning = await life('warning'); const error = await life('error');
    expect(success).toBeGreaterThan(3500); expect(success).toBeLessThan(5500);
    expect(warning).toBeGreaterThan(3500); expect(warning).toBeLessThan(5500);
    expect(error).toBeGreaterThan(7500); expect(error).toBeLessThan(9500);
    await page.evaluate(() => cmdb.toast('閉じるテスト'));
    await page.click('cds-toast-notification .cds--toast-notification__close-button');
    await expect(page.locator('cds-toast-notification')).toHaveCount(0);
    await page.evaluate(() => { cmdb.toast('1'); cmdb.toast('2'); cmdb.toast('3', 'error'); });
    await expect(page.locator('cds-toast-notification')).toHaveCount(1);
    await expect(page.locator('cds-toast-notification')).toHaveAttribute('kind', 'error');
    await expect(page.locator('cds-toast-notification')).toHaveAttribute('role', 'alert');
  });

  test('タグ・リンクに入れた値の < や & は文字として出る', async ({ page }) => {
    await h.openList(page);
    const res = await page.evaluate(() => {
      const d = document.createElement('div');
      d.innerHTML = cmdb.environmentTag('<b>x</b>&y');
      return [d.querySelector('cds-tag').textContent, !!d.querySelector('b')];
    });
    expect(res).toEqual(['<b>x</b>&y', false]);
  });
});
