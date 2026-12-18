"""
Тесты для dashboard/pages/selection.py
"""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from dashboard.pages.selection import get_cpu_list, get_gpu_list, get_mb_list
from dnsight.core.database import Base
from dnsight.core.models import Model, ModelScore, Product, ProductType


class TestGetCpuList:
    """Тесты для get_cpu_list."""

    def setup_method(self):
        """Создаёт тестовую in-memory БД."""
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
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
            url="https://example.com/cpu",
        )
        self.db.add(self.product)
        self.db.flush()

        # Добавляем скор
        self.score = ModelScore(model_id=self.model.id, score=5000.0, source="test")
        self.db.add(self.score)
        self.db.commit()

        # Патчим SessionLocal
        self._session_patch = patch(
            "dashboard.pages.selection.SessionLocal", return_value=self.db
        )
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
            url="https://example.com/cpu-no-score",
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
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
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
            url="https://example.com/gpu",
        )
        self.db.add(self.product)
        self.db.commit()

        # Патчим SessionLocal
        self._session_patch = patch(
            "dashboard.pages.selection.SessionLocal", return_value=self.db
        )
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
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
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
            url="https://example.com/mb",
        )
        self.db.add(self.product)
        self.db.commit()

        # Патчим SessionLocal
        self._session_patch = patch(
            "dashboard.pages.selection.SessionLocal", return_value=self.db
        )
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


class TestRender:
    """Тесты для render."""

    @patch("dashboard.pages.selection.st")
    @patch("dashboard.pages.selection.get_cpu_list")
    @patch("dashboard.pages.selection.get_gpu_list")
    @patch("dashboard.pages.selection.get_mb_list")
    def test_render_with_data(self, mock_get_mb, mock_get_gpu, mock_get_cpu, mock_st):
        """Render отображает вкладки и данные когда есть компоненты."""
        mock_get_cpu.return_value = [("Test CPU", 5000.0, "AM4", 0.5, 1)]
        mock_get_gpu.return_value = [("Test GPU", 8000.0, 0.8, 2)]
        mock_get_mb.return_value = [("Test MB", "AM4", 0.6, 3)]

        mock_tabs = [MagicMock() for _ in range(4)]
        mock_st.tabs.return_value = mock_tabs
        # selectbox вызывается 4 раза: cpu_select, gpu_select, mb_select, cpu_select_mb
        mock_st.selectbox.side_effect = ["Test CPU", "Test GPU", "Test MB", "Test CPU"]
        mock_st.dataframe.return_value = None

        from dashboard.pages.selection import render

        db = MagicMock()
        render(db)

        mock_st.markdown.assert_called()
        mock_st.tabs.assert_called()
        mock_st.subheader.assert_called()

    @patch("dashboard.pages.selection.st")
    @patch("dashboard.pages.selection.get_cpu_list")
    @patch("dashboard.pages.selection.get_gpu_list")
    @patch("dashboard.pages.selection.get_mb_list")
    def test_render_no_cpus(self, mock_get_mb, mock_get_gpu, mock_get_cpu, mock_st):
        """Render обрабатывает случай когда нет CPU."""
        mock_get_cpu.return_value = []
        mock_get_gpu.return_value = [("Test GPU", 8000.0, 0.8, 2)]
        mock_get_mb.return_value = [("Test MB", "AM4", 0.6, 3)]

        mock_tabs = [MagicMock() for _ in range(4)]
        mock_st.tabs.return_value = mock_tabs
        # Когда CPU пуст, первый selectbox (cpu_select) не вызывается,
        # поэтому первый вызов - для GPU
        mock_st.selectbox.side_effect = ["Test GPU", "Test MB", "Test CPU"]
        mock_st.dataframe.return_value = None

        from dashboard.pages.selection import render

        db = MagicMock()
        render(db)

        mock_st.markdown.assert_called()
        mock_st.tabs.assert_called()
        mock_st.markdown.assert_called()
        mock_st.tabs.assert_called()


