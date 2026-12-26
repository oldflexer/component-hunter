import api from "./api.js";

const pages = {};
let currentPage = null;

const navLinks = document.querySelectorAll(".nav-link");
const appEl = document.getElementById("app");
const sidebar = document.querySelector(".sidebar");
const btnToggleSidebar = document.getElementById("btn-toggle-sidebar");

// Навигация
navLinks.forEach((link) => {
  link.addEventListener("click", (e) => {
    e.preventDefault();
    const page = link.dataset.nav;
    navigateTo(page);
    if (sidebar) {
      sidebar.classList.remove("open");
    }
  });
});

function navigateTo(page) {
  navLinks.forEach((l) => {
    l.classList.remove("active");
    if (l.dataset.nav === page) {
      l.classList.add("active");
    }
  });
  currentPage = page;
  appEl.innerHTML = "";
  if (pages[page]) {
    pages[page].render(appEl, api);
  } else {
    appEl.innerHTML = `<div class="card"><h2>Страница ${page}</h2><p>В разработке...</p></div>`;
  }
}

if (btnToggleSidebar) {
  btnToggleSidebar.addEventListener("click", () => {
    sidebar.classList.toggle("open");
  });
}

const sidebarQuickStatus = document.getElementById("sidebar-quick-status");
const parsingStatusEls = {
  dns: document.getElementById("sidebar-dns-status"),
  passmark: document.getElementById("sidebar-passmark-status"),
  recalc: document.getElementById("sidebar-recalc-status"),
};

function setParsingStatus(type, status) {
  const el = parsingStatusEls[type];
  if (!el) return;
  el.textContent = status;
  el.className = "parsing-value";
  if (status === "idle") el.classList.add("idle");
  else if (status === "running") el.classList.add("running");
  else if (status === "error") el.classList.add("error");
}

function showQuickStatus(message, type = "info") {
  if (!sidebarQuickStatus) return;
  sidebarQuickStatus.innerHTML = `<div class="alert alert-${type}" style="font-size: 0.8rem; padding: 0.5rem; margin: 0;">${message}</div>`;
  setTimeout(() => { sidebarQuickStatus.innerHTML = ""; }, 5000);
}

document.getElementById("btn-sidebar-dns")?.addEventListener("click", async () => {
  try {
    setParsingStatus("dns", "running");
    const result = await api.startDnsParsing();
    showQuickStatus("DNS парсинг запущен (task: " + result.task_id + ")", "info");
  } catch (e) {
    setParsingStatus("dns", "error");
    showQuickStatus("Ошибка DNS: " + e.message, "error");
  }
});

document.getElementById("btn-sidebar-passmark")?.addEventListener("click", async () => {
  try {
    setParsingStatus("passmark", "running");
    const result = await api.startPassmark(true, true);
    showQuickStatus("PassMark запущен (task: " + result.task_id + ")", "info");
  } catch (e) {
    setParsingStatus("passmark", "error");
    showQuickStatus("Ошибка PassMark: " + e.message, "error");
  }
});

document.getElementById("btn-sidebar-recalc")?.addEventListener("click", async () => {
  try {
    setParsingStatus("recalc", "running");
    const result = await api.startRecalc();
    showQuickStatus("Пересчёт запущен (task: " + result.task_id + ")", "info");
  } catch (e) {
    setParsingStatus("recalc", "error");
    showQuickStatus("Ошибка пересчёта: " + e.message, "error");
  }
});

document.getElementById("btn-sidebar-full-cycle")?.addEventListener("click", async () => {
  try {
    setParsingStatus("dns", "running");
    setParsingStatus("passmark", "running");
    setParsingStatus("recalc", "running");
    const result = await api.startFullCycle();
    showQuickStatus("Полный цикл запущен (task: " + result.task_id + ")", "info");
  } catch (e) {
    setParsingStatus("dns", "error");
    setParsingStatus("passmark", "error");
    setParsingStatus("recalc", "error");
    showQuickStatus("Ошибка полного цикла: " + e.message, "error");
  }
});

function showAlert(container, message, type = "error") {
  const alert = document.createElement("div");
  alert.className = `alert alert-${type}`;
  alert.textContent = message;
  container.insertBefore(alert, container.firstChild);
  setTimeout(() => alert.remove(), 5000);
}

function formatPrice(price) {
  if (!price) {
    return "—";
  }
  return new Intl.NumberFormat("ru-RU").format(price) + " ₽";
}

window.app = {
  navigateTo,
  showAlert,
  formatPrice,
  pages,
  api,
  setParsingStatus,
  pendingComponentType: null,
  openComponents(type) {
    this.pendingComponentType = type;
    navigateTo("components");
  },
};

window.app.init = () => {
  setParsingStatus("dns", "idle");
  setParsingStatus("passmark", "idle");
  setParsingStatus("recalc", "idle");
  navigateTo("summary");
};
