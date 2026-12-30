/* Device list: Carbon data table. DataTables only loads pages from the server (/api/devices);
   the toolbar, sort buttons, selection and pagination are Carbon components drawn here. */
(function () {
  "use strict";

  const config = JSON.parse(document.getElementById("devices-config").textContent);
  const STORAGE_KEY = "cmdb.devices.columns.v1";
  const LENGTH_KEY = "cmdb.devices.pageLength";
  const PAGE_SIZES = [10, 25, 50, 100, 500];
  const escapeHtml = cmdb.escapeHtml;
  const iconHtml = (id) => document.getElementById(id).innerHTML;

  function loadVisibility() {
    try {
      return JSON.parse(localStorage.getItem(STORAGE_KEY)) || {};
    } catch (e) {
      return {};
    }
  }
  const savedVisibility = loadVisibility();
  const isVisible = (col) =>
    Object.prototype.hasOwnProperty.call(savedVisibility, col.key) ? savedVisibility[col.key] : col.visible;

  const renderers = {
    icon: (value) =>
      `<img class="oa-table-icon" src="${escapeHtml(config.assetBase)}/device_images/${encodeURIComponent(value || "unknown")}.svg" alt="" onerror="this.style.visibility='hidden'">`,
    name: (value, row) => `<a class="cds--link" href="/devices/${encodeURIComponent(row.id)}">${escapeHtml(value || "(no name)")}</a>`,
    status: (value) => cmdb.statusIndicator(value),
    environment: (value) => cmdb.environmentTag(value),
    ip: (value) => cmdb.mono(value),
    dns_fqdn: (value) => cmdb.mono(value),
    serial: (value) => cmdb.mono(value),
  };

  // Rows selected for bulk edit (kept across pages and redraws).
  const selected = new Set();

  const selectColumn = {
    data: null,
    name: "select",
    orderable: false,
    className: "cds--table-column-checkbox cmdb-select-cell",
    render: (_, type, row) => {
      if (type !== "display") return "";
      const id = escapeHtml(row.id);
      return `<div class="cds--checkbox--inline cds--checkbox-wrapper">` +
        `<input type="checkbox" class="cds--checkbox row-select" id="sel-${id}" value="${id}"${selected.has(String(row.id)) ? " checked" : ""}>` +
        `<label for="sel-${id}" class="cds--checkbox-label" aria-label="${escapeHtml(row.name)} を選択"></label></div>`;
    },
  };

  const columns = [
    ...(config.canEdit ? [selectColumn] : []),
    ...config.columns.map((col) => ({
      data: col.key,
      name: col.key,
      orderable: false, // sorting is driven by the Carbon sort buttons below
      visible: isVisible(col),
      render: (value, type, row) => {
        if (type !== "display") return value;
        return renderers[col.key] ? renderers[col.key](value, row) : cmdb.text(value);
      },
    })),
  ];
  const offset = config.canEdit ? 1 : 0;
  const columnIndex = (key) => offset + config.columns.findIndex((c) => c.key === key);

  let sortState = { key: "name", dir: "asc" };
  let lastParams = null;

  const table = new DataTable("#devices-table", {
    serverSide: true,
    processing: false,
    orderCellsTop: true,
    titleRow: 0,
    autoWidth: false,
    pageLength: parseInt(localStorage.getItem(LENGTH_KEY), 10) || 25,
    order: [[columnIndex("name"), "asc"]],
    search: { search: config.q || "" },
    layout: { topStart: null, topEnd: null, bottomStart: null, bottomEnd: null },
    ajax: {
      url: "/api/devices",
      data: (params) => {
        // DataTables nests parameters; flatten them so FastAPI can read them as query args.
        const flat = {
          draw: params.draw,
          start: params.start,
          length: params.length,
          "search[value]": params.search.value,
        };
        params.columns.forEach((c, i) => {
          flat[`columns[${i}][data]`] = c.data || "";
          flat[`columns[${i}][search][value]`] = c.search.value || "";
        });
        flat["order[0][column]"] = columnIndex(sortState.key);
        flat["order[0][dir]"] = sortState.dir;
        Object.assign(flat, config.filters);
        lastParams = flat;
        return flat;
      },
    },
    columns,
    createdRow: (row, data) => {
      if (selected.has(String(data.id))) row.classList.add("cds--data-table--selected");
    },
    language: {
      emptyTable: "条件に合うデバイスはありません。",
      zeroRecords: "条件に合うデバイスはありません。",
      loadingRecords: "読み込み中…",
    },
  });

  // ---- Sorting (Carbon sort buttons in the header) ----
  function syncSortButtons() {
    document.querySelectorAll("#devices-table thead th[data-key]").forEach((th) => {
      const button = th.querySelector(".cds--table-sort");
      if (!button) return;
      const active = th.dataset.key === sortState.key;
      button.classList.toggle("cds--table-sort--active", active);
      button.classList.toggle("cds--table-sort--descending", active && sortState.dir === "desc");
      th.setAttribute("aria-sort", active ? (sortState.dir === "asc" ? "ascending" : "descending") : "none");
    });
  }
  document.querySelector("#devices-table thead").addEventListener("click", (e) => {
    const button = e.target.closest(".cds--table-sort");
    if (!button) return;
    const key = button.dataset.sort;
    sortState = key === sortState.key ? { key, dir: sortState.dir === "asc" ? "desc" : "asc" } : { key, dir: "asc" };
    syncSortButtons();
    table.draw();
  });
  syncSortButtons();

  // ---- Count, search and pagination ----
  const countEl = document.getElementById("table-count");
  const pager = document.getElementById("pagination");

  function renderPagination() {
    const info = table.page.info();
    const total = info.recordsDisplay;
    const pages = Math.max(info.pages, 1);
    const page = info.page + 1;
    const start = total ? info.start + 1 : 0;
    const end = info.end;
    const sizeOptions = PAGE_SIZES.map((n) => `<option value="${n}"${n === info.length ? " selected" : ""}>${n}</option>`).join("");
    const pageOptions = Array.from({ length: pages }, (_, i) => `<option value="${i}"${i + 1 === page ? " selected" : ""}>${i + 1}</option>`).join("");
    const select = (id, cls, label, options) =>
      `<div class="cds--select cds--select--inline ${cls}"><div class="cds--select-input--inline__wrapper"><div class="cds--select-input__wrapper">` +
      `<select id="${id}" class="cds--select-input" aria-label="${label}">${options}</select>${iconHtml("icon-chevron-down")}</div></div></div>`;
    pager.innerHTML =
      `<div class="cds--pagination cmdb-pagination" aria-label="ページ送り">` +
      `<div class="cds--pagination__left">` +
      `<label class="cds--pagination__text" for="pg-size">表示件数:</label>` +
      select("pg-size", "cds--select__item-count", "表示件数", sizeOptions) +
      `<span class="cds--pagination__text cds--pagination__items-count">${start}–${end} 件 / ${total} 件</span>` +
      `</div>` +
      `<div class="cds--pagination__right">` +
      select("pg-page", "cds--select__page-number", "ページ", pageOptions) +
      `<span class="cds--pagination__text">/ ${pages} ページ</span>` +
      `<div class="cds--pagination__control-buttons">` +
      `<button type="button" class="cds--btn cds--btn--ghost cds--btn--icon-only cds--pagination__button cds--pagination__button--backward${page <= 1 ? " cds--btn--disabled" : ""}" id="pg-prev" aria-label="前のページ" title="前のページ"${page <= 1 ? " disabled" : ""}>${iconHtml("icon-chevron-left")}</button>` +
      `<button type="button" class="cds--btn cds--btn--ghost cds--btn--icon-only cds--pagination__button cds--pagination__button--forward${page >= pages ? " cds--btn--disabled" : ""}" id="pg-next" aria-label="次のページ" title="次のページ"${page >= pages ? " disabled" : ""}>${iconHtml("icon-chevron-right")}</button>` +
      `</div></div></div>`;
    document.getElementById("pg-size").addEventListener("change", (e) => {
      const len = parseInt(e.target.value, 10);
      localStorage.setItem(LENGTH_KEY, len);
      table.page.len(len).draw();
    });
    document.getElementById("pg-page").addEventListener("change", (e) => table.page(parseInt(e.target.value, 10)).draw("page"));
    document.getElementById("pg-prev").addEventListener("click", () => table.page("previous").draw("page"));
    document.getElementById("pg-next").addEventListener("click", () => table.page("next").draw("page"));
  }

  table.on("draw.dt", () => {
    syncSortButtons(); // DataTables resets aria-sort on its header cells when it draws
    countEl.textContent = `${table.page.info().recordsDisplay} 件`;
    renderPagination();
  });

  const searchBox = document.getElementById("table-search");
  const searchClear = document.getElementById("table-search-clear");
  let searchTimer = null;
  searchBox.addEventListener("input", () => {
    searchClear.classList.toggle("cds--search-close--hidden", !searchBox.value);
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => table.search(searchBox.value).draw(), 350);
  });
  searchClear.addEventListener("click", () => {
    searchBox.value = "";
    searchClear.classList.add("cds--search-close--hidden");
    table.search("").draw();
    searchBox.focus();
  });

  // Per-column search inputs (second header row). Delegated: DataTables detaches the header
  // cells of hidden columns, so inputs for columns shown later are not in the DOM yet.
  let timer = null;
  document.addEventListener("input", (e) => {
    const input = e.target.closest(".cmdb-column-search input[data-column]");
    if (!input) return;
    clearTimeout(timer);
    timer = setTimeout(() => table.column(`${input.dataset.column}:name`).search(input.value).draw(), 350);
  });

  // ---- Column chooser (Carbon popover with checkboxes) ----
  document.querySelectorAll("#columns-menu input[data-column]").forEach((box) => {
    const col = table.column(`${box.dataset.column}:name`);
    box.checked = col.visible();
    box.addEventListener("change", () => {
      col.visible(box.checked);
      savedVisibility[box.dataset.column] = box.checked;
      localStorage.setItem(STORAGE_KEY, JSON.stringify(savedVisibility));
    });
  });
  document.getElementById("columns-reset").addEventListener("click", () => {
    localStorage.removeItem(STORAGE_KEY);
    config.columns.forEach((c) => {
      table.column(`${c.key}:name`).visible(c.visible);
      const box = document.getElementById(`col_${c.key}`);
      if (box) box.checked = c.visible;
      delete savedVisibility[c.key];
    });
  });

  // Export the current filter set (all pages) with the visible columns.
  document.getElementById("export-csv").addEventListener("click", (e) => {
    const params = lastParams;
    if (!params) return;
    e.preventDefault();
    const query = new URLSearchParams(params);
    ["start", "length", "draw"].forEach((k) => query.delete(k));
    const visible = config.columns.filter((c) => table.column(`${c.key}:name`).visible()).map((c) => c.key);
    query.set("visible", visible.join(","));
    window.location.href = `/devices/export.csv?${query.toString()}`;
  });

  // ---- Selection and bulk edit (Carbon batch actions + modal) ----
  if (config.canEdit) {
    const selectAll = document.getElementById("select-all");
    const batchBar = document.getElementById("batch-bar");
    const toolbarContent = document.getElementById("toolbar-content");
    const dialog = document.getElementById("bulk-modal");
    const fieldSelect = document.getElementById("bulk-field");
    const valueWrap = document.getElementById("bulk-value-wrap");
    const applyBtn = document.getElementById("bulk-apply");
    const errorEl = document.getElementById("bulk-error");
    const confirmBox = document.getElementById("bulk-confirm");

    function refreshSelectionUi() {
      const active = selected.size > 0;
      batchBar.classList.toggle("cds--batch-actions--active", active);
      batchBar.setAttribute("aria-hidden", active ? "false" : "true");
      batchBar.querySelectorAll("button").forEach((b) => (b.tabIndex = active ? 0 : -1));
      toolbarContent.setAttribute("aria-hidden", active ? "true" : "false");
      document.getElementById("batch-count").textContent = `${selected.size} 件選択中`;
      const boxes = [...document.querySelectorAll("#devices-table tbody .row-select")];
      boxes.forEach((b) => b.closest("tr").classList.toggle("cds--data-table--selected", b.checked));
      selectAll.checked = boxes.length > 0 && boxes.every((b) => b.checked);
      selectAll.indeterminate = !selectAll.checked && boxes.some((b) => b.checked);
    }

    document.getElementById("devices-table").addEventListener("change", (e) => {
      if (e.target.classList.contains("row-select")) {
        e.target.checked ? selected.add(e.target.value) : selected.delete(e.target.value);
        refreshSelectionUi();
      }
    });
    selectAll.addEventListener("change", () => {
      document.querySelectorAll("#devices-table tbody .row-select").forEach((box) => {
        box.checked = selectAll.checked;
        selectAll.checked ? selected.add(box.value) : selected.delete(box.value);
      });
      refreshSelectionUi();
    });
    document.getElementById("clear-selection").addEventListener("click", () => {
      selected.clear();
      document.querySelectorAll("#devices-table tbody .row-select").forEach((b) => (b.checked = false));
      refreshSelectionUi();
      searchBox.focus();
    });
    table.on("draw.dt", refreshSelectionUi);

    const currentField = () => config.bulkFields.find((f) => f.key === fieldSelect.value);

    function renderValueInput() {
      const field = currentField();
      let html;
      if (field && field.kind === "select") {
        const choices = field.options.map(([v, label]) => [v, label]);
        if (field.custom) choices.unshift(["", "(なし / クリア)"]);
        html = `<div class="cds--select"><div class="cds--select-input__wrapper"><select id="bulk-value" class="cds--select-input">` +
          choices.map(([v, label]) => `<option value="${escapeHtml(v)}">${escapeHtml(label)}</option>`).join("") +
          `</select>${iconHtml("icon-chevron-down")}</div></div>`;
      } else {
        const type = field && field.kind === "int" ? "number" : field && field.kind === "date" ? "date" : "text";
        const extra = type === "number" ? ' min="0" step="1"' : ` maxlength="${field ? field.max_len : 1000}"`;
        html = `<div class="cds--text-input__field-wrapper"><input id="bulk-value" type="${type}" class="cds--text-input" placeholder="空欄で値をクリア"${extra}></div>`;
      }
      valueWrap.innerHTML = html;
    }

    // Saving takes two presses: the first shows what will change, the second applies it.
    function resetConfirm() {
      confirmBox.classList.add("cmdb-hidden");
      applyBtn.textContent = "変更を保存";
      delete applyBtn.dataset.confirm;
    }
    fieldSelect.addEventListener("change", () => { renderValueInput(); resetConfirm(); });
    valueWrap.addEventListener("input", resetConfirm);
    valueWrap.addEventListener("change", resetConfirm);

    document.getElementById("bulk-edit").addEventListener("click", () => {
      document.getElementById("bulk-target-count").textContent = selected.size;
      errorEl.textContent = "";
      renderValueInput();
      resetConfirm();
      cmdb.openDialog(dialog);
    });

    applyBtn.addEventListener("click", async () => {
      const field = currentField();
      const input = document.getElementById("bulk-value");
      const value = input.value;
      const shown = input.tagName === "SELECT" ? input.selectedOptions[0].textContent : value;
      const label = value === "" ? "（空欄）" : shown;
      const summary = `${selected.size} 台の「${field.label}」を ${label} に変更します。`;
      if (applyBtn.dataset.confirm !== summary) {
        confirmBox.querySelector(".cds--inline-notification__title").textContent = summary;
        let sub = confirmBox.querySelector(".cds--inline-notification__subtitle");
        if (!sub) {
          sub = document.createElement("div");
          sub.className = "cds--inline-notification__subtitle";
          confirmBox.querySelector(".cds--inline-notification__text-wrapper").appendChild(sub);
        }
        sub.textContent = "よろしければ「確定して保存」を押してください。";
        confirmBox.classList.remove("cmdb-hidden");
        applyBtn.textContent = "確定して保存";
        applyBtn.dataset.confirm = summary;
        return;
      }
      applyBtn.disabled = true;
      errorEl.textContent = "";
      try {
        const result = await cmdb.postJSON("/api/devices/bulk/fields", {
          field: field.key,
          value,
          device_ids: [...selected].map(Number),
        });
        let message = `更新 ${result.updated} 台`;
        if (result.unchanged) message += ` / 変更なし ${result.unchanged} 台`;
        if (result.failed.length) {
          message += ` / 失敗 ${result.failed.length} 台`;
          errorEl.textContent = result.failed.slice(0, 5).map((f) => `ID ${f.id}: ${f.error}`).join("\n");
          cmdb.toast(message, "warning");
        } else {
          cmdb.closeDialog(dialog);
          resetConfirm();
          cmdb.toast(message);
          selected.clear();
        }
        table.ajax.reload(null, false);
      } catch (err) {
        errorEl.textContent = err.message;
      } finally {
        applyBtn.disabled = false;
      }
    });
  }

  // Filters: dropdowns apply on change, text fields on Enter; empty fields are left out of the URL.
  const applyFilters = (form) => {
    [...form.elements].forEach((el) => { if (el.name && !el.value) el.disabled = true; });
    form.submit();
  };
  document.querySelectorAll(".filter-select").forEach((sel) => {
    sel.addEventListener("change", () => applyFilters(sel.form));
  });
  document.querySelectorAll('#filter-form input[type="text"], #filter-form input:not([type])').forEach((input) => {
    input.addEventListener("keydown", (e) => {
      // isComposing: Enter that only confirms Japanese input must not apply the filter.
      if (e.key !== "Enter" || e.isComposing) return;
      e.preventDefault();
      applyFilters(input.form);
    });
  });

  // Remove one active filter chip.
  document.querySelectorAll(".remove-filter").forEach((button) => {
    button.addEventListener("click", () => {
      const url = new URL(window.location.href);
      url.searchParams.delete(button.dataset.key);
      window.location.href = url.toString();
    });
  });
})();
