import api from "../api.js";

export const selection = {
  async render(container, api) {
    container.innerHTML = `
      <h1><i class="fas fa-filter"></i> Подбор компонентов</h1>
      <div class="card" style="margin-bottom: 1rem;">
        <select id="selection-type-select" style="width: auto; margin-right: 1rem;"></select>
        <button class="btn btn-primary" id="btn-load-selection">Загрузить варианты</button>
      </div>
      <div id="selection-loading" class="card">
        <div class="spinner"></div> Загрузка...
      </div>
      <div id="selection-content" class="hidden">
        <div id="selection-list"></div>
      </div>
    `;

    const typeSelect = document.getElementById("selection-type-select");
    const loadBtn = document.getElementById("btn-load-selection");
    const loading = document.getElementById("selection-loading");
    const content = document.getElementById("selection-content");
    const listEl = document.getElementById("selection-list");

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
        const options = await api.getSelectionOptions(type);
        renderOptions(options);
        loading.classList.add("hidden");
        content.classList.remove("hidden");
      } catch (e) {
        window.app.showAlert(container, `Ошибка загрузки вариантов: ${e.message}`);
        loading.classList.add("hidden");
      }
    });

    function renderOptions(options) {
      if (!options || options.length === 0) {
        listEl.innerHTML = "<p>Нет доступных вариантов.</p>";
        return;
      }
      let html = `<table>
        <thead><tr><th>Название</th><th>URL</th><th>Изображение</th><th>Активен</th></tr></thead>
        <tbody>`;
      for (const opt of options) {
        html += `
          <tr>
            <td>${opt.name || "—"}</td>
            <td>${opt.url || "—"}</td>
            <td>${opt.image_url ? `<img src="${opt.image_url}" style="width:40px;height:40px;object-fit:cover;border-radius:0.25rem;">` : "—"}</td>
            <td>${opt.is_active ? "Да" : "Нет"}</td>
          </tr>
        `;
      }
      html += "</tbody></table>";
      listEl.innerHTML = html;
    }

    loadTypes();
  },
};

window.app.pages.selection = selection;
