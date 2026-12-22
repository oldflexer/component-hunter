import api from "../api.js";

export const forms = {
  async render(container, api) {
    container.innerHTML = `
      <h1><i class="fas fa-pencil-alt"></i> Формы ввода данных</h1>
      <div id="forms-list" class="card"></div>
      <div id="form-editor" class="hidden card" style="margin-top: 1rem;">
        <h3 id="form-title">Редактирование формы</h3>
        <div id="form-fields"></div>
        <button class="btn btn-primary" id="btn-save-form">Сохранить</button>
        <button class="btn btn-secondary" id="btn-cancel-form">Отмена</button>
      </div>
    `;

    const listEl = document.getElementById("forms-list");
    const editorEl = document.getElementById("form-editor");
    const titleEl = document.getElementById("form-title");
    const fieldsEl = document.getElementById("form-fields");
    const saveBtn = document.getElementById("btn-save-form");
    const cancelBtn = document.getElementById("btn-cancel-form");

    let currentFormId = null;

    async function loadForms() {
      try {
        const forms = await api.getForms();
        renderForms(forms);
      } catch (e) {
        window.app.showAlert(container, `Ошибка загрузки форм: ${e.message}`);
      }
    }

    function renderForms(forms) {
      if (!forms || forms.length === 0) {
        listEl.innerHTML = "<p>Нет доступных форм.</p>";
        return;
      }
      let html = "<ul>";
      for (const f of forms) {
        html += `
          <li style="padding: 0.5rem; border-bottom: 1px solid var(--border);">
            <strong>${f.name}</strong> (${f.id})
            <button class="btn btn-secondary btn-sm" style="float: right;" onclick="editForm('${f.id}')">Редактировать</button>
            <div style="font-size: 0.85rem; opacity: 0.7; margin-top: 0.25rem;">
              Поля: ${f.fields.join(", ")}
            </div>
          </li>
        `;
      }
      html += "</ul>";
      listEl.innerHTML = html;
    }

    window.editForm = (formId) => {
      currentFormId = formId;
      const form = { id: formId, name: "", fields: [] };
      // Find the form to get its name and fields
      loadForms().then(() => {
        // Re-fetch to get the specific form
        api.getForms().then((forms) => {
          const f = forms.find((x) => x.id === formId);
          if (f) {
            titleEl.textContent = f.name;
            fieldsEl.innerHTML = f.fields
              .map(
                (field) => `
              <div style="margin-bottom: 0.5rem;">
                <label>${field}</label>
                <input type="text" id="field-${field}" placeholder="Значение для ${field}">
              </div>
            `
              )
              .join("");
            editorEl.classList.remove("hidden");
          }
        });
      });
    };

    cancelBtn.addEventListener("click", () => {
      editorEl.classList.add("hidden");
      currentFormId = null;
    });

    saveBtn.addEventListener("click", async () => {
      if (!currentFormId) {
        return;
      }
      const data = {};
      const inputs = fieldsEl.querySelectorAll("input");
      for (const input of inputs) {
        const fieldName = input.id.replace("field-", "");
        data[fieldName] = input.value;
      }
      try {
        await api.createFormData(currentFormId, data);
        window.app.showAlert(container, "Данные формы сохранены!", "success");
        editorEl.classList.add("hidden");
      } catch (e) {
        window.app.showAlert(container, `Ошибка сохранения: ${e.message}`);
      }
    });

    loadForms();
  },
};

window.app.pages.forms = forms;
