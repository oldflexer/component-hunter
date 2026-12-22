import api from "./api.js";

const pages = {};
let currentPage = null;

const navLinks = document.querySelectorAll(".nav-link");
const appEl = document.getElementById("app");

// Навигация
navLinks.forEach((link) => {
  link.addEventListener("click", (e) => {
    e.preventDefault();
    const page = link.dataset.nav;
    navigateTo(page);
  });
});

function navigateTo(page) {
  // Обновить активную ссылку
  navLinks.forEach((l) => {
    l.classList.remove("active");
    if (l.dataset.nav === page) {
      l.classList.add("active");
    }
  });

  // Рендерить страницу
  currentPage = page;
  appEl.innerHTML = "";
  if (pages[page]) {
    pages[page].render(appEl, api);
  } else {
    appEl.innerHTML = `<div class="card"><h2>Страница ${page}</h2><p>В разработке...</p></div>`;
  }
}

// Показать алерт
function showAlert(container, message, type = "error") {
  const alert = document.createElement("div");
  alert.className = `alert alert-${type}`;
  alert.textContent = message;
  container.insertBefore(alert, container.firstChild);
  setTimeout(() => alert.remove(), 5000);
}

// Форматирование цены
function formatPrice(price) {
  if (!price) {
    return "—";
  }
  return new Intl.NumberFormat("ru-RU").format(price) + " ₽";
}

// Экспорт для использования в страницах
window.app = { navigateTo, showAlert, formatPrice, pages, api };

// Инициализация — вызывается после импорта всех страниц через window.app.init()
window.app.init = () => {
  navigateTo("summary");
};
