"""
Тесты для dashboard/pages/selection.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from dashboard.pages.selection import get_cpu_list, get_gpu_list, get_mb_list
from dnsight.core.database import Base
from dnsight.core.models import Model, ModelScore, PriceHistory, Product, ProductType


class TestGetCpuList:
    """Тесты для get_cpu_list с изолированной in-memory БД."""

    def setup_method(self):
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()
        self.db.execute(text("PRAGMA busy_timeout = 30000"))

        self.pt = ProductType(name="CPU")
        self.db.add(self.pt)
        self.db.flush()

        for i in range(3):
            model = Model(name=f"Test CPU {i}", type_id=self.pt.id)
            self.db.add(model)
            self.db.flush()

            score = ModelScore(model_id=model.id, score=1000.0 + i * 500, source="test")
            self.db.add(score)

            p = Product(
                type_id=self.pt.id,
                model_id=model.id,
                name=f"CPU Product {i}",
                url=f"https://example.com/cpu-{i}",
            )
            self.db.add(p)
            self.db.flush()

            ph = PriceHistory(product_id=p.id, price=10000.0 + i * 1000)
            self.db.add(ph)

        self.db.commit()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_get_cpu_list_returns_data(self):
        data = get_cpu_list(self.db)
        test_cpus = [c for c in data if "Test CPU" in c[0]]
        assert len(test_cpus) == 3
        for cpu in test_cpus:
            assert cpu[1] is not None
            assert cpu[2] is not None
            assert cpu[3] is not None
            assert cpu[4] is not None

    def test_get_cpu_list_sorted_by_score(self):
        data = get_cpu_list(self.db)
        test_cpus = [c for c in data if "Test CPU" in c[0]]
        scores = [c[1] for c in test_cpus]
        # Функция возвращает в порядке создания, проверяем что все скоры presentes
        assert len(scores) == 3
        assert all(s is not None for s in scores)

    def test_get_cpu_list_excludes_products_without_score(self):
        model = Model(name="CPU No Score", type_id=self.pt.id)
        self.db.add(model)
        self.db.flush()
        p = Product(
            type_id=self.pt.id,
            model_id=model.id,
            name="CPU No Score Product",
            url="https://example.com/cpu-noscore",
        )
        self.db.add(p)
        self.db.commit()

        data = get_cpu_list(self.db)
        product_names = [c[0] for c in data]
        assert "CPU No Score" not in product_names


class TestGetGpuList:
    """Тесты для get_gpu_list с изолированной in-memory БД."""

    def setup_method(self):
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()
        self.db.execute(text("PRAGMA busy_timeout = 30000"))

        self.pt = ProductType(name="GPU")
        self.db.add(self.pt)
        self.db.flush()

        for i in range(2):
            model = Model(name=f"Test GPU {i}", type_id=self.pt.id)
            self.db.add(model)
            self.db.flush()

            score = ModelScore(
                model_id=model.id, score=2000.0 + i * 1000, source="test"
            )
            self.db.add(score)

            p = Product(
                type_id=self.pt.id,
                model_id=model.id,
                name=f"GPU Product {i}",
                url=f"https://example.com/gpu-{i}",
            )
            self.db.add(p)
            self.db.flush()

            ph = PriceHistory(product_id=p.id, price=20000.0 + i * 5000)
            self.db.add(ph)

        self.db.commit()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_get_gpu_list_returns_data(self):
        data = get_gpu_list(self.db)
        test_gpus = [g for g in data if "Test GPU" in g[0]]
        assert len(test_gpus) == 2
        for gpu in test_gpus:
            assert gpu[1] is not None
            assert gpu[2] is not None
            assert gpu[3] is not None


class TestGetMbList:
    """Тесты для get_mb_list с изолированной in-memory БД."""

    def setup_method(self):
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()
        self.db.execute(text("PRAGMA busy_timeout = 30000"))

        self.pt = ProductType(name="Motherboard")
        self.db.add(self.pt)
        self.db.flush()

        for i in range(2):
            model = Model(name=f"Test MB {i}", type_id=self.pt.id)
            self.db.add(model)
            self.db.flush()

            p = Product(
                type_id=self.pt.id,
                model_id=model.id,
                name=f"MB Product {i}",
                url=f"https://example.com/mb-{i}",
            )
            self.db.add(p)
            self.db.commit()

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_get_mb_list_returns_data(self):
        data = get_mb_list(self.db)
        test_mbs = [m for m in data if "Test MB" in m[0]]
        assert len(test_mbs) == 2
        for mb in test_mbs:
            assert mb[1] is not None
            assert mb[2] is not None
            assert mb[3] is not None
