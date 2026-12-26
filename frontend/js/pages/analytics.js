import api from "../api.js";

export const analytics = {
  async render(container, api) {
    container.innerHTML = `
      <h1><i class="fas fa-chart-pie"></i> Аналитика</h1>
      <div class="grid grid-cols-3">
        <div class="card">
          <h3>Всего компонентов</h3>
          <div id="total-components" class="metric-value">—</div>
        </div>
        <div class="card">
          <h3>Всего сборок</h3>
          <div id="total-builds" class="metric-value">—</div>
        </div>
        <div class="card">
          <h3>Средний Benefit</h3>
          <div id="avg-benefit" class="metric-value">—</div>
        </div>
      </div>
      <div class="card" style="margin-top: 1rem;">
        <h3>Топ компоненты</h3>
        <div id="top-components"></div>
      </div>
    `;

    try {
      const data = await api.getAnalytics();
      document.getElementById("total-components").textContent = data.total_components || 0;
      document.getElementById("total-builds").textContent = data.total_builds || 0;
      document.getElementById("avg-benefit").textContent = (data.average_benefit || 0).toFixed(2);

      const topEl = document.getElementById("top-components");
      const top = data.top_components || [];
      if (top.length === 0) {
        topEl.innerHTML = "<p>Нет данных.</p>";
      } else {
        let html = "<ul>";
        for (const c of top) {
          html += `<li>${c.name || "—"} — Benefit: ${c.benefit ? c.benefit.toFixed(2) : "—"}</li>`;
        }
        html += "</ul>";
        topEl.innerHTML = html;
      }
    } catch (e) {
      window.app.showAlert(container, `Ошибка загрузки аналитики: ${e.message}`);
    }
  },
};

window.app.pages.analytics = analytics;
