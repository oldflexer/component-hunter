import api from "../api.js";

export const diagnostics = {
  async render(container, api) {
    container.innerHTML = `
      <h1><i class="fas fa-hospital"></i> Диагностика системы</h1>
      <div class="grid grid-cols-3">
        <div class="card">
          <h3>База данных</h3>
          <div id="db-status" class="card">Загрузка...</div>
        </div>
        <div class="card">
          <h3>Диск</h3>
          <div id="disk-status" class="card">Загрузка...</div>
        </div>
        <div class="card">
          <h3>Целостность SQLite</h3>
          <div id="integrity-status" class="card">Загрузка...</div>
        </div>
      </div>
      <div class="card" style="margin-top: 1rem;">
        <h3>Временная метка</h3>
        <div id="timestamp" class="card">—</div>
      </div>
    `;

    try {
      const data = await api.getSystemDiagnostics();
      document.getElementById("timestamp").textContent = data.timestamp || "—";

      // Database
      const dbEl = document.getElementById("db-status");
      const db = data.database || {};
      if (db.status === "ok") {
        const tables = db.tables || {};
        dbEl.innerHTML = `
          <span style="color: var(--success);">● OK</span><br>
          Товары: ${tables.products || 0}<br>
          Модели: ${tables.models || 0}<br>
          Типы: ${tables.product_types || 0}<br>
          Изменения: ${tables.changelog || 0}
        `;
      } else {
        dbEl.innerHTML = `<span style="color: var(--error);">● ОШИБКА</span><br>${db.error || "—"}`;
      }

      // Disk
      const diskEl = document.getElementById("disk-status");
      const disk = data.disk || {};
      if (disk.status === "ok") {
        diskEl.innerHTML = `
          <span style="color: var(--success);">● OK</span><br>
          Всего: ${(disk.total_bytes / 1e9).toFixed(2)} ГБ<br>
          Использовано: ${(disk.used_bytes / 1e9).toFixed(2)} ГБ<br>
          Свободно: ${(disk.free_bytes / 1e9).toFixed(2)} ГБ<br>
          Свободно: ${disk.free_percent}%
        `;
      } else {
        diskEl.innerHTML = `<span style="color: var(--error);">● ОШИБКА</span><br>${disk.error || "—"}`;
      }

      // Integrity
      const integrityEl = document.getElementById("integrity-status");
      const integrity = data.sqlite_integrity || {};
      if (integrity.status === "ok") {
        integrityEl.innerHTML =
          "<span style=\"color: var(--success);\">● OK</span><br>Целостность подтверждена";
      } else {
        integrityEl.innerHTML = `<span style="color: var(--error);">● ОШИБКА</span><br>${integrity.error || "—"}`;
      }
    } catch (e) {
      window.app.showAlert(container, `Ошибка загрузки диагностики: ${e.message}`);
    }
  },
};

window.app.pages.diagnostics = diagnostics;