class TestRenderGpuTab:
    """Тесты для вкладки GPU под CPU."""

    @patch("dashboard.pages.selection.st")
    @patch("dashboard.pages.selection.get_cpu_list")
    @patch("dashboard.pages.selection.get_gpu_list")
    @patch("dashboard.pages.selection.get_mb_list")
    def test_render_gpu_tab_optimal_match(
        self, mock_get_mb, mock_get_gpu, mock_get_cpu, mock_st
    ):
        """Вкладка GPU под CPU с оптимальным совпадением."""
        mock_get_cpu.return_value = [("Test CPU", 5000.0, "AM4", 0.5, 1)]
        mock_get_gpu.return_value = [("Test GPU", 10000.0, 0.8, 2)]
        mock_get_mb.return_value = []

        mock_tabs = [MagicMock() for _ in range(4)]
        mock_st.tabs.return_value = mock_tabs
        mock_st.selectbox.side_effect = ["Test CPU", "Test GPU", "Test CPU"]
        mock_st.dataframe.return_value = None

        from dashboard.pages.selection import GPU_TARGET_MULTIPLIER, render

        db = MagicMock()
        render(db)

        mock_st.subheader.assert_any_call(
            "Выберите CPU, чтобы увидеть рекомендуемые GPU"
        )
        mock_st.info.assert_any_call(
            f"Целевой балл GPU: {5000.0 * GPU_TARGET_MULTIPLIER:.0f}"
        )


class TestRenderGpuTabNoCpus:
    """Тесты для вкладки GPU под CPU без CPU."""

    @patch("dashboard.pages.selection.st")
    @patch("dashboard.pages.selection.get_cpu_list")
    @patch("dashboard.pages.selection.get_gpu_list")
    @patch("dashboard.pages.selection.get_mb_list")
    def test_render_gpu_tab_no_cpus(
        self, mock_get_mb, mock_get_gpu, mock_get_cpu, mock_st
    ):
        """Вкладка GPU под CPU когда нет CPU."""
        mock_get_cpu.return_value = []
        mock_get_gpu.return_value = [("Test GPU", 8000.0, 0.8, 2)]
        mock_get_mb.return_value = []

        mock_tabs = [MagicMock() for _ in range(4)]
        mock_st.tabs.return_value = mock_tabs
        mock_st.selectbox.side_effect = ["Test GPU"]
        mock_st.dataframe.return_value = None

        from dashboard.pages.selection import render

        db = MagicMock()
        render(db)

        mock_st.info.assert_any_call("Нет CPU с баллами PassMark")


class TestRenderGpuTabNoGpus:
    """Тесты для вкладки GPU под CPU без GPU."""

    @patch("dashboard.pages.selection.st")
    @patch("dashboard.pages.selection.get_cpu_list")
    @patch("dashboard.pages.selection.get_gpu_list")
    @patch("dashboard.pages.selection.get_mb_list")
    def test_render_gpu_tab_no_gpus(
        self, mock_get_mb, mock_get_gpu, mock_get_cpu, mock_st
    ):
        """Вкладка GPU под CPU когда нет GPU."""
        mock_get_cpu.return_value = [("Test CPU", 5000.0, "AM4", 0.5, 1)]
        mock_get_gpu.return_value = []
        mock_get_mb.return_value = []

        mock_tabs = [MagicMock() for _ in range(4)]
        mock_st.tabs.return_value = mock_tabs
        mock_st.selectbox.side_effect = ["Test CPU", "Test CPU"]
        mock_st.dataframe.return_value = None

        from dashboard.pages.selection import render

        db = MagicMock()
        render(db)

        mock_st.info.assert_any_call("Нет GPU с баллами PassMark")


