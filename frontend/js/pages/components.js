import api from "../api.js";

export const components = {
  async render(container, api) {
    container.innerHTML = `<h1><i class="fas fa-table"></i> Компоненты</h1>
      <div class="card" style="margin-bottom: 1rem;">
        <div class="tabs" id="component-tabs"></div>
        <button class="btn" id="refresh-btn" style="float: right;"><i class="fas fa-refresh"></i> Обновить</button>
      </div>
      <div id="components-loading" class="card">
        <div class="spinner"></div> Загрузка...
      </div>
      <div id="components-content" class="hidden">
        <div id="components-table-container"></div>
      </div>
    `;

    const tabsContainer = document.getElementById("component-tabs");
    const loading = document.getElementById("components-loading");
    const content = document.getElementById("components-content");
    const tableContainer = document.getElementById("components-table-container");
    const refreshBtn = document.getElementById("refresh-btn");

    let currentType = null;

    // Загрузить типы и создать вкладки (UI.4)
    try {
      const types = await api.getComponentTypes();
      tabsContainer.innerHTML = types
        .map((t) => `<button class="tab-button${t.name === types[0]?.name ? ' active' : ''}" data-type="${t.name}">
          <i class="fas fa-${getTypeIcon(t.name)}"></i> ${t.name}
        </button>`)
        .join("");
      currentType = types[0]?.name;

      // Если передан тип из сводки (UI.9), выбираем его
      if (window.app.pendingComponentType) {
        const matchingType = types.find((t) => t.name === window.app.pendingComponentType);
        if (matchingType) {
          currentType = matchingType.name;
          window.app.pendingComponentType = null;
        }
      }

      tabsContainer.querySelectorAll(".tab-button").forEach((btn) => {
        const isActive = btn.dataset.type === currentType;
        if (isActive) btn.classList.add("active");
        btn.addEventListener("click", (e) => {
          tabsContainer.querySelectorAll(".tab-button").forEach((b) => b.classList.remove("active"));
          e.target.classList.add("active");
          currentType = e.target.dataset.type;
          loadComponents();
        });
      });
    } catch (e) {
      window.app.showAlert(container, `Ошибка загрузки типов: ${e.message}`);
    }

    function getTypeIcon(type) {
      const icons = {
        CPU: "microchip",
        GPU: "vr-cardboard",
        Motherboard: "border-all",
        RAM: "memory",
        Storage: "hdd",
        Cooler: "fan",
        PSU: "plug",
        Case: "desktop",
      };
      return icons[type] || "table";
    }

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

    async function renderTable(data) {
      if (!data || data.length === 0) {
        tableContainer.innerHTML = "<p>Нет данных для этого типа компонентов.</p>";
        return;
      }

      // UI.10: Загрузить дельты для таблицы
      const deltas = {};
      try {
        const logs = await api.getChangeLog("product", undefined, 100);
        const typeLogs = logs.filter((l) => l.table_name === "product");
        for (const item of data) {
          const itemLogs = typeLogs.filter((l) => l.record_id == item.product_id);
          const lastPriceChange = itemLogs.find((l) => l.new_values && l.new_values.product_price !== undefined);
          const lastBenefitChange = itemLogs.find((l) => l.new_values && l.new_values.benefit !== undefined);
          deltas[item.product_id] = {
            priceDelta: lastPriceChange ? (lastPriceChange.new_values.product_price || 0) - (lastPriceChange.old_values?.product_price || 0) : 0,
            benefitDelta: lastBenefitChange ? (lastBenefitChange.new_values.benefit || 0) - (lastBenefitChange.old_values?.benefit || 0) : 0,
          };
        }
      } catch (e) {
        console.error("Error loading deltas:", e);
      }

      const headers = ["Название", "Модель", "Цена (₽)", "Δ цена", "Балл", "Benefit", "Δ benefit", "Сокет", "Действие"];
      let html = `<table class="data-table"><thead><tr>${headers.map((h) => `<th>${h}</th>`).join("")}</tr></thead><tbody>`;

      for (const item of data) {
        const d = deltas[item.product_id] || { priceDelta: 0, benefitDelta: 0 };
        const priceDeltaHtml = d.priceDelta !== 0
          ? `<span class="delta ${d.priceDelta > 0 ? 'delta-up' : 'delta-down'}">${d.priceDelta > 0 ? '+' : ''}${Math.round(d.priceDelta)}</span>`
          : `<span class="delta delta-neutral">—</span>`;
        const benefitDeltaHtml = d.benefitDelta !== 0
          ? `<span class="delta ${d.benefitDelta > 0 ? 'delta-up' : 'delta-down'}">${d.benefitDelta > 0 ? '+' : ''}${d.benefitDelta.toFixed(4)}</span>`
          : `<span class="delta delta-neutral">—</span>`;

        html += `
          <tr>
            <td>${item.product_name || "—"}</td>
            <td>${item.component_name || "—"}</td>
            <td>${window.app.formatPrice(item.product_price)}</td>
            <td>${priceDeltaHtml}</td>
            <td>${item.score ? Math.round(item.score) : "—"}</td>
            <td>${item.benefit ? item.benefit.toFixed(4) : "—"}</td>
            <td>${benefitDeltaHtml}</td>
            <td>${item.socket || "—"}</td>
            <td><button class="btn btn-secondary btn-sm" onclick="viewComponent('${currentType}', ${item.product_id})">Подробнее</button></td>
          </tr>
        `;
      }
      html += "</tbody></table>";
      tableContainer.innerHTML = html;
    }

    window.viewComponent = (type, id) => {
      alert(`Детали компонента: ${type} / ${id}`);
    };

    loadComponents();
  },
};

window.app.pages.components = components;
