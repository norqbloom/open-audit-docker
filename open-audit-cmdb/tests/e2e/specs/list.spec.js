// Device list (design system: DataTable / Search / Pagination / Popover / Checkbox / Select / Tag / Modal).
// The tests read the counts from the screen, so they work with any data that has at least 2 devices.
const { test, expect } = require('@playwright/test');
const h = require('../helpers');

test.use({ storageState: h.stateFile('editor') });

const rowCount = (page) => page.locator('#devices-table tbody tr:has(cds-link)').count();
const total = async (page) => Number((await page.textContent('#table-count')).replace(/[^\d]/g, ''));
const pagerText = (page) => h.shadowText(page, '#pagination cds-pagination');
const waitRows = (page) => page.waitForSelector('#devices-table tbody tr td cds-link');

test.describe('検索・列ごとの検索・ページ送り', () => {
  test('検索欄：入力で絞り込み、× で戻り、?q= で開くと文字が入っている', async ({ page }) => {
    await h.openList(page);
    const all = await total(page);
    const [first] = await h.listRows(page);
    await page.click('#table-search');
    await page.keyboard.type(first.name);
    await expect.poll(() => total(page)).toBeLessThanOrEqual(all);
    expect(await page.locator('#devices-table tbody cds-link', { hasText: first.name }).count()).toBeGreaterThan(0);
    await page.click('#table-search >> .cds--search-close');
    await expect.poll(() => total(page)).toBe(all);
    await page.goto(`/devices?q=${encodeURIComponent(first.name)}`);
    await waitRows(page);
    expect(await page.$eval('#table-search', (e) => e.value)).toBe(first.name);
    expect(await h.shadowText(page, '#table-search')).toContain('名前・IP・FQDN で検索');
  });

  test('列ごとの検索（Name）で、その列だけで絞り込む', async ({ page }) => {
    await h.openList(page);
    const all = await total(page);
    const [first] = await h.listRows(page);
    await page.fill('#colsearch-name input', first.name);
    await expect.poll(async () => (await page.$$eval('#devices-table tbody cds-link', (ls) => ls.map((l) => l.textContent.trim())))
      .every((n) => n.toLowerCase().includes(first.name.toLowerCase()))).toBe(true);
    await page.fill('#colsearch-name input', '');
    await expect.poll(() => total(page)).toBe(all);
  });

  test('ページ送り：日本語の表示、件数の変更、前後のボタン、件数は次に開いたときも使われる', async ({ page }) => {
    await h.openList(page);
    const all = await total(page);
    expect(await pagerText(page)).toContain('表示件数:');
    expect(await pagerText(page)).toContain(`/ ${all} 件`);
    test.skip(all <= 10, '11 台以上のデータで確かめる');
    await page.selectOption('#pagination #page-size-select select', '10');
    await expect.poll(() => rowCount(page)).toBe(10);
    expect(await pagerText(page)).toContain(`1–10 件 / ${all} 件`);
    const disabled = (dir) => page.$eval('#pagination cds-pagination', (e, d) => e.shadowRoot.querySelector(`cds-button[button-class-name*="${d}"]`).hasAttribute('disabled'), dir);
    expect(await disabled('backward')).toBe(true);
    await page.click('#pagination cds-button[button-class-name*="forward"]');
    await expect.poll(() => pagerText(page)).toContain('11–');
    await page.reload(); await waitRows(page);
    expect(await rowCount(page)).toBe(10);
    // the pager stays in place when the table scrolls sideways
    const x1 = (await page.locator('#pagination cds-pagination').boundingBox()).x;
    await page.evaluate(() => { document.querySelector('.cmdb-table-scroll').scrollLeft = 600; });
    expect((await page.locator('#pagination cds-pagination').boundingBox()).x).toBe(x1);
    await page.selectOption('#pagination #page-size-select select', '25');
  });

  test('見出しで並べ替えると、サーバーの順に並ぶ', async ({ page }) => {
    await h.openList(page);
    const names = () => page.$$eval('#devices-table tbody cds-link', (ls) => ls.map((l) => l.textContent.trim()));
    const header = page.locator('#devices-table th[data-key="name"]');
    await header.click();
    await page.waitForTimeout(800);
    const a = await names();
    await header.click();
    await page.waitForTimeout(800);
    const b = await names();
    expect(a.length).toBeGreaterThan(1);
    expect(b[0]).not.toBe(a[0]);
  });
});

