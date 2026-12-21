/* Shared helpers for CMDB pages. */
window.cmdb = (function () {
  "use strict";

  async function postJSON(url, body) {
    const resp = await fetch(url, {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json", "X-Requested-With": "cmdb" },
      body: JSON.stringify(body),
    });
    let data = {};
    try {
      data = await resp.json();
    } catch (e) {
      /* non-JSON error page */
    }
    if (!resp.ok) {
      throw new Error(data.error || data.detail || `HTTP ${resp.status}`);
    }
    return data;
  }

  let toastTimer = null;
  function toast(message, kind) {
    const el = document.getElementById("cmdb-toast");
    if (!el) {
      window.alert(message);
      return;
    }
    const type = kind === "error" ? "error" : kind === "warning" ? "warning" : "success";
    el.classList.remove("cds-toast--error", "cds-toast--warning");
    if (type !== "success") el.classList.add(`cds-toast--${type}`);
    el.setAttribute("role", type === "error" ? "alert" : "status");
    el.querySelector(".cds-toast__icon").innerHTML = ICONS[type];
    el.querySelector(".cds-toast__body").textContent = message;
    el.classList.add("is-open", "show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove("is-open", "show"), type === "error" ? 8000 : 4000);
    el.querySelector(".cds-toast__close").onclick = () => el.classList.remove("is-open", "show");
  }

  // ---- "CMDB Console" display helpers (mirror of app/ui.py) ----
  const escapeHtml = (value) =>
    String(value ?? "").replace(/[&<>"']/g, (ch) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[ch]);

  const ICONS = {
    success: '<svg class="cds-icon" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="7" fill="#24a148"/><path d="M4.8 8.2 7 10.4l4.2-4.6" fill="none" stroke="#fff" stroke-width="1.6"/></svg>',
    error: '<svg class="cds-icon" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="7" fill="#da1e28"/><path d="m5.5 5.5 5 5m0-5-5 5" stroke="#fff" stroke-width="1.6"/></svg>',
    warning: '<svg class="cds-icon" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 1.5 15 14.5H1z" fill="#f1c21b"/><path d="M8 6v4.2M8 11.6v1.2" stroke="#161616" stroke-width="1.4"/></svg>',
    neutral: '<svg class="cds-icon" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.3" fill="none" stroke="#525252" stroke-width="1.4"/><path d="M4.8 8h6.4" stroke="#525252" stroke-width="1.4"/></svg>',
  };
  const STATUS = {
    production: ["success", "稼働中"], maintenance: ["neutral", "保守中"], retired: ["neutral", "廃止"],
    unallocated: ["neutral", "未割当"], deleted: ["error", "削除済み"], lost: ["error", "未検出"],
  };
  const ENVIRONMENT = {
    production: ["blue", "本番"], "pre-prod": ["gray", "本番前"], test: ["gray", "テスト"], dev: ["gray", "開発"],
    uat: ["gray", "UAT"], dr: ["gray", "DR"], eval: ["gray", "評価"], train: ["gray", "トレーニング"], rnd: ["gray", "研究開発"],
  };
  const EMPTY = '<span class="cds-muted">—</span>';

  function statusIndicator(value) {
    if (!value) return EMPTY;
    const [kind, label] = STATUS[value] || ["neutral", value];
    return `<span class="cds-status">${ICONS[kind]}${escapeHtml(label)}</span>`;
  }

  function environmentTag(value) {
    if (!value) return EMPTY;
    const [color, label] = ENVIRONMENT[value] || ["gray", value];
    return `<span class="cds-tag cds-tag--${color}">${escapeHtml(label)}</span>`;
  }

  const mono = (value) => (value ? `<span class="cds-mono">${escapeHtml(value)}</span>` : EMPTY);
  const text = (value) => (value === null || value === undefined || value === "" ? EMPTY : escapeHtml(value));

  return { postJSON, toast, escapeHtml, statusIndicator, environmentTag, mono, text };
})();
