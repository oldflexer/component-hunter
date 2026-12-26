import api from "../api.js";

export const heatmaps = {
  async render(container, api) {
    container.innerHTML = `
      <h1><i class="fas fa-th"></i> Тепловые карты совместимости</h1>
      <div class="card" style="margin-bottom: 1rem;">
        <select id="heatmap-type-select" style="width: auto; margin-right: 1rem;"></select>
        <button class="btn btn-primary" id="btn-load-heatmap">Загрузить карту</button>
      </div>
      <div id="heatmap-loading" class="card">
        <div class="spinner"></div> Загрузка...
      </div>
      <div id="heatmap-content" class="hidden">
        <div id="heatmap-list"></div>
      </div>
    `;

    const typeSelect = document.getElementById("heatmap-type-select");
    const loadBtn = document.getElementById("btn-load-heatmap");
    const loading = document.getElementById("heatmap-loading");
    const content = document.getElementById("heatmap-content");
    const listEl = document.getElementById("heatmap-list");

    const componentTypes = ["CPU", "GPU", "Motherboard", "RAM", "PSU", "Storage", "Case", "Cooler"];

    async function loadTypes() {
      typeSelect.innerHTML = componentTypes
        .map((t) => `<option value="${t}">${t}</option>`)
        .join("");
    }

    loadBtn.addEventListener("click", async () => {
      const type = typeSelect.value;
      try {
        loading.classList.remove("hidden");
        content.classList.add("hidden");
        const heatmap = await api.getHeatmap(type);
        renderHeatmap(heatmap);
        loading.classList.add("hidden");
        content.classList.remove("hidden");
      } catch (e) {
        window.app.showAlert(container, `Ошибка загрузки тепловой карты: ${e.message}`);
        loading.classList.add("hidden");
      }
    });

    function renderHeatmap(heatmap) {
      if (!heatmap || heatmap.length === 0) {
        listEl.innerHTML = "<p>Нет данных.</p>";
        return;
      }
      let html = "<ul>";
      for (const row of heatmap) {
        html += `<li style="margin-bottom: 1rem; padding: 0.5rem; border: 1px solid var(--border); border-radius: 0.5rem;">
          <strong>${row.product_name || row.component_name || "—"}</strong><br>
          Совместимость:`;
        const compat = row.compatibility || {};
        for (const [otherType, result] of Object.entries(compat)) {
          const icon =
            result.compatible === true ? "✅" : result.compatible === false ? "❌" : "⚠️";
          html += `<br>${icon} ${otherType}: ${result.compatible === true ? "Совместимо" : result.compatible === false ? "Не совместимо" : "Неизвестно"}`;
          if (result.violations && result.violations.length > 0) {
            html += ` (${result.violations.map((v) => v.message).join(", ")})`;
          }
        }
        html += "</li>";
      }
      html += "</ul>";
      listEl.innerHTML = html;
    }

    loadTypes();
  },
};

window.app.pages.heatmaps = heatmaps;