class TestRenderCpuTab:
    """Тесты для вкладки CPU под GPU."""

    @patch("dashboard.pages.selection.st")
    @patch("dashboard.pages.selection.get_cpu_list")
    @patch("dashboard.pages.selection.get_gpu_list")
    @patch("dashboard.pages.selection.get_mb_list")
    def test_render_cpu_tab_optimal_match(
        self, mock_get_mb, mock_get_gpu, mock_get_cpu, mock_st
    ):
        """Вкладка CPU под GPU с оптимальным совпадением."""
        mock_get_cpu.return_value = [("Test CPU", 5000.0, "AM4", 0.5, 1)]
        mock_get_gpu.return_value = [("Test GPU", 10000.0, 0.8, 2)]
        mock_get_mb.return_value = []

        mock_tabs = [MagicMock() for _ in range(4)]
        mock_st.tabs.return_value = mock_tabs
        mock_st.selectbox.side_effect = ["Test CPU", "Test GPU", "Test CPU"]
        mock_st.dataframe.return_value = None

        from dashboard.pages.selection import GPU_TARGET_MULTIPLIER, render

        db = MagicMock()
        render(db)

        mock_st.subheader.assert_any_call(
            "Выберите GPU, чтобы увидеть рекомендуемые CPU"
        )
        mock_st.info.assert_any_call(
            f"Целевой балл CPU: {10000.0 / GPU_TARGET_MULTIPLIER:.0f}"
        )

    @patch("dashboard.pages.selection.st")
    @patch("dashboard.pages.selection.get_cpu_list")
    @patch("dashboard.pages.selection.get_gpu_list")
    @patch("dashboard.pages.selection.get_mb_list")
    def test_render_cpu_tab_no_gpus(
        self, mock_get_mb, mock_get_gpu, mock_get_cpu, mock_st
    ):
        """Вкладка CPU под GPU когда нет GPU."""
        mock_get_cpu.return_value = [("Test CPU", 5000.0, "AM4", 0.5, 1)]
        mock_get_gpu.return_value = []
        mock_get_mb.return_value = []

        mock_tabs = [MagicMock() for _ in range(4)]
        mock_st.tabs.return_value = mock_tabs
        mock_st.selectbox.side_effect = ["Test CPU", "Test CPU"]
        mock_st.dataframe.return_value = None

        from dashboard.pages.selection import render

        db = MagicMock()
        render(db)

        mock_st.info.assert_any_call("Нет GPU с баллами PassMark")
        mock_st.info.assert_any_call("Нет GPU с баллами PassMark")


class TestRenderCpuMbTab:
    """Тесты для вкладки CPU под MB."""

    @patch("dashboard.pages.selection.st")
    @patch("dashboard.pages.selection.get_cpu_list")
    @patch("dashboard.pages.selection.get_gpu_list")
    @patch("dashboard.pages.selection.get_mb_list")
    def test_render_cpu_mb_tab_compatible(
        self, mock_get_mb, mock_get_gpu, mock_get_cpu, mock_st
    ):
        """Вкладка CPU под MB с совместимыми CPU."""
        mock_get_cpu.return_value = [("Test CPU", 5000.0, "AM4", 0.5, 1)]
        mock_get_gpu.return_value = []
        mock_get_mb.return_value = [("Test MB", "AM4", 0.6, 3)]

        mock_tabs = [MagicMock() for _ in range(4)]
        mock_st.tabs.return_value = mock_tabs
        mock_st.selectbox.side_effect = ["Test CPU", "Test MB", "Test CPU"]
        mock_st.dataframe.return_value = None

        from dashboard.pages.selection import render

        db = MagicMock()
        render(db)

        mock_st.subheader.assert_any_call(
            "Выберите материнскую плату, чтобы увидеть совместимые CPU"
        )
        mock_st.info.assert_any_call("Сокет: AM4")

    @patch("dashboard.pages.selection.st")
    @patch("dashboard.pages.selection.get_cpu_list")
    @patch("dashboard.pages.selection.get_gpu_list")
    @patch("dashboard.pages.selection.get_mb_list")
    def test_render_cpu_mb_tab_no_compatible(
        self, mock_get_mb, mock_get_gpu, mock_get_cpu, mock_st
    ):
        """Вкладка CPU под MB когда нет совместимых CPU."""
        mock_get_cpu.return_value = [("Test CPU", 5000.0, "LGA1700", 0.5, 1)]
        mock_get_gpu.return_value = []
        mock_get_mb.return_value = [("Test MB", "AM4", 0.6, 3)]

        mock_tabs = [MagicMock() for _ in range(4)]
        mock_st.tabs.return_value = mock_tabs
        mock_st.selectbox.side_effect = ["Test CPU", "Test MB", "Test CPU"]
        mock_st.dataframe.return_value = None

        from dashboard.pages.selection import render

        db = MagicMock()
        render(db)

        mock_st.info.assert_any_call("Нет совместимых CPU")

    @patch("dashboard.pages.selection.st")
    @patch("dashboard.pages.selection.get_cpu_list")
    @patch("dashboard.pages.selection.get_gpu_list")
    @patch("dashboard.pages.selection.get_mb_list")
    def test_render_cpu_mb_tab_no_mbs(
        self, mock_get_mb, mock_get_gpu, mock_get_cpu, mock_st
    ):
        """Вкладка CPU под MB когда нет MB."""
        mock_get_cpu.return_value = [("Test CPU", 5000.0, "AM4", 0.5, 1)]
        mock_get_gpu.return_value = []
        mock_get_mb.return_value = []

        mock_tabs = [MagicMock() for _ in range(4)]
        mock_st.tabs.return_value = mock_tabs
        mock_st.selectbox.side_effect = ["Test CPU", "Test CPU"]
        mock_st.dataframe.return_value = None

        from dashboard.pages.selection import render

        db = MagicMock()
        render(db)

        mock_st.info.assert_any_call("Нет MB с указанным сокетом")


