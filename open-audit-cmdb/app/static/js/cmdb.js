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

  function toast(message, kind) {
    const el = document.getElementById("cmdb-toast");
    if (!el) {
      window.alert(message);
      return;
    }
    el.classList.remove("text-bg-success", "text-bg-danger", "text-bg-warning");
    el.classList.add(kind === "error" ? "text-bg-danger" : kind === "warning" ? "text-bg-warning" : "text-bg-success");
    el.querySelector(".toast-body").textContent = message;
    bootstrap.Toast.getOrCreateInstance(el, { delay: kind === "error" ? 8000 : 4000 }).show();
  }

  return { postJSON, toast };
})();
