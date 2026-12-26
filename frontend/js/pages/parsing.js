import api from "../api.js";

export const parsing = {
  async render(container, api) {
    container.innerHTML = `
      <h1><i class="fas fa-download"></i> Парсинг и обновление данных</h1>
      <div class="grid grid-cols-3">
        <div class="card">
          <h3>DNS-Shop парсер</h3>
          <p>Парсинг товаров с DNS-Shop.ru</p>
          <button class="btn btn-primary" id="btn-dns"><i class="fas fa-download"></i> Запустить DNS парсинг</button>
          <div id="dns-status" style="margin-top: 1rem;"></div>
        </div>
        <div class="card">
          <h3>PassMark бенчмарк</h3>
          <p>Обновление скоров CPU и GPU</p>
          <div style="margin-bottom: 1rem;">
            <label><input type="checkbox" id="cb-cpu" checked> CPU</label>
            <label style="margin-left: 1rem;"><input type="checkbox" id="cb-gpu" checked> GPU</label>
          </div>
          <button class="btn btn-primary" id="btn-passmark"><i class="fas fa-chart-bar"></i> Обновить PassMark</button>
          <div id="passmark-status" style="margin-top: 1rem;"></div>
        </div>
        <div class="card">
          <h3>Пересчёт баллов</h3>
          <p>Пересчёт Benefit для всех компонентов</p>
          <button class="btn btn-primary" id="btn-recalc"><i class="fas fa-calculator"></i> Запустить пересчёт</button>
          <div id="recalc-status" style="margin-top: 1rem;"></div>
        </div>
      </div>
      <div class="card" style="margin-top: 1rem;">
        <h3>Полный цикл</h3>
        <p>DNS → PassMark → Пересчёт баллов</p>
        <button class="btn btn-success" id="btn-full-cycle"><i class="fas fa-sync-alt"></i> Запустить полный цикл</button>
        <div id="full-cycle-status" style="margin-top: 1rem;"></div>
      </div>
    `;

    const statusDivs = {
      dns: document.getElementById("dns-status"),
      passmark: document.getElementById("passmark-status"),
      recalc: document.getElementById("recalc-status"),
      full: document.getElementById("full-cycle-status"),
    };

    function showStatus(div, message, type = "info") {
      div.innerHTML = `<div class="alert alert-${type}">${message}</div>`;
    }

    // Хранилище интервалов опроса статуса по taskId
    const intervals = {};

    function showProgress(div, taskId) {
      div.innerHTML = `
        <div class="progress-bar"><div class="progress-fill" id="progress-${taskId}"></div></div>
        <div id="status-${taskId}">Обработка...</div>
      `;
      // Очищаем старый интервал для этого taskId, если есть
      if (intervals[taskId]) {
        clearInterval(intervals[taskId]);
      }
      const id = setInterval(async () => {
        try {
          const status = await api.getParsingStatus(taskId);
          const fill = document.getElementById(`progress-${taskId}`);
          const statusText = document.getElementById(`status-${taskId}`);
          if (fill) {
            fill.style.width = status.progress + "%";
          }
          if (statusText) {
            statusText.textContent = status.message;
          }
          if (status.status === "completed" || status.status === "error") {
            clearInterval(id);
            delete intervals[taskId];
            showStatus(div, status.message, status.status === "error" ? "error" : "success");
          }
        } catch (e) {
          clearInterval(id);
          delete intervals[taskId];
        }
      }, 1000);
      intervals[taskId] = id;
      return id;
    }

    document.getElementById("btn-dns").addEventListener("click", async () => {
      try {
        const result = await api.startDnsParsing();
        showStatus(statusDivs.dns, "Задача создана, запуск...", "info");
        showProgress(statusDivs.dns, result.task_id);
      } catch (e) {
        showStatus(statusDivs.dns, `Ошибка: ${e.message}`, "error");
      }
    });

    document.getElementById("btn-passmark").addEventListener("click", async () => {
      const cpu = document.getElementById("cb-cpu").checked;
      const gpu = document.getElementById("cb-gpu").checked;
      try {
        const result = await api.startPassmark(cpu, gpu);
        showStatus(statusDivs.passmark, "Задача создана, запуск...", "info");
        showProgress(statusDivs.passmark, result.task_id);
      } catch (e) {
        showStatus(statusDivs.passmark, `Ошибка: ${e.message}`, "error");
      }
    });

    document.getElementById("btn-recalc").addEventListener("click", async () => {
      try {
        const result = await api.startRecalc();
        showStatus(statusDivs.recalc, "Задача создана, запуск...", "info");
        showProgress(statusDivs.recalc, result.task_id);
      } catch (e) {
        showStatus(statusDivs.recalc, `Ошибка: ${e.message}`, "error");
      }
    });

    document.getElementById("btn-full-cycle").addEventListener("click", async () => {
      try {
        const result = await api.startFullCycle();
        showStatus(statusDivs.full, "Задача создана, запуск...", "info");
        showProgress(statusDivs.full, result.task_id);
      } catch (e) {
        showStatus(statusDivs.full, `Ошибка: ${e.message}`, "error");
      }
    });
  },
};

window.app.pages.parsing = parsing;
