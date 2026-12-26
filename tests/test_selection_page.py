"""
Тесты для dashboard/pages/selection.py
"""
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, Session
from dnsight.core.database import Base
from dnsight.core.models import ProductType, Product, Model, ModelScore, Attribute, AttributeValue, PriceHistory
from dnsight.config.settings import ComponentType
from dnsight.config.attributes import ATTR_CPU_TDP
from dashboard.pages.selection import get_cpu_list, get_gpu_list, get_mb_list


class TestGetCpuList:
    """Тесты для get_cpu_list."""

    def setup_method(self):
        """Создаёт тестовую in-memory БД."""
        self.engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()

        # Создаём тип продукта CPU
        self.pt = ProductType(name="CPU")
        self.db.add(self.pt)
        self.db.flush()

        # Создаём модель и продукт
        self.model = Model(name="Test CPU", type_id=self.pt.id)
        self.db.add(self.model)
        self.db.flush()

        self.product = Product(
            type_id=self.pt.id,
            model_id=self.model.id,
            name="Test CPU Product",
            url="https://example.com/cpu"
        )
        self.db.add(self.product)
        self.db.flush()

        # Добавляем скор
        self.score = ModelScore(model_id=self.model.id, score=5000.0, source="test")
        self.db.add(self.score)
        self.db.commit()

        # Патчим SessionLocal
        self._session_patch = patch("dashboard.pages.selection.SessionLocal", return_value=self.db)
        self._session_patch.start()

    def teardown_method(self):
        self._session_patch.stop()
        self.db.close()
        self.engine.dispose()

    def test_get_cpu_list_with_score(self):
        """Возвращает список CPU со скором."""
        result = get_cpu_list(self.db)
        assert len(result) == 1
        cpu = result[0]
        assert cpu[0] == "Test CPU"  # имя модели
        assert cpu[1] == 5000.0  # score
        assert cpu[3] == 0.0  # benefit (нет цены, поэтому 0)

    def test_get_cpu_list_no_score(self):
        """CPU без скора не включается в результат."""
        # Создаём CPU без скора
        product_no_score = Product(
            type_id=self.pt.id,
            model_id=None,
            name="CPU No Score",
            url="https://example.com/cpu-no-score"
        )
        self.db.add(product_no_score)
        self.db.commit()

        result = get_cpu_list(self.db)
        names = [r[0] for r in result]
        assert "CPU No Score" not in names
        assert "Test CPU" in names


class TestGetGpuList:
    """Тесты для get_gpu_list."""

    def setup_method(self):
        """Создаёт тестовую in-memory БД."""
        self.engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()

        # Создаём тип продукта GPU
        self.pt = ProductType(name="GPU")
        self.db.add(self.pt)
        self.db.flush()

        # Создаём модель и продукт
        self.model = Model(name="Test GPU", type_id=self.pt.id)
        self.db.add(self.model)
        self.db.flush()

        self.product = Product(
            type_id=self.pt.id,
            model_id=self.model.id,
            name="Test GPU Product",
            url="https://example.com/gpu"
        )
        self.db.add(self.product)
        self.db.commit()

        # Патчим SessionLocal
        self._session_patch = patch("dashboard.pages.selection.SessionLocal", return_value=self.db)
        self._session_patch.start()

    def teardown_method(self):
        self._session_patch.stop()
        self.db.close()
        self.engine.dispose()

    def test_get_gpu_list_with_score(self):
        """Возвращает список GPU со скором."""
        # GPU без скора не должно быть в результате
        result = get_gpu_list(self.db)
        assert len(result) == 0

        # Добавляем скор
        self.score = ModelScore(model_id=self.model.id, score=8000.0, source="test")
        self.db.add(self.score)
        self.db.commit()

        result = get_gpu_list(self.db)
        assert len(result) == 1
        gpu = result[0]
        assert gpu[0] == "Test GPU"  # имя модели
        assert gpu[1] == 8000.0  # score


class TestGetMbList:
    """Тесты для get_mb_list."""

    def setup_method(self):
        """Создаёт тестовую in-memory БД."""
        self.engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()

        # Создаём тип продукта Motherboard
        self.pt = ProductType(name="Motherboard")
        self.db.add(self.pt)
        self.db.flush()

        # Создаём модель и продукт
        self.model = Model(name="Test MB", type_id=self.pt.id)
        self.db.add(self.model)
        self.db.flush()

        self.product = Product(
            type_id=self.pt.id,
            model_id=self.model.id,
            name="Test MB Product",
            url="https://example.com/mb"
        )
        self.db.add(self.product)
        self.db.commit()

        # Патчим SessionLocal
        self._session_patch = patch("dashboard.pages.selection.SessionLocal", return_value=self.db)
        self._session_patch.start()

    def teardown_method(self):
        self._session_patch.stop()
        self.db.close()
        self.engine.dispose()

    def test_get_mb_list(self):
        """Возвращает список материнских плат."""
        result = get_mb_list(self.db)
        assert len(result) == 1
        mb = result[0]
        assert mb[0] == "Test MB"  # имя модели
        assert mb[1] in (None, "")  # socket (нет атрибута)
        assert mb[2] == 0.0  # benefit
        assert mb[3] == self.product.id  # product_id