class TestRenderMbCpuTab:
    """Тесты для вкладки MB под CPU."""

    @patch("dashboard.pages.selection.st")
    @patch("dashboard.pages.selection.get_cpu_list")
    @patch("dashboard.pages.selection.get_gpu_list")
    @patch("dashboard.pages.selection.get_mb_list")
    def test_render_mb_cpu_tab_compatible(
        self, mock_get_mb, mock_get_gpu, mock_get_cpu, mock_st
    ):
        """Вкладка MB под CPU с совместимыми MB."""
        mock_get_cpu.return_value = [("Test CPU", 5000.0, "AM4", 0.5, 1)]
        mock_get_gpu.return_value = []
        mock_get_mb.return_value = [("Test MB", "AM4", 0.6, 3)]

        mock_tabs = [MagicMock() for _ in range(4)]
        mock_st.tabs.return_value = mock_tabs
        mock_st.selectbox.side_effect = ["Test CPU", "Test MB", "Test CPU"]
        mock_st.dataframe.return_value = None

        from dashboard.pages.selection import render

        db = MagicMock()
        render(db)

        mock_st.subheader.assert_any_call(
            "Выберите процессор, чтобы увидеть совместимые материнские платы"
        )
        mock_st.info.assert_any_call("Сокет: AM4")

    @patch("dashboard.pages.selection.st")
    @patch("dashboard.pages.selection.get_cpu_list")
    @patch("dashboard.pages.selection.get_gpu_list")
    @patch("dashboard.pages.selection.get_mb_list")
    def test_render_mb_cpu_tab_no_compatible(
        self, mock_get_mb, mock_get_gpu, mock_get_cpu, mock_st
    ):
        """Вкладка MB под CPU когда нет совместимых MB."""
        mock_get_cpu.return_value = [("Test CPU", 5000.0, "LGA1700", 0.5, 1)]
        mock_get_gpu.return_value = []
        mock_get_mb.return_value = [("Test MB", "AM4", 0.6, 3)]

        mock_tabs = [MagicMock() for _ in range(4)]
        mock_st.tabs.return_value = mock_tabs
        mock_st.selectbox.side_effect = ["Test CPU", "Test MB", "Test CPU"]
        mock_st.dataframe.return_value = None

        from dashboard.pages.selection import render

        db = MagicMock()
        render(db)

        mock_st.info.assert_any_call("Нет совместимых MB")

    @patch("dashboard.pages.selection.st")
    @patch("dashboard.pages.selection.get_cpu_list")
    @patch("dashboard.pages.selection.get_gpu_list")
    @patch("dashboard.pages.selection.get_mb_list")
    def test_render_mb_cpu_tab_no_cpus(
        self, mock_get_mb, mock_get_gpu, mock_get_cpu, mock_st
    ):
        """Вкладка MB под CPU когда нет CPU."""
        mock_get_cpu.return_value = []
        mock_get_gpu.return_value = []
        mock_get_mb.return_value = [("Test MB", "AM4", 0.6, 3)]

        mock_tabs = [MagicMock() for _ in range(4)]
        mock_st.tabs.return_value = mock_tabs
        mock_st.selectbox.return_value = "Test MB"
        mock_st.dataframe.return_value = None

        from dashboard.pages.selection import render

        db = MagicMock()
        render(db)

        mock_st.info.assert_any_call("Нет CPU с сокетом")
