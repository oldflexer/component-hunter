import api from "../api.js";

export const settings = {
  async render(container, api) {
    container.innerHTML = `
      <h1><i class="fas fa-cogs"></i> Настройки</h1>
      <div class="grid grid-cols-2">
        <div class="card">
          <h3>Категории DNS для парсинга</h3>
          <div id="dns-categories"></div>
        </div>
        <div class="card">
          <h3>Категории PassMark</h3>
          <div id="passmark-categories"></div>
        </div>
      </div>
      <div class="card" style="margin-top: 1rem;">
        <h3>Общие настройки</h3>
        <div style="margin-bottom: 1rem;">
          <label style="display: block; margin-bottom: 0.5rem;">dns_selected_categories</label>
          <input type="text" id="setting-dns" placeholder="JSON массив" style="width: 100%;">
        </div>
        <div style="margin-bottom: 1rem;">
          <label style="display: block; margin-bottom: 0.5rem;">passmark_selected_categories</label>
          <input type="text" id="setting-passmark" placeholder="JSON массив" style="width: 100%;">
        </div>
        <button class="btn btn-primary" id="btn-save-settings">Сохранить настройки</button>
      </div>
    `;

    const dnsCatEl = document.getElementById("dns-categories");
    const pmCatEl = document.getElementById("passmark-categories");
    const settingDns = document.getElementById("setting-dns");
    const settingPm = document.getElementById("setting-passmark");
    const btnSave = document.getElementById("btn-save-settings");

    btnSave.addEventListener("click", async () => {
      try {
        await api.setSetting("dns_selected_categories", settingDns.value);
        await api.setSetting("passmark_selected_categories", settingPm.value);
        window.app.showAlert(container, "Настройки сохранены!", "success");
      } catch (e) {
        window.app.showAlert(container, `Ошибка сохранения: ${e.message}`);
      }
    });

    async function loadSettings() {
      try {
        const settings = await api.getSettings();
        settingDns.value = JSON.stringify(settings.dns_selected_categories || [], null, 2);
        settingPm.value = JSON.stringify(settings.passmark_selected_categories || [], null, 2);

        const dnsCats = await api.getDnsCategories();
        dnsCatEl.innerHTML = dnsCats
          .map(
            (c) => `
          <div style="display: flex; justify-content: space-between; padding: 0.5rem; border-bottom: 1px solid var(--border);">
            <span>${c.key} → ${c.type}</span>
            <span style="font-size: 0.8rem; opacity: 0.7;">${c.url}</span>
          </div>
        `
          )
          .join("");

        const pmCats = await api.getPassmarkCategories();
        pmCatEl.innerHTML = pmCats
          .map(
            (c) => `
          <div style="display: flex; justify-content: space-between; padding: 0.5rem; border-bottom: 1px solid var(--border);">
            <span>${c.key} → ${c.type}</span>
            <span style="font-size: 0.8rem; opacity: 0.7;">${c.url}</span>
          </div>
        `
          )
          .join("");
      } catch (e) {
        window.app.showAlert(container, `Ошибка загрузки настроек: ${e.message}`);
      }
    }

    loadSettings();
  },
};

window.app.pages.settings = settings;
