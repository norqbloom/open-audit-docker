/* Shared helpers for CMDB pages (Carbon Design System markup). */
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

  const escapeHtml = (value) =>
    String(value ?? "").replace(/[&<>"']/g, (ch) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[ch]);

  // ---- Toast notification (Carbon, low contrast) ----
  const TOAST_ICONS = {
    success: '<svg focusable="false" aria-hidden="true" width="20" height="20" viewBox="0 0 32 32" fill="currentColor" class="cds--toast-notification__icon"><path d="M16,2A14,14,0,1,0,30,16,14,14,0,0,0,16,2ZM14,21.5908l-5-5L10.5906,15,14,18.4092,21.41,11l1.5957,1.5859Z"/></svg>',
    error: '<svg focusable="false" aria-hidden="true" width="20" height="20" viewBox="0 0 32 32" fill="currentColor" class="cds--toast-notification__icon"><path d="M16,2C8.2,2,2,8.2,2,16s6.2,14,14,14s14-6.2,14-14S23.8,2,16,2z M21.4,23L16,17.6L10.6,23L9,21.4l5.4-5.4L9,10.6L10.6,9l5.4,5.4L21.4,9l1.6,1.6L17.6,16l5.4,5.4L21.4,23z"/></svg>',
    warning: '<svg focusable="false" aria-hidden="true" width="20" height="20" viewBox="0 0 32 32" fill="currentColor" class="cds--toast-notification__icon"><path d="M16,2A14,14,0,1,0,30,16,14,14,0,0,0,16,2Zm-1.125,6h2.25V19h-2.25ZM16,25a1.5,1.5,0,1,1,1.5-1.5A1.5,1.5,0,0,1,16,25Z"/></svg>',
  };
  let toastTimer = null;
  function toast(message, kind) {
    const el = document.getElementById("cmdb-toast");
    if (!el) {
      window.alert(message);
      return;
    }
    const type = kind === "error" ? "error" : kind === "warning" ? "warning" : "success";
    el.className = `cds--toast-notification cds--toast-notification--low-contrast cds--toast-notification--${type}`;
    el.setAttribute("role", type === "error" ? "alert" : "status");
    el.querySelector(".cmdb-toast-icon").innerHTML = TOAST_ICONS[type];
    el.querySelector(".cds--toast-notification__title").textContent = message;
    el.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { el.hidden = true; }, type === "error" ? 8000 : 4000);
    el.querySelector(".cds--toast-notification__close-button").onclick = () => { el.hidden = true; };
  }

  // ---- Modal: native <dialog> (focus trap, Esc) with Carbon modal styles ----
  function openDialog(dialog) {
    dialog._returnFocus = document.activeElement;
    dialog.showModal();
    const first = dialog.querySelector("select, input, textarea, button:not(.cds--modal-close)");
    if (first) first.focus();
  }
  function closeDialog(dialog) {
    dialog.close();
  }
  document.addEventListener("click", (e) => {
    const closer = e.target.closest("[data-dialog-close]");
    if (closer) closeDialog(closer.closest("dialog"));
  });
  document.addEventListener("close", (e) => {
    if (e.target.tagName === "DIALOG" && e.target._returnFocus) e.target._returnFocus.focus();
  }, true);

  // ---- Popover (Carbon popover; toggled by a button with aria-controls) ----
  document.addEventListener("click", (e) => {
    const trigger = e.target.closest("[data-popover-toggle]");
    document.querySelectorAll(".cds--popover-container.cds--popover--open").forEach((container) => {
      if (!container.contains(e.target)) {
        container.classList.remove("cds--popover--open");
        const t = container.querySelector("[data-popover-toggle]");
        if (t) t.setAttribute("aria-expanded", "false");
      }
    });
    if (trigger) {
      const container = trigger.closest(".cds--popover-container");
      const open = container.classList.toggle("cds--popover--open");
      trigger.setAttribute("aria-expanded", open ? "true" : "false");
    }
  });
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    document.querySelectorAll(".cds--popover-container.cds--popover--open").forEach((container) => {
      container.classList.remove("cds--popover--open");
      const t = container.querySelector("[data-popover-toggle]");
      if (t) { t.setAttribute("aria-expanded", "false"); t.focus(); }
    });
  });

  // ---- Side nav toggle on narrow screens ----
  document.addEventListener("DOMContentLoaded", () => {
    const toggle = document.querySelector(".cmdb-menu-toggle");
    const nav = document.getElementById("side-nav");
    if (!toggle || !nav) return;
    toggle.addEventListener("click", () => {
      const open = nav.classList.toggle("cds--side-nav--expanded");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
      toggle.setAttribute("aria-label", open ? "メニューを閉じる" : "メニューを開く");
    });
  });

  // ---- "CMDB Console" display helpers (mirror of app/ui.py) ----
  const STATUS_ICONS = {
    success: '<svg class="cmdb-status__icon" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="7" fill="#24a148"/><path d="M4.8 8.2 7 10.4l4.2-4.6" fill="none" stroke="#fff" stroke-width="1.6"/></svg>',
    error: '<svg class="cmdb-status__icon" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="7" fill="#da1e28"/><path d="m5.5 5.5 5 5m0-5-5 5" stroke="#fff" stroke-width="1.6"/></svg>',
    neutral: '<svg class="cmdb-status__icon" viewBox="0 0 16 16" aria-hidden="true"><circle cx="8" cy="8" r="6.3" fill="none" stroke="#525252" stroke-width="1.4"/><path d="M4.8 8h6.4" stroke="#525252" stroke-width="1.4"/></svg>',
  };
  const STATUS = {
    production: ["success", "稼働中"], maintenance: ["neutral", "保守中"], retired: ["neutral", "廃止"],
    unallocated: ["neutral", "未割当"], deleted: ["error", "削除済み"], lost: ["error", "未検出"],
  };
  const ENVIRONMENT = {
    production: ["blue", "本番"], "pre-prod": ["gray", "本番前"], test: ["gray", "テスト"], dev: ["gray", "開発"],
    uat: ["gray", "UAT"], dr: ["gray", "DR"], eval: ["gray", "評価"], train: ["gray", "トレーニング"], rnd: ["gray", "研究開発"],
  };
  const EMPTY = '<span class="cmdb-muted">—</span>';

  function statusIndicator(value) {
    if (!value) return EMPTY;
    const [kind, label] = STATUS[value] || ["neutral", value];
    return `<span class="cmdb-status">${STATUS_ICONS[kind]}${escapeHtml(label)}</span>`;
  }

  function environmentTag(value) {
    if (!value) return EMPTY;
    const [color, label] = ENVIRONMENT[value] || ["gray", value];
    return `<span class="cds--tag cds--tag--${color}"><span class="cds--tag__label">${escapeHtml(label)}</span></span>`;
  }

  const mono = (value) => (value ? `<span class="cmdb-mono">${escapeHtml(value)}</span>` : EMPTY);
  const text = (value) => (value === null || value === undefined || value === "" ? EMPTY : escapeHtml(value));

  return { postJSON, toast, escapeHtml, statusIndicator, environmentTag, mono, text, openDialog, closeDialog };
})();
