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
      <div class="grid grid-cols-2" style="margin-top: 1rem; gap: 1rem;">
        <div class="card" style="grid-column: span 2;">
          <h3>Динамика цен (₽)</h3>
          <canvas id="chart-price" height="200"></canvas>
        </div>
        <div class="card" style="grid-column: span 2;">
          <h3>Динамика Benefit</h3>
          <canvas id="chart-benefit" height="200"></canvas>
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

      // UI.6: Графики во временном ряде
      await this._renderCharts(api);
    } catch (e) {
      window.app.showAlert(container, `Ошибка загрузки аналитики: ${e.message}`);
    }
  },

  /**
   * Рендерить графики динамики цен и benefit (UI.6)
   */
  async _renderCharts(api) {
    try {
      const logs = await api.getChangeLog("product", undefined, 200);

      // Группировать по датам для цен
      const priceByDate = {};
      const benefitByDate = {};

      for (const log of logs) {
        if (!log.changed_at || !log.new_values) continue;
        const date = log.changed_at.split("T")[0];

        if (log.new_values.product_price !== undefined) {
          if (!priceByDate[date]) priceByDate[date] = [];
          priceByDate[date].push(log.new_values.product_price);
        }
        if (log.new_values.benefit !== undefined) {
          if (!benefitByDate[date]) benefitByDate[date] = [];
          benefitByDate[date].push(log.new_values.benefit);
        }
      }

      const dates = Object.keys(priceByDate).sort();
      const priceData = dates.map((d) => {
        const vals = priceByDate[d];
        return vals.reduce((a, b) => a + b, 0) / vals.length;
      });
      const benefitData = dates.map((d) => {
        const vals = benefitByDate[d] || [];
        return vals.reduce((a, b) => a + b, 0) / vals.length;
      });

      // График цен
      const priceCtx = document.getElementById("chart-price");
      if (priceCtx) {
        new Chart(priceCtx.getContext("2d"), {
          type: "line",
          data: {
            labels: dates,
            datasets: [{
              label: "Средняя цена (₽)",
              data: priceData,
              borderColor: "#00d26a",
              backgroundColor: "rgba(0, 210, 106, 0.1)",
              fill: true,
              tension: 0.4,
              pointRadius: 2,
            }],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
              y: { grid: { color: "rgba(255,255,255,0.05)" }, ticks: { color: "#888" } },
              x: { grid: { display: false }, ticks: { color: "#888", maxRotation: 45 } },
            },
          },
        });
      }

      // График benefit
      const benefitCtx = document.getElementById("chart-benefit");
      if (benefitCtx) {
        new Chart(benefitCtx.getContext("2d"), {
          type: "line",
          data: {
            labels: dates,
            datasets: [{
              label: "Средний Benefit",
              data: benefitData,
              borderColor: "#38bdf8",
              backgroundColor: "rgba(56, 189, 248, 0.1)",
              fill: true,
              tension: 0.4,
              pointRadius: 2,
            }],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
              y: { grid: { color: "rgba(255,255,255,0.05)" }, ticks: { color: "#888" } },
              x: { grid: { display: false }, ticks: { color: "#888", maxRotation: 45 } },
            },
          },
        });
      }
    } catch (e) {
      console.error("Error rendering charts:", e);
    }
  },
};


async function drawCharts(api) {
  const typeOrder = ["CPU", "GPU", "Motherboard", "RAM", "Storage", "PSU", "Case", "Cooler"];
  const pricesByType = {};
  const benefitsByType = {};

  for (const type of typeOrder) {
    try {
      const data = await api.getComponents(type);
      const components = data.components || [];
      const prices = components.filter((c) => c.product_price).map((c) => c.product_price);
      const benefits = components.filter((c) => c.benefit).map((c) => c.benefit);
      pricesByType[type] = prices.length > 0 ? prices.reduce((a, b) => a + b, 0) / prices.length : 0;
      benefitsByType[type] = benefits.length > 0 ? benefits.reduce((a, b) => a + b, 0) / benefits.length : 0;
    } catch (e) {
      pricesByType[type] = 0;
      benefitsByType[type] = 0;
    }
  }

  const priceCtx = document.getElementById("chart-price-by-type");
  if (priceCtx) {
    new Chart(priceCtx.getContext("2d"), {
      type: "bar",
      data: {
        labels: typeOrder.filter((t) => pricesByType[t] > 0),
        datasets: [{
          label: "Средняя цена (₽)",
          data: typeOrder.filter((t) => pricesByType[t] > 0).map((t) => Math.round(pricesByType[t])),
          backgroundColor: "rgba(0, 210, 106, 0.7)",
          borderColor: "#00D26A",
          borderWidth: 1,
        }],
      },
      options: {
        responsive: true,
        plugins: { legend: { display: false } },
        scales: {
          y: { beginAtZero: true, title: { display: true, text: "₽" } },
          x: { title: { display: true, text: "Тип компонента" } },
        },
      },
    });
  }

  const benefitCtx = document.getElementById("chart-benefit-by-type");
  if (benefitCtx) {
    new Chart(benefitCtx.getContext("2d"), {
      type: "bar",
      data: {
        labels: typeOrder.filter((t) => benefitsByType[t] > 0),
        datasets: [{
          label: "Средний Benefit",
          data: typeOrder.filter((t) => benefitsByType[t] > 0).map((t) => benefitsByType[t].toFixed(2)),
          backgroundColor: "rgba(56, 189, 248, 0.7)",
          borderColor: "#38bdf8",
          borderWidth: 1,
        }],
      },
      options: {
        responsive: true,
        plugins: { legend: { display: false } },
        scales: {
          y: { beginAtZero: true, title: { display: true, text: "Benefit" } },
          x: { title: { display: true, text: "Тип компонента" } },
        },
      },
    });
  }

  try {
    const cpuData = await api.getComponents("CPU");
    const cpuComponents = (cpuData.components || [])
      .filter((c) => c.product_price)
      .sort((a, b) => a.product_price - b.product_price);
    const cpuCtx = document.getElementById("chart-cpu-prices");
    if (cpuCtx && cpuComponents.length > 0) {
      new Chart(cpuCtx.getContext("2d"), {
        type: "line",
        data: {
          labels: cpuComponents.map((c, i) => `Модель ${i + 1}`),
          datasets: [{
            label: "Цена CPU (₽)",
            data: cpuComponents.map((c) => c.product_price),
            borderColor: "#00D26A",
            backgroundColor: "rgba(0, 210, 106, 0.1)",
            fill: false,
            tension: 0.4,
            pointRadius: 2,
          }],
        },
        options: {
          responsive: true,
          plugins: { legend: { display: false } },
          scales: {
            y: { beginAtZero: true, title: { display: true, text: "Цена (₽)" } },
            x: { title: { display: true, text: "Модель (от дешёвой к дорогой)" } },
          },
        },
      });
    }
  } catch (e) {
    console.error("Ошибка загрузки данных CPU для графика:", e);
  }
}

window.app.pages.analytics = analytics;