test.describe('絞り込み', () => {
  test('選択欄はすぐ反映し、「すべて」で外れる', async ({ page }) => {
    await h.openList(page);
    const values = await page.$$eval('#filter-type cds-select-item', (is) => is.map((i) => i.value).filter(Boolean));
    test.skip(!values.length, 'Type の値がない');
    await Promise.all([page.waitForURL(/type=/), page.selectOption('#filter-type select', values[0])]);
    await waitRows(page);
    expect(await page.$eval('#filter-type', (e) => e.value)).toBe(values[0]);
    await Promise.all([page.waitForURL((u) => !u.search.includes('type=')), page.selectOption('#filter-type select', '')]);
    await waitRows(page);
    // the empty-value item shows as chosen (fix for cds-select 2.70.0 in carbon/web-components.js)
    await expect.poll(() => page.$eval('#filter-type', (e) => e.shadowRoot.querySelector('select').selectedOptions[0]?.textContent.trim())).toBe('すべて');
  });

  test('詳細のリンクから来た絞り込み（Manufacturer など）はチップで出て、×で外れる', async ({ page }) => {
    await h.openList(page);
    const maker = await page.evaluate(() => {
      const ths = [...document.querySelectorAll('#devices-table thead tr:first-child th')];
      const i = ths.findIndex((t) => t.dataset.key === 'manufacturer');
      const cell = [...document.querySelectorAll('#devices-table tbody tr')].map((r) => r.children[i]?.textContent.trim()).find((t) => t && t !== '—');
      return cell || '';
    });
    test.skip(!maker, 'Manufacturer の値がない');
    await page.goto(`/devices?manufacturer=${encodeURIComponent(maker)}`);
    await waitRows(page);
    await expect(page.locator('cds-dismissible-tag')).toHaveCount(1);
    await Promise.all([page.waitForURL((u) => !u.search.includes('manufacturer')), page.click('cds-dismissible-tag .cds--tag__close-icon')]);
  });

  test('文字の絞り込み欄は Enter で反映し、日本語変換を確定する Enter では反映しない', async ({ page, context }) => {
    await h.openList(page);
    const field = page.locator('cds-text-input.filter-text').first();
    test.skip(!(await field.count()), '文字のカスタムフィールドがない');
    const id = await field.getAttribute('id');
    const cdp = await context.newCDPSession(page);
    await page.click(`#${id} input`);
    await cdp.send('Input.imeSetComposition', { text: 'てすと', selectionStart: 3, selectionEnd: 3 });
    await page.keyboard.press('Enter');
    await page.waitForTimeout(1000);
    expect(new URL(page.url()).search).toBe('');
    await cdp.send('Input.insertText', { text: 'てすと' });
    await Promise.all([page.waitForURL(new RegExp(`${id.replace('filter-', '')}=`)), page.keyboard.press('Enter')]);
  });
});

