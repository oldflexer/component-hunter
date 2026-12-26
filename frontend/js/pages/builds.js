import api from "../api.js";

export const builds = {
  async render(container, api) {
    container.innerHTML = `
      <h1><i class="fas fa-cube"></i> Сохранённые сборки</h1>
      <div class="card" style="margin-bottom: 1rem;">
        <button class="btn btn-success" id="refresh-builds"><i class="fas fa-refresh"></i> Обновить</button>
      </div>
      <div id="builds-loading" class="card">
        <div class="spinner"></div> Загрузка...
      </div>
      <div id="builds-content" class="hidden">
        <div id="builds-list"></div>
      </div>
    `;

    const loading = document.getElementById("builds-loading");
    const content = document.getElementById("builds-content");
    const list = document.getElementById("builds-list");
    const refreshBtn = document.getElementById("refresh-builds");

    refreshBtn.addEventListener("click", loadBuilds);

    async function loadBuilds() {
      loading.classList.remove("hidden");
      content.classList.add("hidden");
      try {
        const builds = await api.getBuilds();
        renderBuilds(builds);
        loading.classList.add("hidden");
        content.classList.remove("hidden");
      } catch (e) {
        loading.classList.add("hidden");
        window.app.showAlert(container, `Ошибка загрузки сборок: ${e.message}`);
      }
    }

    function renderBuilds(builds) {
      if (!builds || builds.length === 0) {
        list.innerHTML = "<p>Нет сохранённых сборок.</p>";
        return;
      }

      let html = "<div class=\"grid grid-cols-3\">";
      for (const b of builds) {
        html += `
          <div class="card">
            <h3>${b.name}</h3>
            <div class="metric">
              <span class="metric-label">Стоимость</span>
              <span class="metric-value">${window.app.formatPrice(b.total_price)}</span>
            </div>
            <div class="metric">
              <span class="metric-label">Benefit</span>
              <span class="metric-value">${b.total_benefit?.toFixed(2) || "—"}</span>
            </div>
            <div class="metric">
              <span class="metric-label">TDP</span>
              <span class="metric-value">${b.total_tdp || 0} Вт</span>
            </div>
            <div class="metric">
              <span class="metric-label">Реком. БП</span>
              <span class="metric-value">${b.recommended_psu_power || 0} Вт</span>
            </div>
            <div style="margin-top: 1rem; display: flex; gap: 0.5rem;">
              <button class="btn btn-secondary btn-sm" onclick="viewBuild(${b.id})">Подробнее</button>
              <button class="btn btn-danger btn-sm" onclick="deleteBuild(${b.id})">Удалить</button>
            </div>
          </div>
        `;
      }
      html += "</div>";
      list.innerHTML = html;
    }

    window.viewBuild = async (id) => {
      try {
        const build = await api.getBuild(id);
        list.innerHTML = `
          <div class="card">
            <h2>${build.name}</h2>
            <div class="grid grid-cols-4">
              <div class="metric">
                <span class="metric-label">Стоимость</span>
                <span class="metric-value">${window.app.formatPrice(build.total_price)}</span>
              </div>
              <div class="metric">
                <span class="metric-label">Benefit</span>
                <span class="metric-value">${build.total_benefit?.toFixed(2) || "—"}</span>
              </div>
              <div class="metric">
                <span class="metric-label">TDP</span>
                <span class="metric-value">${build.total_tdp || 0} Вт</span>
              </div>
              <div class="metric">
                <span class="metric-label">Реком. БП</span>
                <span class="metric-value">${build.recommended_psu_power || 0} Вт</span>
              </div>
            </div>
            <h3>Комплектующие:</h3>
            <table>
              <thead><tr><th>Тип</th><th>Название</th><th>Цена</th><th>Benefit</th></tr></thead>
              <tbody>
                ${Object.entries(build.components || {})
    .map(
      ([type, comp]) => `
                  <tr>
                    <td>${type}</td>
                    <td>${comp.name || "—"}</td>
                    <td>${window.app.formatPrice(comp.price)}</td>
                    <td>${comp.benefit ? comp.benefit.toFixed(2) : "—"}</td>
                  </tr>
                `
    )
    .join("")}
              </tbody>
            </table>
            <div style="margin-top: 1rem; display: flex; gap: 0.5rem;">
              <button class="btn btn-secondary" onclick="loadBuilds()">Назад</button>
              <button class="btn btn-success" onclick="exportBuild(${build.id})">Экспорт JSON</button>
              <button class="btn btn-danger" onclick="deleteBuild(${build.id})">Удалить</button>
            </div>
          </div>
        `;
      } catch (e) {
        window.app.showAlert(container, `Ошибка загрузки сборки: ${e.message}`);
      }
    };

    window.deleteBuild = async (id) => {
      if (!confirm("Удалить эту сборку?")) {
        return;
      }
      try {
        await api.deleteBuild(id);
        loadBuilds();
      } catch (e) {
        window.app.showAlert(container, `Ошибка удаления: ${e.message}`);
      }
    };

    window.exportBuild = async (id) => {
      try {
        const data = await api.exportBuild(id);
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = `build_${data.name.replace(/\s+/g, "_")}.json`;
        a.click();
        URL.revokeObjectURL(url);
      } catch (e) {
        window.app.showAlert(container, `Ошибка экспорта: ${e.message}`);
      }
    };

    loadBuilds();
  },
};

window.app.pages.builds = builds;
