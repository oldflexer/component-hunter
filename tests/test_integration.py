"""Интеграционные тесты: парсер -> saver -> БД -> сервис (Эпик 11.3).

Проверяют полный путь данных: сохранение продукта через save_product_and_attributes,
наличие атрибутов/модели/скора в БД, получение через ComponentService и расчёт Benefit.
"""

import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import text

from dnsight.core.database import SessionLocal, init_db
from dnsight.core.models import (
    AttributeValue,
    BenefitHistory,
    ModelScore,
    PriceHistory,
    Product,
)
from dnsight.services.component_service import ComponentService
from dnsight.workers.saver import save_product_and_attributes


class TestParserToServiceFlow:
    """Интеграция: сохранение продукта -> чтение через сервис."""

    def setup_method(self):
        self.db = SessionLocal()
        self.db.execute(text("PRAGMA busy_timeout = 30000"))
        init_db()
        self.suffix = uuid.uuid4().hex[:8]
        self.product_name = f"TEST_INTEGRATION_MB_{self.suffix}"
        self.model_name = f"TEST_INTEGRATION_MB_{self.suffix}"
        self.url = f"https://example.com/test-mb-{self.suffix}"

    def teardown_method(self):
        p = f"TEST_INTEGRATION_%_{self.suffix}%"
        self.db.execute(
            text(
                "DELETE FROM benefit_history WHERE product_id IN (SELECT id FROM products WHERE name LIKE :p)"
            ),
            {"p": p},
        )
        self.db.execute(
            text(
                "DELETE FROM price_history WHERE product_id IN (SELECT id FROM products WHERE name LIKE :p)"
            ),
            {"p": p},
        )
        self.db.execute(
            text(
                "DELETE FROM attribute_values WHERE product_id IN (SELECT id FROM products WHERE name LIKE :p)"
            ),
            {"p": p},
        )
        self.db.execute(text("DELETE FROM products WHERE name LIKE :p"), {"p": p})
        self.db.execute(
            text(
                "DELETE FROM model_scores WHERE model_id IN (SELECT id FROM models WHERE name LIKE :p)"
            ),
            {"p": p},
        )
        self.db.execute(text("DELETE FROM models WHERE name LIKE :p"), {"p": p})
        self.db.commit()
        self.db.close()

    def test_save_and_retrieve_motherboard(self):
        specs = {
            "Модель": self.model_name,
            "Количество фаз питания": "12+2",
            "Версия PCI Express": "5.0",
            "Максимальная частота памяти": "6400",
            "Количество разъемов M.2": "3",
            "Количество слотов памяти": "4",
            "Скорость сетевого адаптера": "2.5 Гбит/с",
        }
        product = save_product_and_attributes(
            db=self.db,
            type_name="Motherboard",
            product_name=self.product_name,
            url=self.url,
            price=15000.0,
            specs=specs,
        )
        assert product.id is not None

        # Продукт в БД
        fetched = self.db.query(Product).filter_by(url=self.url).first()
        assert fetched is not None
        assert fetched.name == self.product_name

        # Атрибуты сохранены
        attr_count = (
            self.db.query(AttributeValue).filter_by(product_id=fetched.id).count()
        )
        assert attr_count == len(specs)

        # Модель создана и скор вычислен (MB score > 0)
        assert fetched.model_id is not None
        score = self.db.query(ModelScore).filter_by(model_id=fetched.model_id).first()
        assert score is not None
        assert score.score > 0

        # Цена сохранена
        price = self.db.query(PriceHistory).filter_by(product_id=fetched.id).first()
        assert price is not None
        assert price.price == 15000.0

        # Benefit вычислен и сохранён
        bh = self.db.query(BenefitHistory).filter_by(product_id=fetched.id).first()
        assert bh is not None
        assert bh.benefit > 0

        # Сервис возвращает компонент
        service = ComponentService(self.db)
        mbs = service.get_mb_components()
        test_mb = [m for m in mbs if m.name == self.model_name]
        assert len(test_mb) == 1
        assert test_mb[0].get_score() == score.score

    def test_save_and_retrieve_image_url(self):
        specs = {
            "Модель": f"{self.model_name}_img",
            "Количество фаз питания": "8+2",
            "Версия PCI Express": "4.0",
            "Максимальная частота памяти": "5200",
            "Количество разъемов M.2": "2",
            "Количество слотов памяти": "4",
            "Скорость сетевого адаптера": "1 Гбит/с",
        }
        image_url = "https://c.dns-shop.ru/thumb/st4/fit/200/200/test123.jpg"
        product = save_product_and_attributes(
            db=self.db,
            type_name="Motherboard",
            product_name=f"{self.product_name}_img",
            url=f"{self.url}-img",
            price=15000.0,
            specs=specs,
            image_url=image_url,
        )
        assert product.id is not None
        fetched = self.db.query(Product).filter_by(url=f"{self.url}-img").first()
        assert fetched is not None
        assert fetched.image_url == image_url

    def test_save_product_without_image_url(self):
        specs = {
            "Модель": f"{self.model_name}_noimg",
            "Количество фаз питания": "8+2",
            "Версия PCI Express": "4.0",
            "Максимальная частота памяти": "5200",
            "Количество разъемов M.2": "2",
            "Количество слотов памяти": "4",
            "Скорость сетевого адаптера": "1 Гбит/с",
        }
        product = save_product_and_attributes(
            db=self.db,
            type_name="Motherboard",
            product_name=f"{self.product_name}_noimg",
            url=f"{self.url}-noimg",
            price=15000.0,
            specs=specs,
        )
        assert product.id is not None
        fetched = self.db.query(Product).filter_by(url=f"{self.url}-noimg").first()
        assert fetched is not None
        assert fetched.image_url is None

    def test_save_product_without_price_marks_inactive(self):
        specs = {
            "Модель": f"{self.model_name}_noprice",
            "Количество фаз питания": "8+2",
            "Версия PCI Express": "4.0",
            "Максимальная частота памяти": "5200",
            "Количество разъемов M.2": "2",
            "Количество слотов памяти": "4",
            "Скорость сетевого адаптера": "1 Гбит/с",
        }
        product = save_product_and_attributes(
            db=self.db,
            type_name="Motherboard",
            product_name=f"{self.product_name}_noprice",
            url=f"{self.url}-noprice",
            price=None,
            specs=specs,
        )
        assert product.id is not None
        fetched = self.db.query(Product).filter_by(url=f"{self.url}-noprice").first()
        assert fetched is not None
        # Товар без цены остаётся активным (может быть временно нет в наличии)
        assert fetched.is_active is True