test.describe('表の設定と CSV', () => {
  test('小窓：ボタンの下に開き、列を足し外しでき、Esc・外側・ボタンで閉じる', async ({ page }) => {
    await h.openList(page);
    const toggle = page.locator('cds-button[data-popover-toggle]');
    const isOpen = () => page.$eval('#columns-popover', (e) => e.open);
    expect(await page.$eval('#columns-popover', (e) => e.caret)).toBe(false);
    await toggle.click();
    expect(await isOpen()).toBe(true);
    const btn = await toggle.boundingBox(); const body = await page.locator('.cmdb-popover__body').boundingBox();
    expect(body.y).toBeGreaterThanOrEqual(btn.y + btn.height - 2);
    expect(body.x + body.width).toBeLessThanOrEqual(btn.x + btn.width);
    await page.click('#col_org_name');
    await expect(page.locator('#devices-table th[data-key="org_name"]')).toHaveCount(1);
    await page.click('#col_org_name');
    await expect(page.locator('#devices-table th[data-key="org_name"]')).toHaveCount(0);
    await toggle.click();
    expect(await isOpen()).toBe(false);
    await expect(toggle).toHaveAttribute('aria-expanded', 'false');
    await toggle.click(); await page.focus('#col_ip'); await page.keyboard.press('Escape');
    expect(await isOpen()).toBe(false);
    expect(await page.evaluate(() => document.activeElement.hasAttribute('data-popover-toggle'))).toBe(true);
    await toggle.click(); await page.mouse.click(400, 150);
    expect(await isOpen()).toBe(false);
  });

  test('CSV で書き出す：ファイルがダウンロードされ、見出しの行がある', async ({ page }) => {
    await h.openList(page);
    const [download] = await Promise.all([page.waitForEvent('download'), page.click('#export-csv')]);
    expect(download.suggestedFilename()).toMatch(/\.csv$/);
    const text = require('fs').readFileSync(await download.path(), 'utf8');
    expect(text.split('\n')[0]).toContain('Name');
  });
});

