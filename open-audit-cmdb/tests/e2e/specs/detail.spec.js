// Device detail (design system: Tabs / Breadcrumb / Button / TextInput / Select / Search / Pagination).
// The device is CMDB_E2E_DEVICE_ID, or the first device in the list. Edited values are put back.
const { test, expect } = require('@playwright/test');
const h = require('../helpers');

test.use({ storageState: h.stateFile('editor') });

let deviceId;
test.beforeAll(async ({ browser }) => {
  deviceId = process.env.CMDB_E2E_DEVICE_ID;
  if (deviceId) return;
  const page = await (await browser.newContext({ storageState: h.stateFile('editor') })).newPage();
  await h.openList(page);
  deviceId = (await h.listRows(page))[0].id;
  await page.context().close();
});

const open = async (page, hash = '') => {
  await page.goto(`/devices/${deviceId}${hash}`);
  await page.waitForFunction(() => customElements.get('cds-tabs') && customElements.get('cds-select'));
  await page.waitForTimeout(300);
};
const visiblePanels = (page) => page.$$eval('.cmdb-tabpanel', (ps) => ps.filter((p) => !p.hidden).map((p) => p.id));

test.describe('タブとパンくず', () => {
  test('パンくずで一覧へ戻れる', async ({ page }) => {
    await open(page);
    await expect(page.locator('cds-breadcrumb cds-breadcrumb-link').first()).toHaveAttribute('href', /\/devices/);
  });

  test('押したタブのパネルだけが出て、URL に # が付く。矢印キーのあと Enter・Space でも別のタブに戻らない', async ({ page }) => {
    await open(page);
    const tabs = await page.$$eval('cds-tab:not([disabled])', (ts) => ts.map((t) => t.value));
    test.skip(tabs.length < 3, '使えるタブが3つ以上ある機器で確かめる');
    await page.click(`#tab-${tabs[1]}`);
    expect(await visiblePanels(page)).toEqual([`tabpanel-${tabs[1]}`]);
    expect(page.url()).toMatch(new RegExp(`#${tabs[1]}$`));
    await page.keyboard.press('ArrowRight'); await page.waitForTimeout(150);
    const moved = await page.$eval('#device-tabs', (e) => e.value);
    await page.keyboard.press('Enter'); await page.waitForTimeout(150);
    await page.keyboard.press(' '); await page.waitForTimeout(150);
    expect(await page.$eval('#device-tabs', (e) => e.value)).toBe(moved);
    expect(await visiblePanels(page)).toEqual([`tabpanel-${moved}`]);
    await page.keyboard.press('Home'); await page.waitForTimeout(150);
    expect(await page.$eval('#device-tabs', (e) => e.value)).toBe('overview');
  });

  test('URL の # でそのタブが開き、「変更履歴をすべて見る」で変更履歴タブへ', async ({ page }) => {
    await open(page, '#history');
    await page.reload(); await page.waitForFunction(() => customElements.get('cds-tabs')); await page.waitForTimeout(500);
    expect(await visiblePanels(page)).toEqual(['tabpanel-history']);
    await open(page);
    const link = page.locator('cds-link.tab-link');
    test.skip(!(await link.count()), '変更履歴のない機器');
    await link.click();
    await expect.poll(() => visiblePanels(page)).toEqual(['tabpanel-history']);
  });

  test('長い表：25 行ずつのページ送りと、検索欄での絞り込み', async ({ page }) => {
    await open(page);
    // the search and pager are added when the tab is first shown, so find a long table first
    const found = await page.evaluate(() => {
      const t = [...document.querySelectorAll('table.js-datatable')].find((x) => x.tBodies[0] && x.tBodies[0].rows.length > 25);
      return t ? [t.closest('.cmdb-tabpanel').id.replace('tabpanel-', ''), t.closest('.cmdb-table-container').dataset.tableFor] : null;
    });
    test.skip(!found, '26 行以上の表がない機器（CMDB_E2E_DEVICE_ID で別の機器を指定できる）');
    await page.click(`#tab-${found[0]}`);
    const container = page.locator(`.cmdb-table-container[data-table-for="${found[1]}"]`);
    await expect(container.locator('cds-pagination')).toHaveCount(1);
    const text = () => container.locator('cds-pagination').evaluate((e) => e.shadowRoot.textContent.replace(/\s+/g, ' '));
    expect(await container.locator('tbody tr').count()).toBe(25);
    const all = Number((await text()).match(/\/ (\d+) 件/)[1]);
    await container.locator('cds-pagination cds-button[button-class-name*="forward"]').click();
    await expect.poll(text).toContain('26–');
    const word = (await container.locator('tbody tr td').first().textContent()).trim().slice(0, 3);
    await container.locator('cds-search').click();
    await page.keyboard.type(word);
    await expect.poll(async () => Number((await text()).match(/\/ (\d+) 件/)[1])).toBeLessThanOrEqual(all);
  });
});

