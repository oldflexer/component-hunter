"""
Тесты для dashboard/utils.py
"""

import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from dashboard.utils import (
    get_delta_ratio,
    get_last_benefit,
    get_last_price,
    get_last_score,
    normalize_matrix,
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
        self.db.execute(text("PRAGMA busy_timeout = 30000"))

        pt = ProductType(name="CPU")
        self.db.add(pt)
        self.db.flush()

        p = Product(type_id=pt.id, name="Test CPU", url="https://example.com/cpu")
        self.db.add(p)
        self.db.flush()

        ph1 = PriceHistory(
            product_id=p.id, price=1000.0, timestamp=datetime(2026, 1, 1, 10, 0, 0)
        )
        ph2 = PriceHistory(
            product_id=p.id, price=2000.0, timestamp=datetime(2026, 1, 2, 10, 0, 0)
        )
        ph3 = PriceHistory(
            product_id=p.id, price=1500.0, timestamp=datetime(2026, 1, 3, 10, 0, 0)
        )
        self.db.add_all([ph1, ph2, ph3])
        self.db.commit()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_get_last_price_returns_latest(self):
        """Возвращает последнюю цену по временной метке."""
        price = get_last_price(self.db, 1)
        assert price == 1500.0

    def test_get_last_price_no_history(self):
        """Возвращает None если нет истории цен."""
        price = get_last_price(self.db, 999)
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
        self.db.execute(text("PRAGMA busy_timeout = 30000"))

        pt = ProductType(name="CPU")
        self.db.add(pt)
        self.db.flush()

        m = Model(name="Test CPU", type_id=pt.id)
        self.db.add(m)
        self.db.flush()

        ms1 = ModelScore(
            model_id=m.id, score=1000.0, updated_at=datetime(2026, 1, 1, 10, 0, 0)
        )
        ms2 = ModelScore(
            model_id=m.id, score=2000.0, updated_at=datetime(2026, 1, 2, 10, 0, 0)
        )
        self.db.add_all([ms1, ms2])
        self.db.commit()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_get_last_score_returns_latest(self):
        """Возвращает последний скор по времени обновления."""
        score = get_last_score(self.db, 1)
        assert score == 2000.0

    def test_get_last_score_no_history(self):
        """Возвращает None если нет истории скоров."""
        score = get_last_score(self.db, 999)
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
        self.db.execute(text("PRAGMA busy_timeout = 30000"))

        pt = ProductType(name="CPU")
        self.db.add(pt)
        self.db.flush()

        p = Product(type_id=pt.id, name="Test CPU", url="https://example.com/cpu")
        self.db.add(p)
        self.db.flush()

        bh1 = BenefitHistory(
            product_id=p.id, benefit=0.5, timestamp=datetime(2026, 1, 1, 10, 0, 0)
        )
        bh2 = BenefitHistory(
            product_id=p.id, benefit=0.8, timestamp=datetime(2026, 1, 2, 10, 0, 0)
        )
        self.db.add_all([bh1, bh2])
        self.db.commit()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_get_last_benefit_returns_latest(self):
        """Возвращает последний benefit по временной метке."""
        benefit = get_last_benefit(self.db, 1)
        assert benefit == 0.8

    def test_get_last_benefit_no_history(self):
        """Возвращает None если нет истории benefit."""
        benefit = get_last_benefit(self.db, 999)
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
        self.db.execute(text("PRAGMA busy_timeout = 30000"))

        pt = ProductType(name="CPU")
        self.db.add(pt)
        self.db.flush()

        self.p = Product(type_id=pt.id, name="Test CPU", url="https://example.com/cpu")
        self.db.add(self.p)
        self.db.flush()

        bh_now = BenefitHistory(
            product_id=self.p.id, benefit=0.5, timestamp=datetime(2026, 1, 15, 10, 0, 0)
        )
        bh_prev = BenefitHistory(
            product_id=self.p.id, benefit=0.25, timestamp=datetime(2026, 1, 8, 10, 0, 0)
        )
        self.db.add_all([bh_now, bh_prev])
        self.db.commit()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_get_delta_ratio_normal(self):
        """Возвращает отношение текущего benefit к предыдущему."""
        now = datetime.now()
        prev = now - timedelta(days=10)  # Должно быть старше 7 дней (cutoff)
        bh_now = BenefitHistory(product_id=self.p.id, benefit=0.5, timestamp=now)
        bh_prev = BenefitHistory(product_id=self.p.id, benefit=0.25, timestamp=prev)
        self.db.add_all([bh_now, bh_prev])
        self.db.commit()

        ratio = get_delta_ratio(self.db, self.p.id, days=7)
        assert ratio == 2.0  # 0.5 / 0.25

    def test_get_delta_ratio_no_history(self):
        """Возвращает 1.0 если нет истории."""
        ratio = get_delta_ratio(self.db, 999, days=7)
        assert ratio == 1.0

    def test_get_delta_ratio_zero_benefit(self):
        """Возвращает 1.0 если benefit равен 0."""
        p = Product(type_id=1, name="Zero Benefit", url="https://example.com/zero")
        self.db.add(p)
        self.db.flush()
        bh = BenefitHistory(
            product_id=p.id, benefit=0.0, timestamp=datetime(2026, 1, 15, 10, 0, 0)
        )
        self.db.add(bh)
        self.db.commit()

        ratio = get_delta_ratio(self.db, p.id, days=7)
        assert ratio == 1.0


class TestNormalizeMatrix:
    """Тесты для normalize_matrix."""

    def test_normalize_matrix_normal(self):
        """Нормализация обычной матрицы."""
        matrix = [
            [1.0, 2.0, 3.0],
            [4.0, 5.0, 6.0],
            [7.0, 8.0, 9.0],
        ]
        result = normalize_matrix(matrix)
        assert result[0][0] == 0.0
        assert result[2][2] == 1.0
        assert result[1][1] == 0.5

    def test_normalize_matrix_all_same(self):
        """Все значения одинаковы - возвращает 0.5."""
        matrix = [
            [5.0, 5.0],
            [5.0, 5.0],
        ]
        result = normalize_matrix(matrix)
        assert result[0][0] == 0.5
        assert result[1][1] == 0.5

    def test_normalize_matrix_empty(self):
        """Пустая матрица - возвращает матрицу с пустыми строками."""
        matrix = [[]]
        result = normalize_matrix(matrix)
        assert result == [[]]

    def test_normalize_matrix_with_none(self):
        """Матрица с None значениями."""
        matrix = [
            [1.0, None, 3.0],
            [None, 5.0, None],
        ]
        result = normalize_matrix(matrix)
        assert result[0][0] == 0.0
        assert result[0][1] is None
        assert result[0][2] == 0.5  # (3-1)/(5-1) = 0.5
        assert result[1][0] is None
        assert result[1][1] == 1.0  # (5-1)/(5-1) = 1.0
        assert result[1][2] is None

    def test_normalize_matrix_with_inf(self):
        """Матрица с inf значениями."""
        matrix = [
            [1.0, float("inf"), 3.0],
        ]
        result = normalize_matrix(matrix)
        assert result[0][0] == 0.0
        assert result[0][1] is None
        assert result[0][2] == 1.0

    def test_normalize_matrix_with_nan(self):
        """Матрица с NaN значениями."""
        matrix = [
            [1.0, float("nan"), 3.0],
        ]
        result = normalize_matrix(matrix)
        assert result[0][0] == 0.0
        assert result[0][1] is None
        assert result[0][2] == 1.0
