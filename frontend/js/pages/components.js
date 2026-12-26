import api from "../api.js";

export const components = {
  async render(container, api) {
    container.innerHTML = `
      <h1><i class="fas fa-table"></i> Компоненты</h1>
      <div class="card" style="margin-bottom: 1rem;">
        <select id="component-type-select" style="width: auto; display: inline-block; margin-right: 1rem;"></select>
        <button class="btn" id="refresh-btn"><i class="fas fa-refresh"></i> Обновить</button>
      </div>
      <div id="components-loading" class="card">
        <div class="spinner"></div> Загрузка...
      </div>
      <div id="components-content" class="hidden">
        <div id="components-table-container"></div>
      </div>
    `;

    const typeSelect = document.getElementById("component-type-select");
    const loading = document.getElementById("components-loading");
    const content = document.getElementById("components-content");
    const tableContainer = document.getElementById("components-table-container");
    const refreshBtn = document.getElementById("refresh-btn");

    let currentType = null;

    // Загрузить типы
    try {
      const types = await api.getComponentTypes();
      typeSelect.innerHTML = types
        .map((t) => `<option value="${t.name}">${t.name}</option>`)
        .join("");
      currentType = types[0]?.name;
      if (currentType) {
        typeSelect.value = currentType;
      }
    } catch (e) {
      window.app.showAlert(container, `Ошибка загрузки типов: ${e.message}`);
    }

    typeSelect.addEventListener("change", (e) => {
      currentType = e.target.value;
      loadComponents();
    });

    refreshBtn.addEventListener("click", loadComponents);

    async function loadComponents() {
      if (!currentType) {
        return;
      }
      loading.classList.remove("hidden");
      content.classList.add("hidden");
      try {
        const data = await api.getComponents(currentType);
        const components = data.components;
        renderTable(components);
        loading.classList.add("hidden");
        content.classList.remove("hidden");
      } catch (e) {
        loading.classList.add("hidden");
        window.app.showAlert(container, `Ошибка загрузки компонентов: ${e.message}`);
      }
    }

    function renderTable(data) {
      if (!data || data.length === 0) {
        tableContainer.innerHTML = "<p>Нет данных для этого типа компонентов.</p>";
        return;
      }

      const headers = ["Название", "Модель", "Цена (₽)", "Балл", "Benefit", "Сокет", "Действие"];
      let html = `<table><thead><tr>${headers.map((h) => `<th>${h}</th>`).join("")}</tr></thead><tbody>`;

      for (const item of data) {
        html += `
          <tr>
            <td>${item.product_name || "—"}</td>
            <td>${item.component_name || "—"}</td>
            <td>${window.app.formatPrice(item.product_price)}</td>
            <td>${item.score ? Math.round(item.score) : "—"}</td>
            <td>${item.benefit ? item.benefit.toFixed(4) : "—"}</td>
            <td>${item.socket || "—"}</td>
            <td><button class="btn btn-secondary btn-sm" onclick="viewComponent('${currentType}', ${item.product_id})">Подробнее</button></td>
          </tr>
        `;
      }
      html += "</tbody></table>";
      tableContainer.innerHTML = html;
    }

    window.viewComponent = (type, id) => {
      // Можно добавить модальное окно с деталями
      alert(`Детали компонента: ${type} / ${id}`);
    };

    loadComponents();
  },
};

window.app.pages.components = components;
