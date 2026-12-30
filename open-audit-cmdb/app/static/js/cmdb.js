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

  // ---- Toast notification (<cds-toast-notification>, design system "CMDB Console": Toast) ----
  function toast(message, kind) {
    const region = document.getElementById("cmdb-toast-region");
    if (!region) {
      window.alert(message);
      return;
    }
    const type = kind === "error" ? "error" : kind === "warning" ? "warning-alt" : "success";
    const el = document.createElement("cds-toast-notification");
    el.setAttribute("kind", type);
    el.setAttribute("low-contrast", "");
    el.setAttribute("role", type === "error" ? "alert" : "status");
    el.setAttribute("aria-label", "通知を閉じる");
    el.setAttribute("timeout", type === "error" ? "8000" : "4000");
    const title = document.createElement("span");
    title.slot = "title";
    title.textContent = message;
    el.append(title);
    el.addEventListener("cds-notification-closed", () => el.remove());
    region.replaceChildren(el);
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

  // ---- Popover (<cds-popover>, design system "CMDB Console": Popover) ----
  // The button with data-popover-toggle opens/closes it; the component closes it itself on Esc and on
  // a click outside (cds-popover-closed). The caret cannot be turned off with an attribute.
  customElements.whenDefined("cds-popover").then(() => {
    document.querySelectorAll("cds-popover").forEach((popover) => { popover.caret = false; });
  });
  document.addEventListener("click", (e) => {
    const trigger = e.target.closest("[data-popover-toggle]");
    const popover = trigger && trigger.closest("cds-popover");
    if (!popover) return;
    popover.open = !popover.open;
    trigger.setAttribute("aria-expanded", popover.open ? "true" : "false");
  });
  document.addEventListener("cds-popover-closed", (e) => {
    const trigger = e.target.querySelector("[data-popover-toggle]");
    if (trigger) trigger.setAttribute("aria-expanded", "false");
  });

  // ---- Pagination (<cds-pagination>, design system "CMDB Console": Pagination) ----
  // The status texts can only be set as functions. Call once for each pagination a page creates.
  function paginationText(el) {
    el.formatStatusWithDeterminateTotal = ({ start, end, count }) => `${start}–${end} 件 / ${count} 件`;
    el.formatSupplementalText = ({ count }) => `/ ${count} ページ`;
    el.formatLabelText = ({ count }) => `ページ（全 ${count} ページ）`;
  }

  // Creates a <cds-pagination> with the page-size choices, Japanese texts and the two events wired.
  function createPagination(sizes, onPage, onSize) {
    const el = document.createElement("cds-pagination");
    el.setAttribute("items-per-page-text", "表示件数:");
    el.setAttribute("backward-text", "前のページ");
    el.setAttribute("forward-text", "次のページ");
    sizes.forEach((size) => {
      const item = document.createElement("cds-select-item");
      item.value = String(size);
      item.textContent = String(size);
      el.append(item);
    });
    paginationText(el);
    el.addEventListener("cds-pagination-changed-current", (e) => onPage(e.detail.page));
    el.addEventListener("cds-page-sizes-select-changed", (e) => onSize(e.detail.pageSize));
    return el;
  }

  // ---- Forms: cds-button / cds-text-input do not submit the surrounding <form> by themselves ----
  // (design system "CMDB Console": TextInput, "フォームの送信"; checked with @carbon/web-components 2.70.0)
  function submitForm(form, button) {
    if (!form.noValidate) {
      const fields = [...form.querySelectorAll("cds-text-input")];
      const invalid = fields.filter((field) => !field.disabled && !field.checkValidity());
      if (invalid.length) {
        invalid[0].focus();
        return;
      }
    }
    // A native button carries the name/value of the pressed button and fires the submit event.
    const submitter = document.createElement("button");
    submitter.type = "submit";
    submitter.hidden = true;
    if (button.getAttribute("name")) {
      submitter.name = button.getAttribute("name");
      submitter.value = button.getAttribute("value") || "";
    }
    form.append(submitter);
    form.requestSubmit(submitter);
    submitter.remove();
  }

  document.addEventListener("click", (e) => {
    const button = e.target.closest('cds-button[type="submit"]');
    if (!button || button.disabled || e.defaultPrevented) return;
    const form = button.closest("form");
    if (form) submitForm(form, button);
  });

  document.addEventListener("keydown", (e) => {
    // isComposing: Enter that only confirms Japanese input must not submit.
    if (e.key !== "Enter" || e.isComposing || e.defaultPrevented) return;
    if (e.composedPath()[0].tagName !== "INPUT") return;
    const field = e.target.closest("cds-text-input");
    const form = field && field.closest("form");
    const button = form && form.querySelector('cds-button[type="submit"]');
    if (button && !button.disabled) submitForm(form, button);
  });

  // cds-text-input does not pass autocapitalize / spellcheck to its inner <input> (2.70.0), so a
  // user name would start with a capital letter on phones. Copy them over once it has rendered.
  customElements.whenDefined("cds-text-input").then(() => {
    document.querySelectorAll("cds-text-input[autocapitalize], cds-text-input[spellcheck]").forEach(async (field) => {
      await field.updateComplete;
      const input = field.shadowRoot && field.shadowRoot.querySelector("input");
      if (!input) return;
      ["autocapitalize", "spellcheck"].forEach((name) => {
        if (field.hasAttribute(name)) input.setAttribute(name, field.getAttribute(name));
      });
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
    return `<cds-tag type="${color}">${escapeHtml(label)}</cds-tag>`;
  }

  const mono = (value) => (value ? `<span class="cmdb-mono">${escapeHtml(value)}</span>` : EMPTY);
  const text = (value) => (value === null || value === undefined || value === "" ? EMPTY : escapeHtml(value));

  return { postJSON, toast, escapeHtml, statusIndicator, environmentTag, mono, text, openDialog, closeDialog, paginationText, createPagination };
})();
