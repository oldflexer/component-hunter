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

      // Загрузить дельты из ChangeLog (UI.5)
      const deltas = await this._loadDeltas(api);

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
            priceDelta: deltas[name]?.priceDelta || 0,
            scoreDelta: deltas[name]?.scoreDelta || 0,
            benefitDelta: deltas[name]?.benefitDelta || 0,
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
        const priceDeltaHtml = card.priceDelta !== 0
          ? `<span class="delta ${card.priceDelta > 0 ? 'delta-up' : 'delta-down'}">Δ ${card.priceDelta > 0 ? '+' : ''}${Math.round(card.priceDelta)}</span>`
          : `<span class="delta delta-neutral">Δ —</span>`;
        const scoreDeltaHtml = card.scoreDelta !== 0
          ? `<span class="delta ${card.scoreDelta > 0 ? 'delta-up' : 'delta-down'}">Δ ${card.scoreDelta > 0 ? '+' : ''}${Math.round(card.scoreDelta)}</span>`
          : `<span class="delta delta-neutral">Δ —</span>`;
        const benefitDeltaHtml = card.benefitDelta !== 0
          ? `<span class="delta ${card.benefitDelta > 0 ? 'delta-up' : 'delta-down'}">Δ ${card.benefitDelta > 0 ? '+' : ''}${card.benefitDelta.toFixed(4)}</span>`
          : `<span class="delta delta-neutral">Δ —</span>`;

        html += `
          <div class="card">
            <h3><i class="fas ${card.emoji}"></i> ${card.name}</h3>
            <div style="display: flex; flex-direction: column; gap: 8px;">
              <div style="display: flex; justify-content: space-between; align-items: center;">
                <span style="font-size: 0.85rem; opacity: 0.7;">Медианная цена (₽)</span>
                <div style="display: flex; align-items: center; gap: 6px;">
                  <span style="font-size: 1.5rem; font-weight: bold;">${Math.round(card.price)}</span>
                  ${priceDeltaHtml}
                </div>
              </div>
              <div style="display: flex; justify-content: space-between; align-items: center;">
                <span style="font-size: 0.85rem; opacity: 0.7;">Медианный балл</span>
                <div style="display: flex; align-items: center; gap: 6px;">
                  <span style="font-size: 1.5rem; font-weight: bold;">${Math.round(card.score)}</span>
                  ${scoreDeltaHtml}
                </div>
              </div>
              <div style="display: flex; justify-content: space-between; align-items: center;">
                <span style="font-size: 0.85rem; opacity: 0.7;">Медианный Benefit</span>
                <div style="display: flex; align-items: center; gap: 6px;">
                  <span style="font-size: 1.5rem; font-weight: bold;">${card.benefit.toFixed(4)}</span>
                  ${benefitDeltaHtml}
                </div>
              </div>
              <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 8px; padding-top: 8px; border-top: 1px solid rgba(255,255,255,0.1);">
                <span style="font-size: 0.85rem; opacity: 0.7;">Товаров (шт.)</span>
                <span style="font-size: 1.5rem; font-weight: bold;">${card.count}</span>
              </div>
            </div>
            <a href="#" class="btn-link" onclick="window.app.openComponents('${card.name}'); return false;">
              Открыть в компонентах →
            </a>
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

  /**
   * Загрузить дельты изменений из ChangeLog для каждого типа компонента (UI.5)
   */
  async _loadDeltas(api) {
    const deltas = {};
    const order = ["CPU", "GPU", "Motherboard", "RAM", "Storage", "PSU", "Case", "Cooler"];
    for (const type of order) {
      try {
        const logs = await api.getChangeLog("product", undefined, 50);
        const typeLogs = logs.filter((l) => l.table_name === "product");
        // Найти последнее изменение цены и benefit для этого типа
        const priceChanges = typeLogs.filter((l) => l.new_values && l.new_values.product_price !== undefined);
        const benefitChanges = typeLogs.filter((l) => l.new_values && l.new_values.benefit !== undefined);
        const scoreChanges = typeLogs.filter((l) => l.new_values && l.new_values.score !== undefined);

        deltas[type] = {
          priceDelta: priceChanges.length > 0
            ? (priceChanges[0].new_values.product_price || 0) - (priceChanges[0].old_values?.product_price || 0)
            : 0,
          scoreDelta: scoreChanges.length > 0
            ? (scoreChanges[0].new_values.score || 0) - (scoreChanges[0].old_values?.score || 0)
            : 0,
          benefitDelta: benefitChanges.length > 0
            ? (benefitChanges[0].new_values.benefit || 0) - (benefitChanges[0].old_values?.benefit || 0)
            : 0,
        };
      } catch (e) {
        deltas[type] = { priceDelta: 0, scoreDelta: 0, benefitDelta: 0 };
      }
    }
    return deltas;
  },
};

window.app.pages.summary = summary;
