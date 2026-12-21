/* Device detail: tabs, component tables and field editing ("CMDB Console" layout). */
(function () {
  "use strict";

  const panelsEl = document.getElementById("device-panels");
  const deviceId = panelsEl.dataset.deviceId;
  const sectionTabs = JSON.parse(panelsEl.dataset.sectionTabs || "{}");
  const tabs = [...document.querySelectorAll(".cds-tab")];

  // ---- Component tables: paging and search only where there are many rows ----
  const initialised = new WeakSet();
  function initTables(root) {
    root.querySelectorAll("table.js-datatable").forEach((table) => {
      if (initialised.has(table)) return;
      initialised.add(table);
      new DataTable(table, {
        pageLength: 25,
        lengthMenu: [10, 25, 50, 100, -1],
        order: [],
        autoWidth: false,
        layout: { topStart: null, topEnd: "search", bottomStart: ["pageLength", "info"], bottomEnd: "paging" },
        language: {
          search: "",
          searchPlaceholder: "この表を検索",
          lengthMenu: "表示件数 _MENU_",
          info: "_START_〜_END_ 件 / _TOTAL_ 件",
          infoEmpty: "0 件",
          infoFiltered: "（全 _MAX_ 件から絞り込み）",
          zeroRecords: "該当する行はありません。",
          paginate: { first: "«", previous: "‹", next: "›", last: "»" },
          lengthLabels: { "-1": "すべて" },
        },
      });
    });
  }

  // ---- Tabs ----
  function showTab(key, focus) {
    const tab = tabs.find((t) => t.dataset.tab === key && !t.disabled);
    if (!tab) return false;
    tabs.forEach((t) => {
      const on = t === tab;
      t.setAttribute("aria-selected", on ? "true" : "false");
      t.tabIndex = on ? 0 : -1;
      document.getElementById(t.getAttribute("aria-controls")).hidden = !on;
    });
    const panel = document.getElementById(tab.getAttribute("aria-controls"));
    initTables(panel);
    if (focus) tab.focus();
    return true;
  }

  tabs.forEach((tab, i) => {
    tab.tabIndex = tab.getAttribute("aria-selected") === "true" ? 0 : -1;
    tab.addEventListener("click", () => {
      showTab(tab.dataset.tab);
      history.replaceState(null, "", `#${tab.dataset.tab}`);
    });
    tab.addEventListener("keydown", (e) => {
      if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
      const enabled = tabs.filter((t) => !t.disabled);
      const idx = enabled.indexOf(tab);
      const next = enabled[(idx + (e.key === "ArrowRight" ? 1 : enabled.length - 1)) % enabled.length];
      showTab(next.dataset.tab, true);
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
  initTables(document.querySelector(".cds-tabpanel:not([hidden])"));

  // ---- Edit mode: shows every field's pencil button ----
  const editModeBtn = document.getElementById("edit-mode");
  if (editModeBtn) {
    editModeBtn.addEventListener("click", () => {
      const on = !document.body.classList.contains("cds-edit-mode");
      document.body.classList.toggle("cds-edit-mode", on);
      editModeBtn.setAttribute("aria-pressed", on ? "true" : "false");
      editModeBtn.textContent = on ? "編集を終了" : "編集";
    });
  }

  // ---- Field editing ----
  function displayHtml(box, value, input) {
    if (value === "" || value === null || value === undefined) {
      const unset = box.dataset.unset;
      return unset ? `<span class="cds-unset">${cmdb.escapeHtml(unset)}</span>` : '<span class="cds-muted">—</span>';
    }
    let shown = value;
    if (input.tagName === "SELECT") {
      const opt = [...input.options].find((o) => o.value === value);
      if (opt) shown = opt.textContent;
    }
    return box.dataset.mono ? cmdb.mono(shown) : cmdb.escapeHtml(shown);
  }

  function setEditing(box, editing) {
    const input = box.querySelector(".field-input");
    box.querySelector(".field-display").classList.toggle("d-none", editing);
    box.querySelector(".field-editor").classList.toggle("d-none", !editing);
    box.querySelector(".field-actions").classList.toggle("d-none", editing);
    const error = box.parentElement.querySelector(".field-error");
    error.textContent = "";
    input.classList.remove("is-invalid");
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
      const label = box.closest("tr").querySelector("th").textContent.trim();
      cmdb.toast(`${label} を更新しました。`);
      if (result.reload) {
        // The value also appears in the page header, the tiles or the notification.
        setTimeout(() => window.location.reload(), 600);
      }
    } catch (err) {
      input.classList.add("is-invalid");
      box.parentElement.querySelector(".field-error").textContent = err.message;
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
      if (e.key === "Enter") {
        e.preventDefault();
        save(box);
      } else if (e.key === "Escape") {
        cancel();
      }
    });
  });
})();
