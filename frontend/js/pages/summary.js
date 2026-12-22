import api from "../api.js";

export const summary = {
  async render(container, api) {
    container.innerHTML = `
      <h1><i class="fas fa-chart-simple"></i> Общая сводка</h1>
      <div id="summary-loading" class="card">
        <div class="spinner"></div> Загрузка данных...
      </div>
      <div id="summary-content" class="hidden"></div>
    `;

    const loading = document.getElementById("summary-loading");
    const content = document.getElementById("summary-content");

    try {
      const types = await api.getComponentTypes();
      const emojis = {
        CPU: "fa-microchip",
        GPU: "fa-vr-cardboard",
        Motherboard: "fa-border-all",
        RAM: "fa-memory",
        Storage: "fa-hdd",
        Cooler: "fa-fan",
        PSU: "fa-plug",
        Case: "fa-desktop",
      };

      const cards = [];
      for (const t of types) {
        const name = t.name;
        if (!emojis[name]) {
          continue;
        }

        try {
          const data = await api.getComponents(name);
          const components = data.components;
          const count = components.length;
          if (count === 0) {
            continue;
          }

          const prices = components.filter((c) => c.product_price).map((c) => c.product_price);
          const scores = components.filter((c) => c.score).map((c) => c.score);
          const benefits = components.filter((c) => c.benefit).map((c) => c.benefit);

          const median = (arr) => {
            if (arr.length === 0) {
              return 0;
            }
            const sorted = [...arr].sort((a, b) => a - b);
            const mid = Math.floor(sorted.length / 2);
            return sorted.length % 2 === 0 ? (sorted[mid - 1] + sorted[mid]) / 2 : sorted[mid];
          };

          cards.push({
            name,
            emoji: emojis[name],
            count,
            price: median(prices),
            score: median(scores),
            benefit: median(benefits),
          });
        } catch (e) {
          console.error(`Error loading ${name}:`, e);
        }
      }

      // Сортировка по стандартному порядку
      const order = ["CPU", "GPU", "Motherboard", "RAM", "Storage", "PSU", "Case", "Cooler"];
      cards.sort((a, b) => order.indexOf(a.name) - order.indexOf(b.name));

      let html = "<div class=\"grid grid-cols-4\">";
      for (const card of cards) {
        html += `
          <div class="card">
            <h3><i class="fas ${card.emoji}"></i> ${card.name}</h3>
            <div style="display: flex; flex-direction: column; gap: 8px;">
              <div style="display: flex; justify-content: space-between; align-items: center;">
                <span style="font-size: 0.85rem; opacity: 0.7;">Медианная цена (₽)</span>
                <span style="font-size: 1.5rem; font-weight: bold;">${Math.round(card.price)}</span>
              </div>
              <div style="display: flex; justify-content: space-between; align-items: center;">
                <span style="font-size: 0.85rem; opacity: 0.7;">Медианный балл</span>
                <span style="font-size: 1.5rem; font-weight: bold;">${Math.round(card.score)}</span>
              </div>
              <div style="display: flex; justify-content: space-between; align-items: center;">
                <span style="font-size: 0.85rem; opacity: 0.7;">Медианный Benefit</span>
                <span style="font-size: 1.5rem; font-weight: bold;">${card.benefit.toFixed(4)}</span>
              </div>
              <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 8px; padding-top: 8px; border-top: 1px solid rgba(255,255,255,0.1);">
                <span style="font-size: 0.85rem; opacity: 0.7;">Товаров (шт.)</span>
                <span style="font-size: 1.5rem; font-weight: bold;">${card.count}</span>
              </div>
            </div>
            <button class="btn btn-secondary" style="margin-top: 1rem; width: 100%;" onclick="window.app.navigateTo('components')">
              Открыть в компонентах →
            </button>
          </div>
        `;
      }
      html += "</div>";

      loading.classList.add("hidden");
      content.classList.remove("hidden");
      content.innerHTML = html;
    } catch (e) {
      loading.classList.add("hidden");
      window.app.showAlert(container, `Ошибка загрузки: ${e.message}`);
    }
  },
};

window.app.pages.summary = summary;
