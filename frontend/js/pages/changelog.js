import api from "../api.js";

export const changelog = {
  async render(container, api) {
    container.innerHTML = `
      <h1><i class="fas fa-history"></i> История изменений</h1>
      <div class="card" style="margin-bottom: 1rem;">
        <select id="cl-table" style="width: auto; display: inline-block; margin-right: 1rem;"></select>
        <select id="cl-action" style="width: auto; display: inline-block; margin-right: 1rem;"></select>
        <select id="cl-limit" style="width: auto; display: inline-block; margin-right: 1rem;">
          <option value="50">50</option><option value="100" selected>100</option>
          <option value="200">200</option><option value="500">500</option>
        </select>
        <button class="btn btn-secondary" id="btn-refresh-cl">Обновить</button>
      </div>
      <div id="changelog-loading" class="card">
        <div class="spinner"></div> Загрузка...
      </div>
      <div id="changelog-content" class="hidden">
        <div id="changelog-table"></div>
      </div>
    `;

    const tableSelect = document.getElementById("cl-table");
    const actionSelect = document.getElementById("cl-action");
    const limitSelect = document.getElementById("cl-limit");
    const btnRefresh = document.getElementById("btn-refresh-cl");
    const loading = document.getElementById("changelog-loading");
    const content = document.getElementById("changelog-content");
    const tableEl = document.getElementById("changelog-table");

    btnRefresh.addEventListener("click", loadLog);
    tableSelect.addEventListener("change", loadLog);
    actionSelect.addEventListener("change", loadLog);
    limitSelect.addEventListener("change", loadLog);

    async function loadFilters() {
      try {
        const [tables, actions] = await Promise.all([api.getLogTables(), api.getLogActions()]);
        tableSelect.innerHTML =
          "<option value=\"\">Все таблицы</option>" +
          tables.map((t) => `<option value="${t}">${t}</option>`).join("");
        actionSelect.innerHTML =
          "<option value=\"\">Все действия</option>" +
          actions.map((a) => `<option value="${a}">${a}</option>`).join("");
      } catch (e) {
        window.app.showAlert(container, `Ошибка загрузки фильтров: ${e.message}`);
      }
    }

    async function loadLog() {
      loading.classList.remove("hidden");
      content.classList.add("hidden");
      try {
        const logs = await api.getChangeLog(
          tableSelect.value || undefined,
          actionSelect.value || undefined,
          parseInt(limitSelect.value)
        );
        renderLogs(logs);
        loading.classList.add("hidden");
        content.classList.remove("hidden");
      } catch (e) {
        loading.classList.add("hidden");
        window.app.showAlert(container, `Ошибка загрузки лога: ${e.message}`);
      }
    }

    function renderLogs(logs) {
      if (!logs || logs.length === 0) {
        tableEl.innerHTML = "<p>Нет записей в аудит-логе.</p>";
        return;
      }
      let html =
        "<table><thead><tr><th>Время</th><th>Таблица</th><th>ID</th><th>Действие</th><th>Изменения</th></tr></thead><tbody>";
      for (const log of logs) {
        const changedFields = log.new_values
          ? Object.keys(log.new_values).join(", ")
          : log.old_values
            ? Object.keys(log.old_values).join(", ")
            : "—";
        html += `<tr>
          <td>${log.changed_at || "—"}</td>
          <td>${log.table_name}</td>
          <td>${log.record_id}</td>
          <td><span class="badge badge-${log.action === "INSERT" ? "success" : log.action === "UPDATE" ? "warning" : "error"}">${log.action}</span></td>
          <td>${changedFields}</td>
        </tr>`;
      }
      html += "</tbody></table>";
      tableEl.innerHTML = html;
    }

    loadFilters();
    loadLog();
  },
};

window.app.pages.changelog = changelog;
