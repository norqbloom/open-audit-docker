/* Device detail: Carbon tabs (<cds-tabs>), component tables (search and pagination are <cds-search>
   and <cds-pagination>) and field editing. */
(function () {
  "use strict";

  const panelsEl = document.getElementById("device-panels");
  const deviceId = panelsEl.dataset.deviceId;
  const sectionTabs = JSON.parse(panelsEl.dataset.sectionTabs || "{}");
  const tabsEl = document.getElementById("device-tabs");
  const PAGE_SIZES = [10, 25, 50, 100];

  // ---- Long component tables: DataTables (client side) with Carbon search and pagination ----
  const initialised = new WeakSet();
  let tableSeq = 0;

  function initTables(root) {
    if (!root) return;
    root.querySelectorAll("table.js-datatable").forEach((tableEl) => {
      if (initialised.has(tableEl)) return;
      initialised.add(tableEl);
      const n = ++tableSeq;
      const container = tableEl.closest(".cmdb-table-container");
      const toolbar = document.createElement("section");
      toolbar.className = "cds--table-toolbar";
      toolbar.setAttribute("aria-label", "表の検索");
      const content = document.createElement("div");
      content.className = "cds--toolbar-content";
      const search = document.createElement("cds-search");
      search.setAttribute("id", `tsearch-${n}`);
      search.setAttribute("size", "lg");
      search.setAttribute("label-text", "この表を検索");
      search.setAttribute("placeholder", "この表を検索");
      search.setAttribute("close-button-label-text", "検索を消去");
      search.setAttribute("autocomplete", "off");
      content.append(search);
      toolbar.append(content);
      container.prepend(toolbar);

      const table = new DataTable(tableEl, {
        pageLength: 25,
        order: [],
        ordering: false,
        autoWidth: false,
        layout: { topStart: null, topEnd: null, bottomStart: null, bottomEnd: null },
        language: { zeroRecords: "該当する行はありません。", emptyTable: "データなし" },
      });
      search.addEventListener("cds-search-input", (e) => table.search(e.detail.value).draw());

      const pagination = cmdb.createPagination(
        PAGE_SIZES,
        (page) => table.page(page - 1).draw("page"),
        (size) => table.page.len(size).draw(),
      );
      container.append(pagination);
      const render = () => {
        const info = table.page.info();
        pagination.pageSize = info.length;
        pagination.totalItems = info.recordsDisplay;
        pagination.page = info.page + 1;
      };
      table.on("draw", render);
      render();
    });
  }

  // ---- Tabs (<cds-tabs>; each <cds-tab target> shows its panel and hides the others) ----
  const panelOf = (key) => document.getElementById(`tabpanel-${key}`);
  function syncPanels(key) {
    document.querySelectorAll(".cmdb-tabpanel").forEach((panel) => { panel.hidden = panel.id !== `tabpanel-${key}`; });
    initTables(panelOf(key));
  }
  function showTab(key, focus) {
    const tab = tabsEl.querySelector(`cds-tab[value="${CSS.escape(key)}"]:not([disabled])`);
    if (!tab) return false;
    tabsEl.value = key;
    syncPanels(key);
    if (focus) tab.focus();
    return true;
  }

  tabsEl.addEventListener("cds-tabs-selected", (e) => {
    const key = e.detail.item.value;
    syncPanels(key);
    history.replaceState(null, "", `#${key}`);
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
    if (input.tagName === "CDS-SELECT") {
      const item = [...input.querySelectorAll("cds-select-item")].find((o) => o.value === value);
      if (item) shown = item.textContent;
    }
    return box.dataset.mono ? cmdb.mono(shown) : cmdb.escapeHtml(shown);
  }

  function setEditing(box, editing) {
    const input = box.querySelector(".field-input");
    box.querySelector(".field-display").classList.toggle("cmdb-hidden", editing);
    box.querySelector(".field-editor").classList.toggle("cmdb-hidden", !editing);
    box.querySelector(".field-actions").classList.toggle("cmdb-hidden", editing);
    // The error is shown by the component itself (invalid + invalid-text), under the field.
    input.invalid = false;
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
      input.invalidText = err.message;
      input.invalid = true;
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
