import api from "../api.js";

export const product_status = {
  async render(container, api) {
    container.innerHTML = `
      <h1><i class="fas fa-tag"></i> Статус товаров</h1>
      <div id="product-status-loading" class="card">
        <div class="spinner"></div> Загрузка...
      </div>
      <div id="product-status-content" class="hidden">
        <div id="product-status-table"></div>
      </div>
    `;

    const loading = document.getElementById("product-status-loading");
    const content = document.getElementById("product-status-content");
    const tableEl = document.getElementById("product-status-table");

    async function loadStatuses() {
      try {
        loading.classList.remove("hidden");
        content.classList.add("hidden");
        const statuses = await api.getProductStatuses();
        renderStatuses(statuses);
        loading.classList.add("hidden");
        content.classList.remove("hidden");
      } catch (e) {
        window.app.showAlert(container, `Ошибка загрузки статусов: ${e.message}`);
        loading.classList.add("hidden");
      }
    }

    function renderStatuses(statuses) {
      if (!statuses || statuses.length === 0) {
        tableEl.innerHTML = "<p>Нет товаров.</p>";
        return;
      }
      let html = `<table>
        <thead><tr><th>Название</th><th>Статус</th><th>Действие</th></tr></thead>
        <tbody>`;
      for (const p of statuses) {
        const activeClass = p.is_active ? "badge-success" : "badge-error";
        const activeText = p.is_active ? "Активен" : "Не активен";
        html += `
          <tr>
            <td>${p.name || "—"}</td>
            <td><span class="badge ${activeClass}">${activeText}</span></td>
            <td>
              <button class="btn btn-secondary btn-sm" onclick="toggleStatus(${p.id}, ${!p.is_active})">
                ${p.is_active ? "Архивировать" : "Восстановить"}
              </button>
            </td>
          </tr>
        `;
      }
      html += "</tbody></table>";
      tableEl.innerHTML = html;
    }

    window.toggleStatus = async (id, isActive) => {
      try {
        await api.updateProductStatus(id, isActive);
        loadStatuses();
      } catch (e) {
        window.app.showAlert(container, `Ошибка обновления статуса: ${e.message}`);
      }
    };

    loadStatuses();
  },
};

window.app.pages.product_status = product_status;
