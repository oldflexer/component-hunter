import api from "../api.js";

export const tables = {
  async render(container, api) {
    container.innerHTML = `
      <h1><i class="fas fa-database"></i> Таблицы БД</h1>
      <div class="card" style="margin-bottom: 1rem;">
        <select id="table-select" style="width: auto;"></select>
        <button class="btn btn-secondary" id="btn-refresh-tables">Обновить таблицы</button>
        <button class="btn btn-secondary" id="btn-refresh-data">Обновить данные</button>
      </div>
      <div id="tables-loading" class="card">
        <div class="spinner"></div> Загрузка...
      </div>
      <div id="tables-content" class="hidden">
        <div id="tables-info"></div>
        <div id="tables-data"></div>
      </div>
    `;

    const tableSelect = document.getElementById("table-select");
    const loading = document.getElementById("tables-loading");
    const content = document.getElementById("tables-content");
    const info = document.getElementById("tables-info");
    const data = document.getElementById("tables-data");
    const btnRefreshTables = document.getElementById("btn-refresh-tables");
    const btnRefreshData = document.getElementById("btn-refresh-data");

    let currentTable = null;

    btnRefreshTables.addEventListener("click", loadTables);
    btnRefreshData.addEventListener("click", loadData);
    tableSelect.addEventListener("change", (e) => {
      currentTable = e.target.value;
      loadData();
    });

    async function loadTables() {
      try {
        const tables = await api.getTables();
        tableSelect.innerHTML = tables.map((t) => `<option value="${t}">${t}</option>`).join("");
        currentTable = tables[0] || null;
        if (currentTable) {
          tableSelect.value = currentTable;
        }
        loadData();
      } catch (e) {
        window.app.showAlert(container, `Ошибка загрузки таблиц: ${e.message}`);
      }
    }

    async function loadData() {
      if (!currentTable) {
        return;
      }
      loading.classList.remove("hidden");
      content.classList.add("hidden");
      try {
        const [countResp, dataResp] = await Promise.all([
          api.getTableCount(currentTable),
          api.getTableData(currentTable, 50, 0),
        ]);
        info.innerHTML = `<p>Таблица: <strong>${currentTable}</strong> · Всего записей: <strong>${countResp.count}</strong></p>`;
        renderTable(dataResp);
        loading.classList.add("hidden");
        content.classList.remove("hidden");
      } catch (e) {
        loading.classList.add("hidden");
        window.app.showAlert(container, `Ошибка загрузки данных: ${e.message}`);
      }
    }

    function renderTable(rows) {
      if (!rows || rows.length === 0) {
        data.innerHTML = "<p>Нет данных.</p>";
        return;
      }
      const cols = Object.keys(rows[0]);
      let html = `<table><thead><tr>${cols.map((c) => `<th>${c}</th>`).join("")}</tr></thead><tbody>`;
      for (const row of rows) {
        html += `<tr>${cols.map((c) => `<td>${row[c] !== null ? row[c] : "—"}</td>`).join("")}</tr>`;
      }
      html += "</tbody></table>";
      data.innerHTML = html;
    }

    loadTables();
  },
};

window.app.pages.tables = tables;