test.describe('項目の編集', () => {
  test('ボタン：Primary は「編集」だけ、アイコンだけのボタンに名前がある', async ({ page }) => {
    await open(page);
    const primaries = await page.$$eval('main cds-button', (bs) => bs.filter((b) => !b.getAttribute('kind') || b.getAttribute('kind') === 'primary').length);
    expect(primaries).toBe(1);
    const pens = await page.$$eval('.field-edit', (bs) => bs.map((b) => b.getAttribute('tooltip-text')));
    expect(pens.length).toBeGreaterThan(0);
    expect(pens.every(Boolean)).toBe(true);
  });

  test('文字の項目：保存ボタン・Enter で保存、日本語変換の Enter では保存せず、Esc で取り消す（終わったら元に戻す）', async ({ page, context }) => {
    await open(page);
    const field = page.locator('.oa-editable[data-field="description"]');
    const original = await field.getAttribute('data-original');
    const display = field.locator('.field-display');
    try {
      await page.click('#edit-mode');
      await expect(page.locator('#edit-mode')).toContainText('編集を終了');
      await field.locator('.field-edit').click();
      expect(await page.evaluate(() => document.activeElement.id)).toBe('edit-description');
      await field.locator('.field-input input').fill('E2E 詳細 1');
      await field.locator('.field-save').click();
      await expect(display).toHaveText('E2E 詳細 1');

      let posts = 0;
      page.on('request', (r) => { if (r.method() === 'POST' && r.url().includes('/fields')) posts++; });
      const cdp = await context.newCDPSession(page);
      await field.locator('.field-edit').click();
      await field.locator('.field-input input').fill('');
      await cdp.send('Input.imeSetComposition', { text: 'てすと', selectionStart: 3, selectionEnd: 3 });
      await page.keyboard.press('Enter'); await page.waitForTimeout(800);
      expect(posts).toBe(0);
      await cdp.send('Input.insertText', { text: 'てすと' });
      await page.keyboard.press('Enter');
      await expect(display).toHaveText('てすと');

      await field.locator('.field-edit').click();
      await field.locator('.field-input input').fill('取り消すはず');
      await page.keyboard.press('Escape');
      await expect(display).toHaveText('てすと');
      await expect(field.locator('.field-editor')).toBeHidden();
    } finally {
      await h.saveField(page, deviceId, 'description', original || '');
    }
  });

  test('選択の項目：選んだ値で保存し、表示名が出る（終わったら元に戻す）', async ({ page }) => {
    await open(page);
    const field = page.locator('.oa-editable[data-field="environment"]');
    const original = await field.getAttribute('data-original');
    try {
      await page.click('#edit-mode');
      await field.locator('.field-edit').click();
      const options = await field.locator('cds-select-item').evaluateAll((is) => is.map((i) => [i.value, i.textContent.trim()]));
      const [value, label] = options.find(([v]) => v && v !== original);
      await field.locator('.field-input select').selectOption(value);
      await field.locator('.field-save').click();
      await expect(field.locator('.field-display')).toHaveText(label);
    } finally {
      await h.saveField(page, deviceId, 'environment', original || '');
    }
  });

  test('入力の誤りは欄の下に出て、保存しない', async ({ page }) => {
    await open(page);
    const field = page.locator('.oa-editable[data-field="ip"]');
    const before = (await field.locator('.field-display').textContent()).trim();
    await page.click('#edit-mode');
    await field.locator('.field-edit').click();
    await field.locator('.field-input input').fill('1.2.3');
    await field.locator('.field-save').click();
    await expect.poll(() => field.locator('cds-text-input').evaluate((e) => e.invalid)).toBe(true);
    expect(await field.locator('cds-text-input').evaluate((e) => e.invalidText)).toContain('IP');
    await field.locator('.field-cancel').click();
    await expect(field.locator('.field-display')).toHaveText(before);
  });
});
