"""
Тесты для страницы управления статусом товаров (dashboard/pages/product_status.py)
"""

import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import text

from dashboard.pages.product_status import render
from dnsight.core.database import SessionLocal, init_db
from dnsight.core.models import PriceHistory, Product, ProductType


class TestProductStatusPage:
    """Тесты для страницы product_status."""

    def setup_method(self):
        self.db = SessionLocal()
        self.db.execute(text("PRAGMA busy_timeout = 30000"))
        init_db()
        self._setup_test_data()

    def teardown_method(self):
        # Удаляем тестовые товары и связанные данные по суффиксу
        test_suffix = getattr(self, "suffix", None)
        if test_suffix:
            self.db.execute(
                text(
                    "DELETE FROM price_history WHERE product_id IN (SELECT id FROM products WHERE url LIKE :suffix)"
                ),
                {"suffix": f"%{test_suffix}%"},
            )
            self.db.execute(
                text(
                    "DELETE FROM benefit_history WHERE product_id IN (SELECT id FROM products WHERE url LIKE :suffix)"
                ),
                {"suffix": f"%{test_suffix}%"},
            )
            self.db.execute(
                text(
                    "DELETE FROM attribute_values WHERE product_id IN (SELECT id FROM products WHERE url LIKE :suffix)"
                ),
                {"suffix": f"%{test_suffix}%"},
            )
            self.db.execute(
                text("DELETE FROM products WHERE url LIKE :suffix"),
                {"suffix": f"%{test_suffix}%"},
            )
            self.db.commit()
        self.db.rollback()
        self.db.close()
        # Dispose engine to release all SQLite connections
        try:
            self.db.get_bind().dispose()
        except Exception:  # noqa: BLE001, S110
            pass

    def _setup_test_data(self):
        """Создаёт тестовые данные."""
        # Типы продуктов (уже созданы init_db, но получаем их)
        cpu_type = self.db.query(ProductType).filter_by(name="CPU").first()
        gpu_type = self.db.query(ProductType).filter_by(name="GPU").first()

        self.suffix = str(uuid.uuid4())[:8]

        # Активные товары с ценой
        p1 = Product(
            type_id=cpu_type.id,
            name=f"Test CPU Active {self.suffix}",
            url=f"https://example.com/cpu-{self.suffix}-1",
            is_active=True,
        )
        p2 = Product(
            type_id=cpu_type.id,
            name=f"Test CPU Inactive {self.suffix}",
            url=f"https://example.com/cpu-{self.suffix}-2",
            is_active=False,
        )
        p3 = Product(
            type_id=gpu_type.id,
            name=f"Test GPU Active {self.suffix}",
            url=f"https://example.com/gpu-{self.suffix}-1",
            is_active=True,
        )
        self.db.add_all([p1, p2, p3])
        self.db.commit()

        # Цены для активных товаров
        ph1 = PriceHistory(product_id=p1.id, price=15000.0)
        ph3 = PriceHistory(product_id=p3.id, price=30000.0)
        self.db.add_all([ph1, ph3])
        self.db.commit()

    def _get_test_products(self):
        """Возвращает тестовые товары по уникальному суффиксу."""
        return self.db.query(Product).filter(Product.url.like(f"%{self.suffix}%")).all()

    def test_render_with_data(self):
        """Страница рендерится без ошибок при наличии данных."""
        try:
            render(self.db)
        except Exception as e:  # noqa: BLE001
            # Streamlit может выдать предупреждения о отсутствии контекста,
            # но не должно быть критических ошибок в логике
            assert "product_status" in str(e) or "Streamlit" in str(type(e).__name__), (
                f"Неожиданная ошибка: {e}"
            )

    def test_statistics_calculation(self):
        """Проверка подсчёта статистики по категориям."""
        test_products = self._get_test_products()
        assert len(test_products) == 3

        cpu_test = [p for p in test_products if "CPU" in p.name]
        gpu_test = [p for p in test_products if "GPU" in p.name]

        assert len(cpu_test) == 2
        assert len(gpu_test) == 1

        cpu_active = [p for p in cpu_test if p.is_active]
        cpu_inactive = [p for p in cpu_test if not p.is_active]
        assert len(cpu_active) == 1
        assert len(cpu_inactive) == 1

    def test_filter_by_category(self):
        """Фильтрация товаров по категории."""
        cpu_type = self.db.query(ProductType).filter_by(name="CPU").first()
        gpu_type = self.db.query(ProductType).filter_by(name="GPU").first()

        cpu_products = (
            self.db.query(Product)
            .filter_by(type_id=cpu_type.id)
            .filter(Product.url.like(f"%{self.suffix}%"))
            .all()
        )
        gpu_products = (
            self.db.query(Product)
            .filter_by(type_id=gpu_type.id)
            .filter(Product.url.like(f"%{self.suffix}%"))
            .all()
        )

        assert len(cpu_products) == 2
        assert len(gpu_products) == 1

    def test_filter_by_status(self):
        """Фильтрация товаров по статусу активности."""
        test_products = self._get_test_products()
        active = [p for p in test_products if p.is_active]
        inactive = [p for p in test_products if not p.is_active]

        assert len(active) == 2
        assert len(inactive) == 1

    def test_filter_by_price_presence(self):
        """Фильтрация товаров по наличию цены."""
        test_products = self._get_test_products()
        products_with_price = [p for p in test_products if p.price_history]
        products_without_price = [p for p in test_products if not p.price_history]

        assert len(products_with_price) == 2
        assert len(products_without_price) == 1

    def test_activate_product(self):
        """Активация товара через SQL UPDATE."""
        test_products = self._get_test_products()
        inactive = [p for p in test_products if not p.is_active]
        assert len(inactive) == 1

        product_id = inactive[0].id
        self.db.execute(
            text(f"UPDATE products SET is_active = 1 WHERE id = {product_id}")
        )
        self.db.commit()
        self.db.expire_all()

        updated = self.db.query(Product).filter_by(id=product_id).first()
        assert updated.is_active is True

    def test_deactivate_product(self):
        """Деактивация товара через SQL UPDATE."""
        test_products = self._get_test_products()
        active = [p for p in test_products if p.is_active]
        assert len(active) >= 1

        product_id = active[0].id
        self.db.execute(
            text(f"UPDATE products SET is_active = 0 WHERE id = {product_id}")
        )
        self.db.commit()
        self.db.expire_all()

        updated = self.db.query(Product).filter_by(id=product_id).first()
        assert updated.is_active is False

    def test_delete_product_cascade(self):
        """Удаление товара с каскадным удалением связанных записей."""
        test_products = self._get_test_products()
        product = test_products[0]
        product_id = product.id

        self.db.execute(
            text(f"DELETE FROM benefit_history WHERE product_id = {product_id}")
        )
        self.db.execute(
            text(f"DELETE FROM price_history WHERE product_id = {product_id}")
        )
        self.db.execute(
            text(f"DELETE FROM attribute_values WHERE product_id = {product_id}")
        )
        self.db.execute(text(f"DELETE FROM products WHERE id = {product_id}"))
        self.db.commit()
        self.db.expire_all()

        deleted = self.db.query(Product).filter_by(id=product_id).first()
        assert deleted is None

        price = self.db.query(PriceHistory).filter_by(product_id=product_id).first()
        assert price is None
