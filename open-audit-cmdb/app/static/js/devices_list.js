/* Device list: DataTables with server-side paging, sorting and searching. */
(function () {
  "use strict";

  const config = JSON.parse(document.getElementById("devices-config").textContent);
  const STORAGE_KEY = "cmdb.devices.columns.v1";
  const LENGTH_KEY = "cmdb.devices.pageLength";

  const escapeHtml = cmdb.escapeHtml;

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
    name: (value, row) => `<a href="/devices/${encodeURIComponent(row.id)}">${escapeHtml(value || "(no name)")}</a>`,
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
    searchable: false,
    className: "cds-select-cell",
    render: (_, type, row) =>
      type === "display"
        ? `<input class="form-check-input row-select" type="checkbox" value="${escapeHtml(row.id)}"` +
          `${selected.has(String(row.id)) ? " checked" : ""} aria-label="${escapeHtml(row.name)} を選択">`
        : "",
  };

  const columns = [
    ...(config.canEdit ? [selectColumn] : []),
    ...config.columns.map((col) => ({
      data: col.key,
      name: col.key,
      title: col.label,
      orderable: col.orderable,
      searchable: col.searchable,
      visible: isVisible(col),
      className: col.key === "icon" ? "text-center" : "",
      render: (value, type, row) => {
        if (type !== "display") return value;
        return renderers[col.key] ? renderers[col.key](value, row) : cmdb.text(value);
      },
    })),
  ];

  let lastParams = null;
  const firstDataIndex = config.canEdit ? 1 : 0;
  const nameIndex = firstDataIndex + config.columns.findIndex((c) => c.key === "name");

  const table = new DataTable("#devices-table", {
    serverSide: true,
    processing: true,
    orderCellsTop: true,
    titleRow: 0,
    autoWidth: false,
    pageLength: parseInt(localStorage.getItem(LENGTH_KEY), 10) || 25,
    lengthMenu: [10, 25, 50, 100, 500],
    order: [[nameIndex, "asc"]],
    search: { search: config.q || "" },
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
        params.order.forEach((o, i) => {
          flat[`order[${i}][column]`] = o.column;
          flat[`order[${i}][dir]`] = o.dir;
        });
        Object.assign(flat, config.filters);
        lastParams = flat;
        return flat;
      },
    },
    columns,
    // Search box lives in the table toolbar; DataTables only draws the table and the pagination.
    layout: { topStart: null, topEnd: null, bottomStart: ["pageLength", "info"], bottomEnd: "paging" },
    createdRow: (row, data) => {
      if (selected.has(String(data.id))) row.classList.add("is-selected");
    },
    language: {
      lengthMenu: "表示件数 _MENU_",
      info: "_START_〜_END_ 件 / _TOTAL_ 件",
      infoEmpty: "0 件",
      infoFiltered: "（全 _MAX_ 件から絞り込み）",
      processing: "読み込み中…",
      emptyTable: "条件に合うデバイスはありません。",
      zeroRecords: "条件に合うデバイスはありません。",
      paginate: { first: "«", previous: "‹", next: "›", last: "»" },
      aria: { paginate: { first: "最初のページ", previous: "前のページ", next: "次のページ", last: "最後のページ" } },
    },
  });

  // Toolbar: device count and the search box.
  const countEl = document.getElementById("table-count");
  table.on("draw.dt", () => {
    const info = table.page.info();
    countEl.textContent = `${info.recordsDisplay} 件`;
  });
  const searchBox = document.getElementById("table-search");
  let searchTimer = null;
  searchBox.addEventListener("input", () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => table.search(searchBox.value).draw(), 350);
  });

  // Filter dropdowns apply on change.
  document.querySelectorAll(".filter-select").forEach((sel) => {
    sel.addEventListener("change", () => {
      [...sel.form.elements].forEach((el) => { if (el.name && !el.value) el.disabled = true; });
      sel.form.submit();
    });
  });

  table.on("length.dt", (_, __, len) => localStorage.setItem(LENGTH_KEY, len));

  // Per-column search inputs (second header row).
  // Delegated: DataTables detaches header cells of hidden columns, so inputs for columns
  // shown later via the column chooser are not in the DOM yet at this point.
  let timer = null;
  document.addEventListener("input", (e) => {
    const input = e.target.closest(".oa-column-search input[data-column]");
    if (!input) return;
    clearTimeout(timer);
    timer = setTimeout(() => {
      table.column(`${input.dataset.column}:name`).search(input.value).draw();
    }, 350);
  });

  // Column chooser.
  document.querySelectorAll(".column-toggle").forEach((box) => {
    const col = table.column(`${box.value}:name`);
    box.checked = col.visible();
    box.addEventListener("change", () => {
      col.visible(box.checked);
      savedVisibility[box.value] = box.checked;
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
    query.delete("start");
    query.delete("length");
    query.delete("draw");
    const visible = config.columns
      .filter((c) => table.column(`${c.key}:name`).visible())
      .map((c) => c.key);
    query.set("visible", visible.join(","));
    window.location.href = `/devices/export.csv?${query.toString()}`;
  });

  // ---- Bulk edit (device attributes and custom fields) ----
  if (config.canEdit) {
    const bulkBtn = document.getElementById("bulk-edit");
    const selectAll = document.getElementById("select-all");
    const modalEl = document.getElementById("bulk-modal");
    const modal = new bootstrap.Modal(modalEl);
    const fieldSelect = document.getElementById("bulk-field");
    const valueWrap = document.getElementById("bulk-value-wrap");
    const applyBtn = document.getElementById("bulk-apply");
    const errorEl = document.getElementById("bulk-error");

    const toolbar = document.getElementById("table-toolbar");
    const batchBar = document.getElementById("batch-bar");
    function refreshSelectionUi() {
      batchBar.classList.toggle("d-none", selected.size === 0);
      toolbar.classList.toggle("d-none", selected.size > 0);
      document.getElementById("batch-count").textContent = `${selected.size} 件選択中`;
      document.querySelectorAll("#devices-table tbody .row-select").forEach((b) => {
        b.closest("tr").classList.toggle("is-selected", b.checked);
      });
      const boxes = [...document.querySelectorAll("#devices-table tbody .row-select")];
      selectAll.checked = boxes.length > 0 && boxes.every((b) => b.checked);
      selectAll.indeterminate = !selectAll.checked && boxes.some((b) => b.checked);
    }

    document.getElementById("devices-table").addEventListener("change", (e) => {
      if (e.target.classList.contains("row-select")) {
        e.target.checked ? selected.add(e.target.value) : selected.delete(e.target.value);
        refreshSelectionUi();
      }
    });
    selectAll.addEventListener("click", (e) => e.stopPropagation());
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
    });
    table.on("draw.dt", refreshSelectionUi);

    const currentField = () => config.bulkFields.find((f) => f.key === fieldSelect.value);

    function renderValueInput() {
      const field = currentField();
      valueWrap.replaceChildren();
      let input;
      if (field && field.kind === "select") {
        input = document.createElement("select");
        input.className = "cds-field";
        const choices = field.options.map(([v, label]) => [v, label]);
        if (field.custom) choices.unshift(["", "(none / clear)"]);
        choices.forEach(([v, label]) => {
          const opt = document.createElement("option");
          opt.value = v;
          opt.textContent = label;
          input.appendChild(opt);
        });
      } else {
        input = document.createElement("input");
        input.className = "cds-field";
        if (field && field.kind === "int") {
          input.type = "number";
          input.min = "0";
          input.step = "1";
        } else {
          input.type = field && field.kind === "date" ? "date" : "text";
          input.maxLength = field ? field.max_len : 1000;
        }
        input.placeholder = "空欄で値をクリア";
      }
      input.id = "bulk-value";
      valueWrap.appendChild(input);
    }
    // Saving takes two presses: the first shows what will change, the second applies it.
    const confirmBox = document.getElementById("bulk-confirm");
    function resetConfirm() {
      confirmBox.classList.add("d-none");
      applyBtn.textContent = "変更を保存";
      delete applyBtn.dataset.confirm;
    }
    fieldSelect.addEventListener("change", () => { renderValueInput(); resetConfirm(); });
    valueWrap.addEventListener("input", resetConfirm);
    valueWrap.addEventListener("change", resetConfirm);

    bulkBtn.addEventListener("click", () => {
      document.getElementById("bulk-target-count").textContent = selected.size;
      errorEl.textContent = "";
      renderValueInput();
      resetConfirm();
      modal.show();
    });

    applyBtn.addEventListener("click", async () => {
      const field = currentField();
      const input = document.getElementById("bulk-value");
      const value = input.value;
      const shown = input.tagName === "SELECT" ? input.selectedOptions[0].textContent : value;
      const label = value === "" ? "（空欄）" : shown;
      const summary = `${selected.size} 台の「${field.label}」を ${label} に変更します。`;
      if (applyBtn.dataset.confirm !== summary) {
        document.getElementById("bulk-confirm-text").textContent = `${summary}よろしければ「確定して保存」を押してください。`;
        confirmBox.classList.remove("d-none");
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
          modal.hide();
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

  // Remove one active filter chip.
  document.querySelectorAll(".remove-filter").forEach((link) => {
    link.addEventListener("click", (e) => {
      e.preventDefault();
      const url = new URL(window.location.href);
      url.searchParams.delete(link.dataset.key);
      window.location.href = url.toString();
    });
  });
})();