test.describe('行の選択と一括編集', () => {
  const pick = async (page, n) => {
    const boxes = page.locator('#devices-table tbody cds-checkbox.row-select');
    for (let i = 0; i < n; i++) await boxes.nth(i).click();
  };
  const isOpen = (page) => page.$eval('#bulk-modal', (e) => e.open);

  test('選ぶと一括操作バー、すべて選択は途中の状態、キャンセルで外れる', async ({ page }) => {
    await h.openList(page);
    await pick(page, 2);
    await expect(page.locator('#batch-count')).toHaveText('2 件選択中');
    await expect(page.locator('#batch-bar')).toHaveClass(/active/);
    expect(await page.$eval('#select-all', (e) => [e.checked, e.indeterminate])).toEqual([false, true]);
    await page.click('#select-all');
    await expect(page.locator('#batch-count')).toHaveText(`${await rowCount(page)} 件選択中`);
    await page.click('#clear-selection');
    await expect(page.locator('#batch-bar')).not.toHaveClass(/active/);
  });

  test('窓：開くと「項目」にフォーカス、Esc・×・キャンセルで閉じ、外側では閉じず、Tab は窓の中を回る', async ({ page }) => {
    await h.openList(page);
    await pick(page, 2);
    const open = async () => { await page.click('#bulk-edit'); await expect.poll(() => isOpen(page)).toBe(true); };
    await open();
    await expect.poll(() => h.focusPath(page)).toContain('bulk-field');
    await page.keyboard.press('Escape');
    await expect.poll(() => isOpen(page)).toBe(false);
    expect(await h.focusPath(page)).toMatch(/^CDS-BUTTON#bulk-edit/);
    await open(); await page.click('#bulk-modal cds-modal-close-button');
    await expect.poll(() => isOpen(page)).toBe(false);
    await open(); await page.click('#bulk-modal cds-modal-footer-button[data-modal-close]');
    await expect.poll(() => isOpen(page)).toBe(false);
    await open(); await page.mouse.click(40, 860); await page.waitForTimeout(300);
    expect(await isOpen(page)).toBe(true);
    for (let i = 0; i < 8; i++) {
      await page.keyboard.press('Tab');
      expect(await page.evaluate(() => !!document.activeElement.closest('cds-modal') || document.activeElement === document.body)).toBe(true);
    }
    await page.keyboard.press('Escape');
  });

  test('窓：開いてもページが動かず後ろはスクロールしない。閉じるとスクロールでき、見出しにスクロールバーが出ない', async ({ page }) => {
    await page.setViewportSize({ width: 1075, height: 655 });
    await h.openList(page);
    await pick(page, 1);
    await page.evaluate(() => window.scrollTo(0, 150));
    const y0 = await page.evaluate(() => window.scrollY);
    expect(y0).toBeGreaterThan(0);
    await page.evaluate(() => document.getElementById('bulk-edit').click()); // a mouse click would scroll the button into view
    await expect.poll(() => isOpen(page)).toBe(true);
    expect(await page.evaluate(() => window.scrollY)).toBe(y0);
    await page.mouse.wheel(0, 400); await page.waitForTimeout(300);
    expect(await page.evaluate(() => window.scrollY)).toBe(y0);
    expect(await page.$eval('#bulk-modal cds-modal-header', (e) => getComputedStyle(e).overflowY)).toBe('visible');
    await page.keyboard.press('Escape');
    await expect.poll(() => isOpen(page)).toBe(false);
    expect(await page.evaluate(() => document.body.classList.contains('cds--body--with-modal-open'))).toBe(false);
    await page.mouse.wheel(0, 300); await page.waitForTimeout(300);
    expect(await page.evaluate(() => window.scrollY)).toBeGreaterThan(y0);
  });

  test('一括編集：1回目で確認、2回目で保存して窓が閉じる（終わったら元の値に戻す）', async ({ page }) => {
    await h.openList(page);
    const rows = (await h.listRows(page)).slice(0, 2);
    const originals = {};
    for (const r of rows) {
      await page.goto(`/devices/${r.id}`); await h.ready(page);
      originals[r.id] = await page.locator('.oa-editable[data-field="description"]').getAttribute('data-original');
    }
    const value = `E2E 一括 ${Date.now()}`;
    try {
      await h.openList(page);
      await pick(page, 2);
      await page.click('#bulk-edit');
      await page.selectOption('#bulk-field select', 'description');
      await expect(page.locator('#bulk-value-wrap cds-text-input')).toHaveCount(1);
      await page.fill('#bulk-value-wrap cds-text-input input', value);
      await page.click('#bulk-apply');
      await expect(page.locator('#bulk-confirm')).not.toHaveClass(/cmdb-hidden/);
      await expect(page.locator('#bulk-apply')).toContainText('確定して保存');
      await page.click('#bulk-apply');
      await expect(page.locator('cds-toast-notification [slot=title]')).toContainText('更新 2 台');
      await expect.poll(() => isOpen(page)).toBe(false);
      for (const r of rows) {
        await page.goto(`/devices/${r.id}`); await h.ready(page);
        await expect(page.locator('.oa-editable[data-field="description"] .field-display')).toHaveText(value);
      }
    } finally {
      for (const r of rows) await h.saveField(page, r.id, 'description', originals[r.id] || '');
    }
  });

  test('一括編集：保存できなかったとき（全部・一部）は窓の中にエラーが出て、窓は閉じない', async ({ page }) => {
    // The server's answers are replaced, so nothing is saved.
    const answer = (status, body) => page.route('**/api/devices/bulk/fields', (r) => r.fulfill({ status, contentType: 'application/json', body: JSON.stringify(body) }));
    await h.openList(page);
    await pick(page, 2);
    const ids = (await h.listRows(page)).slice(0, 2).map((r) => Number(r.id));
    const save = async () => {
      await page.click('#bulk-edit');
      await page.selectOption('#bulk-field select', 'description');
      await page.fill('#bulk-value-wrap cds-text-input input', 'E2E');
      await page.click('#bulk-apply'); await page.click('#bulk-apply');
    };
    await answer(400, { error: 'テスト用のエラー' });
    await save();
    await expect(page.locator('#bulk-error')).not.toHaveClass(/cmdb-hidden/);
    await expect(page.locator('#bulk-error')).toContainText('テスト用のエラー');
    expect(await isOpen(page)).toBe(true);
    await page.keyboard.press('Escape');
    await page.unroute('**/api/devices/bulk/fields');
    await answer(200, { updated: 1, unchanged: 0, failed: [{ id: ids[1], error: 'テスト用：拒否されました' }] });
    await save();
    await expect(page.locator('#bulk-error')).toContainText('テスト用：拒否されました');
    expect(await isOpen(page)).toBe(true);
  });
});
