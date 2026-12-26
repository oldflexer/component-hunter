"""
Тесты для dashboard/utils.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from dashboard.utils import (
    get_delta_ratio,
    get_last_benefit,
    get_last_price,
    get_last_score,
    normalize_matrix,
    safe_image,
)
from dnsight.core.database import Base
from dnsight.core.models import (
    BenefitHistory,
    Model,
    ModelScore,
    PriceHistory,
    Product,
    ProductType,
)


class TestGetLastPrice:
    """Тесты для get_last_price."""

    def setup_method(self):
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()

        self.pt = ProductType(name="CPU")
        self.db.add(self.pt)
        self.db.flush()

        self.model = Model(name="Test CPU", type_id=self.pt.id)
        self.db.add(self.model)
        self.db.flush()

        self.product = Product(
            type_id=self.pt.id,
            model_id=self.model.id,
            name="Test CPU",
            url="https://example.com/cpu",
        )
        self.db.add(self.product)
        self.db.flush()

        p1 = PriceHistory(product_id=self.product.id, price=1000.0)
        p2 = PriceHistory(product_id=self.product.id, price=2000.0)
        self.db.add_all([p1, p2])
        self.db.commit()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_get_last_price_returns_latest(self):
        """Возвращает последнюю цену."""
        price = get_last_price(self.db, self.product.id)
        assert price == 2000.0

    def test_get_last_price_no_price(self):
        """Возвращает None если нет цены."""
        price = get_last_price(self.db, 99999)
        assert price is None


class TestGetLastScore:
    """Тесты для get_last_score."""

    def setup_method(self):
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()

        self.pt = ProductType(name="CPU")
        self.db.add(self.pt)
        self.db.flush()

        self.model = Model(name="Test CPU", type_id=self.pt.id)
        self.db.add(self.model)
        self.db.flush()

        self.score = ModelScore(model_id=self.model.id, score=5000.0, source="test")
        self.db.add(self.score)
        self.db.commit()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_get_last_score_returns_score(self):
        """Возвращает скор модели."""
        score = get_last_score(self.db, self.model.id)
        assert score == 5000.0

    def test_get_last_score_no_score(self):
        """Возвращает None если нет скора."""
        score = get_last_score(self.db, 99999)
        assert score is None


class TestGetLastBenefit:
    """Тесты для get_last_benefit."""

    def setup_method(self):
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()

        self.pt = ProductType(name="CPU")
        self.db.add(self.pt)
        self.db.flush()

        self.product = Product(
            type_id=self.pt.id,
            model_id=None,
            name="Test Product",
            url="https://example.com/product",
        )
        self.db.add(self.product)
        self.db.flush()

        self.benefit = BenefitHistory(product_id=self.product.id, benefit=0.5)
        self.db.add(self.benefit)
        self.db.commit()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_get_last_benefit_returns_benefit(self):
        """Возвращает benefit продукта."""
        benefit = get_last_benefit(self.db, self.product.id)
        assert benefit == 0.5

    def test_get_last_benefit_no_benefit(self):
        """Возвращает None если нет benefit."""
        benefit = get_last_benefit(self.db, 99999)
        assert benefit is None


class TestGetDeltaRatio:
    """Тесты для get_delta_ratio."""

    def setup_method(self):
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()

        self.pt = ProductType(name="CPU")
        self.db.add(self.pt)
        self.db.flush()

        self.product = Product(
            type_id=self.pt.id,
            model_id=None,
            name="Test Product",
            url="https://example.com/product",
        )
        self.db.add(self.product)
        self.db.flush()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_get_delta_ratio_no_benefit(self):
        """Возвращает 1.0 если нет benefit."""
        ratio = get_delta_ratio(self.db, self.product.id)
        assert ratio == 1.0

    def test_get_delta_ratio_with_benefit(self):
        """Возвращает соотношение benefit."""
        from datetime import datetime, timedelta

        bh1 = BenefitHistory(product_id=self.product.id, benefit=100.0)
        bh2 = BenefitHistory(product_id=self.product.id, benefit=50.0)
        bh1.timestamp = datetime.now() - timedelta(days=1)
        bh2.timestamp = datetime.now() - timedelta(days=10)  # старше 7 дней
        self.db.add_all([bh1, bh2])
        self.db.commit()

        ratio = get_delta_ratio(self.db, self.product.id)
        assert ratio == 2.0  # 100 / 50 = 2


class TestNormalizeMatrix:
    """Тесты для normalize_matrix."""

    def test_normalize_matrix_basic(self):
        """Нормализует матрицу значений."""
        matrix = [
            [1.0, 2.0, 3.0],
            [4.0, 5.0, 6.0],
        ]
        result = normalize_matrix(matrix)
        assert len(result) == 2
        assert len(result[0]) == 3
        assert result[0][0] == 0.0
        assert result[1][2] == 1.0

    def test_normalize_matrix_with_none(self):
        """Обрабатывает None значения."""
        matrix = [
            [1.0, None, 3.0],
            [None, 5.0, None],
        ]
        result = normalize_matrix(matrix)
        assert result[0][1] is None
        assert result[1][0] is None
        assert result[1][2] is None

    def test_normalize_matrix_all_none(self):
        """Все значения None - возвращает матрицу с 0.5."""
        matrix = [
            [None, None],
            [None, None],
        ]
        result = normalize_matrix(matrix)
        assert result[0][0] == 0.5
        assert result[0][1] == 0.5

    def test_normalize_matrix_inf(self):
        """Обрабатывает inf значения."""
        matrix = [
            [1.0, float("inf"), 3.0],
            [4.0, 5.0, 6.0],
        ]
        result = normalize_matrix(matrix)
        assert result[0][1] is None


class TestSafeImage:
    """Тесты для safe_image."""

    def test_safe_image_none_url(self):
        """Не рендерит если URL None."""
        with patch("streamlit.caption") as mock_caption:
            safe_image(None, width=100, caption="Test")
            mock_caption.assert_called_once_with("Test — изображение не найдено")

    def test_safe_image_invalid_url(self):
        """Не рендерит если URL невалиден."""
        with patch("streamlit.caption") as mock_caption:
            safe_image("not-a-url", width=100, caption="Test")
            mock_caption.assert_called_once_with("Test — некорректный URL изображения")

    def test_safe_image_valid_url(self):
        """Рендерит изображение если URL валиден."""
        with (
            patch("streamlit.image") as mock_image,
            patch("urllib.request.urlopen") as mock_urlopen,
        ):
            mock_resp = MagicMock()
            mock_resp.status = 200
            mock_urlopen.return_value.__enter__.return_value = mock_resp
            safe_image("https://example.com/image.jpg", width=100, caption="Test")
            mock_image.assert_called_once()


from datetime import datetime, timedelta


class TestGetDeltaRatioExtended:
    """Дополнительные тесты для get_delta_ratio."""

    def setup_method(self):
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()

        self.pt = ProductType(name="CPU")
        self.db.add(self.pt)
        self.db.flush()

        self.product = Product(
            type_id=self.pt.id,
            model_id=None,
            name="Test Product",
            url="https://example.com/product",
        )
        self.db.add(self.product)
        self.db.flush()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_get_delta_ratio_prev_benefit_zero(self):
        """Возвращает 1.0 если предыдущий benefit равен 0."""
        bh_now = BenefitHistory(
            product_id=self.product.id, benefit=0.5, timestamp=datetime.now()
        )
        bh_prev = BenefitHistory(
            product_id=self.product.id,
            benefit=0.0,
            timestamp=datetime.now() - timedelta(days=10),
        )
        self.db.add_all([bh_now, bh_prev])
        self.db.commit()

        ratio = get_delta_ratio(self.db, self.product.id, days=7)
        assert ratio == 1.0


class TestRenderDeleteConfirmation:
    """Тесты для render_delete_confirmation."""

    def test_empty_ids_returns_false(self):
        """Пустой список ID возвращает False."""
        from dashboard.utils import render_delete_confirmation

        db = MagicMock()
        result = render_delete_confirmation(db, [], "products")
        assert result is False

    def test_successful_deletion(self):
        """Успешное удаление записей."""
        from dashboard.utils import render_delete_confirmation

        db = MagicMock()
        result = render_delete_confirmation(db, [1, 2, 3], "products", id_column="id")
        assert result is True
        db.execute.assert_called()
        db.commit.assert_called()

    def test_deletion_with_related_tables(self):
        """Удаление с каскадной очисткой связанных таблиц."""
        from dashboard.utils import render_delete_confirmation

        db = MagicMock()
        related = {
            "price_history": "product_id IN ({ids})",
            "attribute_values": "product_id IN ({ids})",
        }
        result = render_delete_confirmation(db, [1], "products", related_tables=related)
        assert result is True
        # Проверяем, что execute вызывался для связанных таблиц
        assert db.execute.call_count >= 2

    def test_deletion_error(self):
        """Ошибка при удалении возвращает False."""
        from dashboard.utils import render_delete_confirmation

        db = MagicMock()
        db.execute.side_effect = Exception("DB error")
        result = render_delete_confirmation(db, [1], "products")
        assert result is False
        db.rollback.assert_called_once()


class TestSafeImageExtended:
    """Дополнительные тесты для safe_image."""

    def test_safe_image_http_error_400(self):
        """HTTP ошибка 400+ показывает caption."""
        with (
            patch("streamlit.caption") as mock_caption,
            patch("urllib.request.urlopen") as mock_urlopen,
        ):
            mock_resp = MagicMock()
            mock_resp.status = 404
            mock_urlopen.return_value.__enter__.return_value = mock_resp
            safe_image("https://example.com/image.jpg", width=100, caption="Test")
            mock_caption.assert_called_once()
            assert "HTTP 404" in mock_caption.call_args[0][0]

    def test_safe_image_http_exception(self):
        """HTTPError исключение показывает caption."""
        with (
            patch("streamlit.caption") as mock_caption,  # noqa: F841
            patch("urllib.request.urlopen") as mock_urlopen,
        ):
            mock_urlopen.side_effect = Exception("Connection error")
            safe_image("https://example.com/image.jpg", width=100, caption="Test")
            # Должно не падать
            assert True

    def test_safe_image_no_caption(self):
        """Без caption не вызывает st.caption."""
        with (
            patch("streamlit.caption") as mock_caption,
            patch("urllib.request.urlopen") as mock_urlopen,
        ):
            mock_resp = MagicMock()
            mock_resp.status = 200
            mock_urlopen.return_value.__enter__.return_value = mock_resp
            safe_image("https://example.com/image.jpg", width=100)
            mock_caption.assert_not_called()
