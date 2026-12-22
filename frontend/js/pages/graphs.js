import api from "../api.js";

export const graphs = {
  async render(container, api) {
    container.innerHTML = `
      <h1><i class="fas fa-chart-line"></i> Графики и визуализация</h1>
      <div class="card" style="margin-bottom: 1rem;">
        <label>Тип графика:</label>
        <select id="chart-type-select" style="margin-left: 0.5rem;">
          <option value="price_distribution">Распределение цен</option>
          <option value="benefit_distribution">Распределение Benefit</option>
          <option value="score_distribution">Распределение баллов</option>
          <option value="component_count">Количество компонентов</option>
        </select>
        <button class="btn btn-primary" id="btn-load-chart">Загрузить данные</button>
      </div>
      <div id="chart-container" class="card">
        <div id="chart-data"></div>
      </div>
    `;

    const typeSelect = document.getElementById("chart-type-select");
    const loadBtn = document.getElementById("btn-load-chart");
    const dataEl = document.getElementById("chart-data");

    loadBtn.addEventListener("click", async () => {
      const chartType = typeSelect.value;
      try {
        dataEl.innerHTML = "<div class=\"spinner\"></div> Загрузка...";
        const result = await api.getChartData(chartType);
        renderChart(result);
      } catch (e) {
        window.app.showAlert(container, `Ошибка загрузки графика: ${e.message}`);
      }
    });

    function renderChart(result) {
      if (result.error) {
        dataEl.innerHTML = `<p style="color: var(--error);">${result.error}</p>`;
        return;
      }
      if (!result.data || result.data.length === 0) {
        dataEl.innerHTML = "<p>Нет данных для отображения.</p>";
        return;
      }
      let html = `<h3>${result.chart_type}</h3><table>
        <thead><tr><th>Параметр</th><th>Значение</th></tr></thead>
        <tbody>`;
      for (const [key, value] of Object.entries(result.data)) {
        html += `<tr><td>${key}</td><td>${value}</td></tr>`;
      }
      html += "</tbody></table>";
      dataEl.innerHTML = html;
    }
  },
};

window.app.pages.graphs = graphs;
