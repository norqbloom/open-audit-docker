/* Device detail: show/hide section panels like Open-AudIT's device page. */
(function () {
  "use strict";

  const initialised = new WeakSet();

  function initTables(panel) {
    panel.querySelectorAll("table.component-table").forEach((table) => {
      if (initialised.has(table)) return;
      initialised.add(table);
      new DataTable(table, {
        pageLength: 50,
        lengthMenu: [10, 25, 50, 100, -1],
        order: [[0, "asc"]],
        autoWidth: false,
        language: { lengthMenu: "_MENU_ entries per page" },
      });
    });
  }

  function panelFor(key) {
    return document.getElementById(`panel-${key}`);
  }

  function showPanel(key, scroll) {
    const panel = panelFor(key);
    if (!panel) return;
    panel.classList.remove("d-none");
    initTables(panel);
    if (scroll) panel.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function togglePanel(key) {
    const panel = panelFor(key);
    if (!panel) return;
    if (panel.classList.contains("d-none")) {
      showPanel(key, true);
      history.replaceState(null, "", `#${key}`);
    } else {
      panel.classList.add("d-none");
    }
  }

  document.querySelectorAll(".section-toggle").forEach((link) => {
    link.addEventListener("click", (e) => {
      e.preventDefault();
      togglePanel(link.dataset.section);
    });
  });

  document.querySelectorAll(".panel-close").forEach((btn) => {
    btn.addEventListener("click", () => panelFor(btn.dataset.section).classList.add("d-none"));
  });

  // Open the section named in the URL hash (e.g. /devices/12#disk) and expand its menu group.
  const hashKey = decodeURIComponent(window.location.hash.replace(/^#/, ""));
  if (hashKey && panelFor(hashKey)) {
    showPanel(hashKey, true);
    const link = document.querySelector(`.section-toggle[data-section="${CSS.escape(hashKey)}"]`);
    const group = link && link.closest(".accordion-collapse");
    if (group && !group.classList.contains("show")) {
      bootstrap.Collapse.getOrCreateInstance(group).show();
    }
  }
  showPanel("summary", false);

  // ---- Field editing (standard device attributes and custom fields) ----
  const deviceId = document.getElementById("device-panels").dataset.deviceId;

  function setEditing(box, editing) {
    const input = box.querySelector(".field-input");
    input.disabled = !editing;
    box.querySelector(".field-edit").classList.toggle("d-none", editing);
    box.querySelector(".field-save").classList.toggle("d-none", !editing);
    box.querySelector(".field-cancel").classList.toggle("d-none", !editing);
    box.querySelector(".field-error").textContent = "";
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
      setEditing(box, false);
      cmdb.toast(`${box.querySelector("label").textContent} を更新しました。`);
      if (result.reload) {
        // Name, organisation and location also appear elsewhere on the page.
        setTimeout(() => window.location.reload(), 600);
      }
    } catch (err) {
      input.classList.add("is-invalid");
      box.querySelector(".field-error").textContent = err.message;
      cmdb.toast(`更新できませんでした: ${err.message}`, "error");
    } finally {
      saveBtn.disabled = false;
    }
  }

  document.querySelectorAll(".oa-editable").forEach((box) => {
    const input = box.querySelector(".field-input");
    box.querySelector(".field-edit").addEventListener("click", () => setEditing(box, true));
    box.querySelector(".field-cancel").addEventListener("click", () => {
      input.value = box.dataset.original;
      setEditing(box, false);
    });
    box.querySelector(".field-save").addEventListener("click", () => save(box));
    input.addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        save(box);
      } else if (e.key === "Escape") {
        input.value = box.dataset.original;
        setEditing(box, false);
      }
    });
  });
})();
