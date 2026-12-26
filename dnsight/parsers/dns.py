import logging
import os
import random
import re
import time
import traceback
from urllib.parse import urljoin, urlparse

import undetected_chromedriver as uc
from bs4 import BeautifulSoup
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from ..config.settings import (
    ANOMALY_THRESHOLD,
    COOLDOWN_SECONDS,
    DNS_CATEGORIES,
    DRIVER_RESTART_PAGES,
    EXPAND_SLEEP_MAX,
    EXPAND_SLEEP_MIN,
    REQUEST_TIMEOUT,
    RETRY_ATTEMPTS_EMPTY,
    RETRY_DELAY,
    RETRY_DELAY_EMPTY,
    SAFE_GET_MAX_ATTEMPTS,
    SCRIPT_TIMEOUT,
    SCROLL_MAX_ATTEMPTS,
    URL_LOAD_ATTEMPTS,
)
from ..core.logging import get_logger
from ..utils.chrome_version import detect_chrome_version, is_chrome_installed


class DNSParser:
    def __init__(
        self, log_file="logs/parser.log", log_level=logging.INFO, headless: bool = False
    ):
        self.logger = get_logger("parser", log_file, level=log_level, mode="a")
        self.base_url = "https://www.dns-shop.ru"
        self.driver = None
        self.headless = headless
        self._pages_processed = 0

    def ensure_driver(self):
        """Публичный метод для ленивой инициализации ChromeDriver.

        Драйвер создаётся только при первом вызове (ленивая инициализация).
        Используйте этот метод вместо прямой проверки ``parser.driver``,
        которая всегда возвращает None до первого обращения к драйверу.

        Returns:
            Экземпляр WebDriver или None, если Chrome недоступен или не удалось инициализировать драйвер.
        """
        return self._get_driver()

    def _get_driver(self):
        if self.driver is not None:
            return self.driver

        # Проверка наличия Chrome перед запуском
        if not is_chrome_installed():
            self.logger.error(
                "Google Chrome не найден в системе. "
                "Парсинг DNS невозможен без Chrome. Установите Chrome и попробуйте снова."
            )
            return None

        options = uc.ChromeOptions()
        if self.headless:
            options.add_argument("--headless")
        options.page_load_strategy = "eager"
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--disable-features=VizDisplayCompositor")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--disable-extensions")
        options.add_argument("--disable-plugins")
        options.add_argument("--window-size=1920,1080")

        try:
            self.driver = uc.Chrome(
                options=options, version_main=detect_chrome_version()
            )
            self.driver.set_page_load_timeout(REQUEST_TIMEOUT)
            self.driver.set_script_timeout(SCRIPT_TIMEOUT)
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            self.driver.switch_to.window(self.driver.current_window_handle)
            self.logger.info(
                f"undetected ChromeDriver инициализирован (eager strategy, headless={self.headless})"
            )
        except Exception as e:  # noqa: BLE001
            self.logger.error(f"Не удалось инициализировать ChromeDriver: {e}")
            self.driver = None
            return None

        return self.driver

    def _restart_driver(self):
        """Перезапускает драйвер для предотвращения утечек памяти и таймаутов рендерера."""
        if self.driver:
            try:
                self.driver.quit()
                self.logger.info("Драйвер перезапущен для предотвращения утечек памяти")
            except Exception as e:  # noqa: BLE001
                self.logger.warning(f"Ошибка при закрытии драйвера: {e}")
        self.driver = None
        self._pages_processed = 0
        return self._get_driver()

    def safe_get(self, url: str, max_attempts: int = SAFE_GET_MAX_ATTEMPTS) -> bool:
        """Загружает URL с повторными попытками при таймауте рендерера."""
        for attempt in range(max_attempts):
            try:
                self.driver.get(url)
                return True
            except TimeoutException:
                self.logger.warning(
                    f"Таймаут загрузки {url}, попытка {attempt + 1}/{max_attempts}"
                )
                time.sleep(RETRY_DELAY)
        self.logger.error(f"Не удалось загрузить {url} после {max_attempts} попыток")
        return False

    def _handle_error_page(self, driver) -> bool:
        """Проверяет, есть ли на странице элемент ошибки, и если да – делает cooldown."""
        try:
            # Проверяем div.error-code (существующая логика)
            error_elem = driver.find_element(By.CSS_SELECTOR, "div.error-code")
            if error_elem:
                self.logger.warning(
                    "Обнаружена страница с ошибкой, применяем cooldown 5 минут..."
                )
                time.sleep(COOLDOWN_SECONDS)
                return True

            # Проверяем 403 Forbidden (новая логика)
            title_elem = driver.find_element(By.CSS_SELECTOR, "div.title")
            if title_elem and (
                "403" in title_elem.text or "Forbidden" in title_elem.text
            ):
                self.logger.warning(
                    "Обнаружена ошибка 403 Forbidden, применяем cooldown 5 минут..."
                )
                time.sleep(COOLDOWN_SECONDS)
                return True
        except Exception:
            self.logger.warning(
                f"Ошибка при проверке страницы ошибки: {traceback.format_exc()}"
            )
        return False

    def parse_category(
        self,
        category_key: str,
        max_pages: int | None = None,
        max_items: int | None = None,
    ) -> list[dict]:
        """Парсинг категории с повторными попытками при 0 товарах."""
        products = []
        for attempt in range(RETRY_ATTEMPTS_EMPTY):  # до RETRY_ATTEMPTS_EMPTY попыток
            products = self._parse_category_attempt(category_key, max_pages, max_items)
            if products:
                break
            self.logger.warning(
                f"Попытка {attempt + 1}/3: 0 товаров для {category_key}, повтор через 30 сек..."
            )
            time.sleep(RETRY_DELAY_EMPTY)

        if not products:
            self.logger.error(
                f"Не удалось получить товары для {category_key} после 3 попыток"
            )

        return products

    def _parse_category_attempt(
        self,
        category_key: str,
        max_pages: int | None = None,
        max_items: int | None = None,
    ) -> list[dict]:
        """Одна попытка парсинга категории."""
        if category_key not in DNS_CATEGORIES:
            raise ValueError(f"Unknown category: {category_key}")

        url = DNS_CATEGORIES[category_key]
        driver = self._get_driver()
        if driver is None:
            self.logger.error("Не удалось инициализировать драйвер. Парсинг прерван.")
            return []

        for attempt in range(URL_LOAD_ATTEMPTS):
            try:
                if not self.safe_get(url):
                    continue
                if self._handle_error_page(driver):
                    continue
                break
            except Exception as e:  # noqa: BLE001
                self.logger.warning(
                    f"Ошибка загрузки {url}, попытка {attempt + 1}/2: {e}"
                )
                if attempt == 1:
                    self.logger.error(f"Не удалось загрузить {url} после 2 попыток")
                    return []
                time.sleep(random.uniform(EXPAND_SLEEP_MIN, EXPAND_SLEEP_MAX))
        else:
            self.logger.error(f"Не удалось загрузить {url} после всех попыток")
            return []

        # --- Смена города (опционально, настраивается через переменную окружения) ---
        target_city = os.getenv("DNS_TARGET_CITY")
        if target_city:
            try:
                city_selector = 'span.city-select__text_90n, span[data-analytics-city-id], span[class*="city-select__text"]'
                city_element = WebDriverWait(driver, 30).until(
                    EC.element_to_be_clickable((By.CSS_SELECTOR, city_selector))
                )
                city_element.click()
                self.logger.info("Кликнут текущий город, ожидаем модальное окно")
                time.sleep(random.uniform(EXPAND_SLEEP_MIN, EXPAND_SLEEP_MAX))

                input_selector = 'input[data-city-select="city-modal-input-attr"], input[placeholder="Найти город"]'
                city_input = WebDriverWait(driver, 30).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, input_selector))
                )
                city_input.clear()
                city_input.send_keys(target_city)
                self.logger.info(f"Введён город '{target_city}'")
                time.sleep(random.uniform(EXPAND_SLEEP_MIN, EXPAND_SLEEP_MAX))

                target_button = WebDriverWait(driver, 30).until(
                    EC.element_to_be_clickable(
                        (
                            By.XPATH,
                            f"//button//mark[contains(text(),'{target_city}')]/ancestor::button",
                        )
                    )
                )
                target_button.click()
                self.logger.info(f"Выбран город '{target_city}'")
                time.sleep(random.uniform(EXPAND_SLEEP_MIN, EXPAND_SLEEP_MAX))
            except Exception as e:  # noqa: BLE001
                self.logger.warning(
                    f"Не удалось сменить город на '{target_city}': {e}. Продолжаем с текущим городом."
                )
        # --- Парсинг ---
        self.logger.info(
            f"Начинаем парсинг категории {category_key} (бесконечная прокрутка)"
        )

        products = []
        seen_urls = set()
        last_height = 0
        scroll_attempts = 0

        try:
            WebDriverWait(driver, 30).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div.catalog-product"))
            )
        except TimeoutException:
            self.logger.warning("Не удалось загрузить товары")
            return []

        def parse_current_page():
            nonlocal products, seen_urls
            soup = BeautifulSoup(driver.page_source, "lxml")
            cards = soup.select("div.catalog-product")
            new_count = 0
            for card in cards:
                name_elem = card.select_one("a.catalog-product__name")
                if not name_elem:
                    continue
                name = name_elem.text.strip()
                rel_url = name_elem.get("href")
                if not rel_url:
                    continue
                product_url = (
                    self.base_url + rel_url if rel_url.startswith("/") else rel_url
                )
                if product_url in seen_urls:
                    continue
                seen_urls.add(product_url)

                price_elem = card.select_one("div.product-buy__price_active")
                if not price_elem:
                    price_elem = card.select_one("div.product-buy__price")
                if not price_elem:
                    price_elem = card.select_one(
                        "div.catalog-product__price span.price"
                    )
                price = None
                if price_elem:
                    # Удаляем span со старой ценой, если есть
                    for prev_span in price_elem.select(".product-buy__prev"):
                        prev_span.decompose()
                    price_text = re.sub(r"[^0-9]", "", price_elem.text)
                    if price_text:
                        price = float(price_text)
                        # Валидация: отклоняем аномально большие цены (> 10 млн руб.)
                        if price > ANOMALY_THRESHOLD:
                            self.logger.warning(
                                f"Аномальная цена {price} для {name}, игнорируем"
                            )
                            price = None
                # Извлечение URL изображения товара
                image_url = None
                image_elem = card.select_one("div.catalog-product__image img")
                if image_elem:
                    image_url = image_elem.get("src") or image_elem.get("data-src")
                    if image_url:
                        if not image_url.startswith("http"):
                            image_url = urljoin(self.base_url, image_url)
                        # Валидация URL: должен иметь схему и домен
                        if image_url is not None:
                            parsed = urlparse(image_url)
                            if not parsed.scheme or not parsed.netloc:
                                self.logger.warning(
                                    f"Некорректный URL изображения для {name}: {image_url}"
                                )
                                image_url = None

                products.append(
                    {
                        "name": name,
                        "url": product_url,
                        "price": price,
                        "image_url": image_url,
                    }
                )
                new_count += 1
                if max_items and len(products) >= max_items:
                    break
            return new_count

        new_items = parse_current_page()
        self.logger.info(f"Первая загрузка: {new_items} товаров, всего {len(products)}")
        if max_items and len(products) >= max_items:
            return products[:max_items]

        scrolling = True
        while scrolling:
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(random.uniform(EXPAND_SLEEP_MIN, EXPAND_SLEEP_MAX))

            new_height = driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                scroll_attempts += 1
                if scroll_attempts >= SCROLL_MAX_ATTEMPTS:
                    self.logger.info("Высота страницы не меняется, завершаем")
                    break
            else:
                scroll_attempts = 0
                last_height = new_height

            new_items = parse_current_page()
            if new_items == 0:
                self.logger.info("Новых товаров не добавлено, завершаем")
                break
            else:
                self.logger.info(
                    f"Подгружено {new_items} новых товаров, всего {len(products)}"
                )

            # Периодический перезапуск драйвера для предотвращения утечек памяти
            self._pages_processed += 1
            if self._pages_processed >= DRIVER_RESTART_PAGES:
                self.logger.info(
                    f"Достигнут лимит страниц ({DRIVER_RESTART_PAGES}), перезапуск драйвера..."
                )
                driver = self._restart_driver()

            if max_items and len(products) >= max_items:
                break

        self.logger.info(
            f"Категория {category_key} обработана, собрано {len(products)} товаров"
        )
        return products[:max_items] if max_items else products

    def parse_product_details(self, product_url: str) -> dict[str, str]:
        driver = self._get_driver()
        if driver is None:
            self.logger.error(
                "Не удалось инициализировать драйвер. Парсинг характеристик прерван."
            )
            return {}

        if "/product/" in product_url:
            parts = product_url.split("/product/")
            if len(parts) == 2:
                characteristics_url = f"{parts[0]}/product/characteristics/{parts[1]}"
            else:
                characteristics_url = product_url.rstrip("/") + "/characteristics/"
        else:
            characteristics_url = product_url.rstrip("/") + "/characteristics/"

        for attempt in range(URL_LOAD_ATTEMPTS):
            try:
                if not self.safe_get(characteristics_url):
                    continue
                if self._handle_error_page(driver):
                    continue
                WebDriverWait(driver, 15).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, "body"))
                )
                break
            except Exception as e:  # noqa: BLE001
                self.logger.warning(
                    f"Ошибка загрузки {characteristics_url}: {e}, попытка {attempt + 1}/4"
                )
                if attempt == 1:
                    return {}
                time.sleep(random.uniform(EXPAND_SLEEP_MIN, EXPAND_SLEEP_MAX))
        else:
            self.logger.error(
                f"Не удалось загрузить {characteristics_url} после всех попыток"
            )
            return {}

        # Проверяем, не попали ли на страницу аналогов
        try:
            analog_link = driver.find_element(
                By.CSS_SELECTOR,
                'a.header-product__link[href*="/product/characteristics/"]',
            )
            if analog_link:
                new_url = analog_link.get_attribute("href")
                self.logger.info(
                    f"Обнаружена страница аналогов, переходим по ссылке {new_url}"
                )
                if not self.safe_get(new_url):
                    self.logger.error("Не удалось загрузить страницу аналогов")
                    return {}
                if self._handle_error_page(driver):
                    self.logger.error(
                        "Страница характеристик после перехода содержит ошибку"
                    )
                    return {}
        except Exception:
            self.logger.warning(
                f"Ошибка при поиске страницы аналогов для {product_url}: {traceback.format_exc()}"
            )

        # Раскрываем все характеристики
        try:
            expand_btn = WebDriverWait(driver, 10).until(
                EC.element_to_be_clickable(
                    (By.CSS_SELECTOR, ".product-characteristics__expand")
                )
            )
            expand_btn.click()
            time.sleep(random.uniform(EXPAND_SLEEP_MIN, EXPAND_SLEEP_MAX))
        except Exception:
            self.logger.warning(
                f"Ошибка при раскрытии характеристик для {product_url}: {traceback.format_exc()}"
            )

        try:
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located(
                    (
                        By.CSS_SELECTOR,
                        ".product-characteristics__spec, .characteristics__item, .product-params__item",
                    )
                )
            )
        except Exception:  # noqa: BLE001
            self.logger.warning(f"Блок характеристик не найден для {product_url}")

        soup = BeautifulSoup(driver.page_source, "lxml")
        specs = {}

        spec_items = soup.select("div.product-characteristics__spec")
        if spec_items:
            for item in spec_items:
                title_elem = item.select_one(
                    ".product-characteristics__spec-title-content"
                )
                value_elem = item.select_one(".product-characteristics__spec-value")
                if title_elem and value_elem:
                    key = title_elem.text.strip().rstrip(":")
                    val = value_elem.text.strip()
                    specs[key] = val
        else:
            spec_items = soup.select("div.characteristics__item")
            if not spec_items:
                spec_items = soup.select("div.product-params__item")
            for item in spec_items:
                title_elem = item.select_one("div.characteristics__title")
                value_elem = item.select_one("div.characteristics__value")
                if not title_elem or not value_elem:
                    title_elem = item.select_one("div.product-params__title")
                    value_elem = item.select_one("div.product-params__value")
                if title_elem and value_elem:
                    key = title_elem.text.strip().rstrip(":")
                    val = value_elem.text.strip()
                    specs[key] = val

        if not specs:
            for title_elem in soup.select('[class*="spec-title"]'):
                parent = title_elem.find_parent()
                if parent:
                    value_elem = parent.select_one('[class*="spec-value"]')
                    if value_elem:
                        key = title_elem.text.strip().rstrip(":")
                        val = value_elem.text.strip()
                        specs[key] = val

        self.logger.debug(f"Извлечено {len(specs)} характеристик для {product_url}")
        return specs

    def close(self):
        if self.driver:
            self.driver.quit()
            self.logger.info("Драйвер закрыт")
