/* Device detail: Carbon tabs, component tables and field editing. */
(function () {
  "use strict";

  const panelsEl = document.getElementById("device-panels");
  const deviceId = panelsEl.dataset.deviceId;
  const sectionTabs = JSON.parse(panelsEl.dataset.sectionTabs || "{}");
  const tabs = [...document.querySelectorAll("#device-tabs [role=tab]")];
  const iconHtml = (id) => document.getElementById(id).innerHTML;
  const PAGE_SIZES = [10, 25, 50, 100];

  // ---- Long component tables: DataTables (client side) with Carbon search and pagination ----
  const initialised = new WeakSet();
  let tableSeq = 0;

  function carbonSelect(id, cls, label, options) {
    return `<div class="cds--select cds--select--inline ${cls}"><div class="cds--select-input--inline__wrapper"><div class="cds--select-input__wrapper">` +
      `<select id="${id}" class="cds--select-input" aria-label="${label}">${options}</select>${iconHtml("icon-chevron-down")}</div></div></div>`;
  }

  function initTables(root) {
    root.querySelectorAll("table.js-datatable").forEach((tableEl) => {
      if (initialised.has(tableEl)) return;
      initialised.add(tableEl);
      const n = ++tableSeq;
      const container = tableEl.closest(".cmdb-table-container");
      const toolbar = document.createElement("section");
      toolbar.className = "cds--table-toolbar";
      toolbar.setAttribute("aria-label", "表の検索");
      toolbar.innerHTML =
        `<div class="cds--toolbar-content"><div class="cds--search cds--search--lg cds--toolbar-search-container-persistent" role="search">` +
        `<div class="cds--search-magnifier" aria-hidden="true">${iconHtml("icon-search")}</div>` +
        `<label for="tsearch-${n}" class="cds--label">この表を検索</label>` +
        `<input type="search" id="tsearch-${n}" class="cds--search-input" placeholder="この表を検索" autocomplete="off"></div></div>`;
      container.prepend(toolbar);
      const pager = document.createElement("div");
      container.append(pager);

      const table = new DataTable(tableEl, {
        pageLength: 25,
        order: [],
        ordering: false,
        autoWidth: false,
        layout: { topStart: null, topEnd: null, bottomStart: null, bottomEnd: null },
        language: { zeroRecords: "該当する行はありません。", emptyTable: "データなし" },
      });
      toolbar.querySelector("input").addEventListener("input", (e) => table.search(e.target.value).draw());

      const render = () => {
        const info = table.page.info();
        const pages = Math.max(info.pages, 1);
        const page = info.page + 1;
        const start = info.recordsDisplay ? info.start + 1 : 0;
        const sizes = PAGE_SIZES.map((s) => `<option value="${s}"${s === info.length ? " selected" : ""}>${s}</option>`).join("");
        const pageOpts = Array.from({ length: pages }, (_, i) => `<option value="${i}"${i + 1 === page ? " selected" : ""}>${i + 1}</option>`).join("");
        pager.innerHTML =
          `<div class="cds--pagination cmdb-pagination" aria-label="ページ送り"><div class="cds--pagination__left">` +
          `<label class="cds--pagination__text" for="psize-${n}">表示件数:</label>` + carbonSelect(`psize-${n}`, "cds--select__item-count", "表示件数", sizes) +
          `<span class="cds--pagination__text cds--pagination__items-count">${start}–${info.end} 件 / ${info.recordsDisplay} 件</span></div>` +
          `<div class="cds--pagination__right">` + carbonSelect(`ppage-${n}`, "cds--select__page-number", "ページ", pageOpts) +
          `<span class="cds--pagination__text">/ ${pages} ページ</span><div class="cds--pagination__control-buttons">` +
          `<button type="button" class="cds--btn cds--btn--ghost cds--btn--icon-only cds--pagination__button cds--pagination__button--backward${page <= 1 ? " cds--btn--disabled" : ""}" aria-label="前のページ" title="前のページ"${page <= 1 ? " disabled" : ""} data-go="previous">${iconHtml("icon-chevron-left")}</button>` +
          `<button type="button" class="cds--btn cds--btn--ghost cds--btn--icon-only cds--pagination__button cds--pagination__button--forward${page >= pages ? " cds--btn--disabled" : ""}" aria-label="次のページ" title="次のページ"${page >= pages ? " disabled" : ""} data-go="next">${iconHtml("icon-chevron-right")}</button>` +
          `</div></div></div>`;
        pager.querySelector(`#psize-${n}`).addEventListener("change", (e) => table.page.len(parseInt(e.target.value, 10)).draw());
        pager.querySelector(`#ppage-${n}`).addEventListener("change", (e) => table.page(parseInt(e.target.value, 10)).draw("page"));
        pager.querySelectorAll("[data-go]").forEach((b) => b.addEventListener("click", () => table.page(b.dataset.go).draw("page")));
      };
      table.on("draw", render);
      render();
    });
  }

  // ---- Tabs (Carbon) ----
  function showTab(key, focus) {
    const tab = tabs.find((t) => t.dataset.tab === key && !t.disabled);
    if (!tab) return false;
    tabs.forEach((t) => {
      const on = t === tab;
      t.setAttribute("aria-selected", on ? "true" : "false");
      t.classList.toggle("cds--tabs__nav-item--selected", on);
      t.tabIndex = on ? 0 : -1;
      document.getElementById(t.getAttribute("aria-controls")).hidden = !on;
    });
    initTables(document.getElementById(tab.getAttribute("aria-controls")));
    if (focus) tab.focus();
    return true;
  }

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      showTab(tab.dataset.tab);
      history.replaceState(null, "", `#${tab.dataset.tab}`);
    });
    tab.addEventListener("keydown", (e) => {
      if (!["ArrowRight", "ArrowLeft", "Home", "End"].includes(e.key)) return;
      e.preventDefault();
      const enabled = tabs.filter((t) => !t.disabled);
      const idx = enabled.indexOf(tab);
      let next = enabled[0];
      if (e.key === "ArrowRight") next = enabled[(idx + 1) % enabled.length];
      if (e.key === "ArrowLeft") next = enabled[(idx + enabled.length - 1) % enabled.length];
      if (e.key === "End") next = enabled[enabled.length - 1];
      showTab(next.dataset.tab, true);
      history.replaceState(null, "", `#${next.dataset.tab}`);
    });
  });
  document.querySelectorAll(".tab-link").forEach((link) => {
    link.addEventListener("click", (e) => {
      e.preventDefault();
      showTab(link.dataset.tab, true);
      history.replaceState(null, "", `#${link.dataset.tab}`);
      window.scrollTo({ top: 0 });
    });
  });

  // #hardware opens a tab; #disk (an old section link) opens its tab and scrolls to it.
  const hash = decodeURIComponent(window.location.hash.replace(/^#/, ""));
  if (hash && !showTab(hash) && sectionTabs[hash]) {
    showTab(sectionTabs[hash]);
    const target = document.getElementById(`section-${hash}`);
    if (target) target.scrollIntoView({ block: "start" });
  }
  initTables(document.querySelector(".cmdb-tabpanel:not([hidden])"));

  // ---- Edit mode: shows every field's edit button ----
  const editModeBtn = document.getElementById("edit-mode");
  if (editModeBtn) {
    const iconSvg = editModeBtn.querySelector("svg").outerHTML;
    editModeBtn.addEventListener("click", () => {
      const on = !document.body.classList.contains("cmdb-edit-mode");
      document.body.classList.toggle("cmdb-edit-mode", on);
      editModeBtn.setAttribute("aria-pressed", on ? "true" : "false");
      editModeBtn.innerHTML = `${on ? "編集を終了" : "編集"} ${iconSvg}`;
    });
  }

  // ---- Field editing ----
  function displayHtml(box, value, input) {
    if (value === "" || value === null || value === undefined) {
      const unset = box.dataset.unset;
      return unset ? `<span class="cmdb-unset">${cmdb.escapeHtml(unset)}</span>` : '<span class="cmdb-muted">—</span>';
    }
    let shown = value;
    if (input.tagName === "SELECT") {
      const opt = [...input.options].find((o) => o.value === value);
      if (opt) shown = opt.textContent;
    }
    return box.dataset.mono ? cmdb.mono(shown) : cmdb.escapeHtml(shown);
  }

  const errorOf = (box) => box.parentElement.querySelector(".field-error");

  function setEditing(box, editing) {
    const input = box.querySelector(".field-input");
    box.querySelector(".field-display").classList.toggle("cmdb-hidden", editing);
    box.querySelector(".field-editor").classList.toggle("cmdb-hidden", !editing);
    box.querySelector(".field-actions").classList.toggle("cmdb-hidden", editing);
    errorOf(box).textContent = "";
    input.removeAttribute("data-invalid");
    input.classList.remove("cds--text-input--invalid", "cds--select-input--invalid");
    if (editing) input.focus();
  }

  async function save(box) {
    const input = box.querySelector(".field-input");
    const saveBtn = box.querySelector(".field-save");
    if (input.value === box.dataset.original) {
      setEditing(box, false);
      return;
    }
    saveBtn.disabled = true;
    try {
      const result = await cmdb.postJSON(`/api/devices/${encodeURIComponent(deviceId)}/fields`, {
        field: box.dataset.field,
        value: input.value,
      });
      box.dataset.original = result.value;
      input.value = result.value;
      box.querySelector(".field-display").innerHTML = displayHtml(box, result.value, input);
      setEditing(box, false);
      const label = box.closest("[role=row]").querySelector("[role=rowheader]").textContent.trim();
      cmdb.toast(`${label} を更新しました。`);
      if (result.reload) {
        // The value also appears in the page header, the key tiles or the notification.
        setTimeout(() => window.location.reload(), 600);
      }
    } catch (err) {
      input.setAttribute("data-invalid", "true");
      input.classList.add(input.tagName === "SELECT" ? "cds--select-input--invalid" : "cds--text-input--invalid");
      errorOf(box).textContent = err.message;
      cmdb.toast(`更新できませんでした: ${err.message}`, "error");
    } finally {
      saveBtn.disabled = false;
    }
  }

  document.querySelectorAll(".oa-editable").forEach((box) => {
    const input = box.querySelector(".field-input");
    const cancel = () => {
      input.value = box.dataset.original;
      setEditing(box, false);
      box.querySelector(".field-edit").focus();
    };
    box.querySelector(".field-edit").addEventListener("click", () => setEditing(box, true));
    box.querySelector(".field-cancel").addEventListener("click", cancel);
    box.querySelector(".field-save").addEventListener("click", () => save(box));
    input.addEventListener("keydown", (e) => {
      // isComposing: Enter that only confirms Japanese input must not save.
      if (e.isComposing) return;
      if (e.key === "Enter") {
        e.preventDefault();
        save(box);
      } else if (e.key === "Escape") {
        cancel();
      }
    });
  });
})();
