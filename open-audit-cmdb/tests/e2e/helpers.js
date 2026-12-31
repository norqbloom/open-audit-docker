// Shared steps for the CMDB browser tests.
const fs = require('fs');
const path = require('path');
const { expect } = require('@playwright/test');

const AUTH_DIR = path.join(__dirname, '.auth');
const stateFile = (role) => path.join(AUTH_DIR, `${role}.json`);
const accounts = () => JSON.parse(fs.readFileSync(path.join(AUTH_DIR, 'accounts.json'), 'utf8'));

/** Waits until the Carbon web components the page uses are defined. */
async function ready(page) {
  await page.waitForFunction(() => customElements.get('cds-button') && customElements.get('cds-text-input'));
}

/** Signs in on /login. how: "click" (mouse), "enter" (Enter in the password field) or "space" (Space on the button). */
async function login(page, username, password, how = 'click') {
  await page.goto('/login');
  await ready(page);
  await page.fill('#f-username input', username);
  await page.fill('#f-password input', password);
  const navigated = page.waitForURL((u) => !u.pathname.startsWith('/login'), { timeout: 8_000 }).then(() => true).catch(() => false);
  if (how === 'enter') { await page.focus('#f-password input'); await page.keyboard.press('Enter'); }
  else if (how === 'space') { await page.focus('main cds-button[type=submit]'); await page.keyboard.press(' '); }
  else await page.click('main cds-button[type=submit]');
  return navigated;
}

/** Text of the inline notifications (<cds-inline-notification>) on the page. */
async function notifications(page) {
  return (await page.locator('cds-inline-notification [slot=title]').allTextContents()).join(' / ');
}

/** Submits a form by clicking a button and waits for the next page. */
async function submit(page, selector) {
  await Promise.all([page.waitForEvent('framenavigated'), page.click(selector)]);
  await page.waitForLoadState('load');
  await ready(page);
}

/** Creates an account from the admin screen (the page must be signed in as an admin). */
async function createAccount(page, { username, displayName = '', email = '', role = 'viewer', password = '' }) {
  await page.goto('/admin/users/new');
  await ready(page);
  await page.fill('#f-username input', username);
  if (displayName) await page.fill('#f-display_name input', displayName);
  if (email) await page.fill('#f-email input', email);
  await page.selectOption('#f-role select', role);
  if (password) { await page.fill('#f-password input', password); await page.fill('#f-confirm input', password); }
  await submit(page, 'main cds-button[type=submit]');
  expect(await notifications(page)).toContain(username);
}

/** Id of an account in the admin list, or null. */
async function accountId(page, username) {
  await page.goto('/admin/users');
  await ready(page);
  const href = await page.$$eval('table cds-link', (ls, name) => {
    const link = ls.find((l) => l.textContent.trim() === name);
    return link ? link.getAttribute('href') : null;
  }, username);
  return href ? href.split('/').pop() : null;
}

/** Deletes an account from the admin screen if it exists. */
async function deleteAccount(page, username) {
  const id = await accountId(page, username);
  if (!id) return false;
  await page.goto(`/admin/users/${id}`);
  await ready(page);
  await page.fill('#f-confirm_username input', username);
  await submit(page, 'cds-button[kind=danger]');
  return true;
}

/** Opens the device list and waits for the first page of rows. */
async function openList(page, query = '') {
  await page.goto(`/devices${query}`);
  await page.waitForSelector('#devices-table tbody tr td cds-link');
}

/** Rows of the current list page as {id, name}. */
async function listRows(page) {
  return page.$$eval('#devices-table tbody cds-checkbox.row-select', (boxes) =>
    boxes.map((b) => ({ id: b.getAttribute('value'), name: b.closest('tr').querySelector('cds-link')?.textContent.trim() })));
}

/** Saves one device field through the CMDB API (as the signed-in user). */
async function saveField(page, deviceId, field, value) {
  return page.evaluate(async ([id, f, v]) => {
    const r = await fetch(`/api/devices/${id}/fields`, {
      method: 'POST', credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json', 'X-Requested-With': 'cmdb' },
      body: JSON.stringify({ field: f, value: v }),
    });
    return { status: r.status, body: await r.json().catch(() => ({})) };
  }, [deviceId, field, value]);
}

/** HTTP status of a request sent from the page (form: an object sent as a form POST). The browser does it,
 * so the request reaches the test host the same way the screens do. */
async function status(page, url, form) {
  return page.evaluate(async ([u, f]) => (await fetch(u, f ? { method: 'POST', body: new URLSearchParams(f), redirect: 'manual' } : { redirect: 'manual' })).status, [url, form]);
}

/** Text inside the shadow DOM of the first element that matches. */
async function shadowText(page, selector) {
  return page.$eval(selector, (e) => e.shadowRoot.textContent.replace(/\s+/g, ' ').trim());
}

/** The focused element, following focus into shadow roots ("CDS-SELECT#bulk-field > SELECT#bulk-field"). */
async function focusPath(page) {
  return page.evaluate(() => {
    let el = document.activeElement; const out = [];
    while (el) { out.push(el.tagName + (el.id ? `#${el.id}` : '')); el = el.shadowRoot && el.shadowRoot.activeElement; }
    return out.join(' > ');
  });
}

module.exports = {
  AUTH_DIR, stateFile, accounts, ready, login, notifications, submit, createAccount, accountId, deleteAccount,
  openList, listRows, saveField, status, shadowText, focusPath,
};
