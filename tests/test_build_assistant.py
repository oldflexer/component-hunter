"""
Тесты для модуля ассистента подбора ПК (dnsight/assistants/build_assistant.py).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import uuid

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from dnsight.assistants.build_assistant import (
    RECOMMENDED_STEPS,
    BuildAssistant,
    BuildState,
    BuildStep,
)
from dnsight.config.attributes import (
    ATTR_CPU_TDP,
    ATTR_GPU_POWER,
    ATTR_PSU_POWER,
    ATTR_SOCKET,
)
from dnsight.config.settings import ComponentType
from dnsight.core.database import Base
from dnsight.core.models import (
    Attribute,
    AttributeValue,
    Model,
    ModelScore,
    PriceHistory,
    Product,
    ProductType,
)
from dnsight.services.component_service import ComponentService


class TestBuildState:
    """Тесты для датакласса BuildState."""

    def test_defaults(self):
        """Все поля начинаются пустыми/нулевыми."""
        state = BuildState()
        assert state.selected_components == {}
        assert state.current_step is None
        assert state.violations == []
        assert state.total_price == 0.0
        assert state.total_tdp == 0
        assert state.compatible_options == {}

    def test_get_selected_none_for_unselected(self):
        """get_selected возвращает None для невыбранного типа."""
        state = BuildState()
        assert state.get_selected(ComponentType.CPU) is None

    def test_is_component_selected(self):
        """is_component_selected корректно отслеживает выбор."""
        state = BuildState()
        assert not state.is_component_selected(ComponentType.CPU)
        state.selected_components[ComponentType.CPU] = None
        assert state.is_component_selected(ComponentType.CPU)

    def test_get_selected_count(self):
        """get_selected_count считает выбранные компоненты."""
        state = BuildState()
        assert state.get_selected_count() == 0
        state.selected_components[ComponentType.CPU] = None
        state.selected_components[ComponentType.GPU] = None
        assert state.get_selected_count() == 2

    def test_is_complete_false(self):
        """is_complete возвращает False если не все компоненты выбраны."""
        state = BuildState()
        state.selected_components[ComponentType.CPU] = None
        assert not state.is_complete()

    def test_is_complete_true(self):
        """is_complete возвращает True если все обязательные компоненты выбраны."""
        state = BuildState()
        required = [
            BuildStep.CPU,
            BuildStep.MOTHERBOARD,
            BuildStep.RAM,
            BuildStep.GPU,
            BuildStep.CASE,
            BuildStep.COOLER,
            BuildStep.PSU,
        ]
        for step in required:
            state.selected_components[step.value] = None
        assert state.is_complete()


class TestBuildAssistant:
    """Тесты для класса BuildAssistant с тестовой базой данных."""

    def setup_method(self):
        """Создаёт тестовую in-memory базу и заполняет её тестовыми данными."""
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()
        self.db.execute(text("PRAGMA busy_timeout = 30000"))
        self.unique = uuid.uuid4().hex[:8]

        # Создаём типы продуктов (имена совпадают с ComponentType.value, как в init_db())
        self.types = {}
        for ctype in ComponentType:
            pt = ProductType(name=ctype.value)
            self.db.add(pt)
            self.db.flush()
            self.types[ctype] = pt

        self.db.commit()

        # Создаём тестовые модели и продукты
        self.products = {}

        # CPU с сокетом AM4
        self._create_product_with_attrs(
            ComponentType.CPU,
            f"TEST_CPU_AM4_{self.unique}",
            attrs={ATTR_SOCKET: "AM4", ATTR_CPU_TDP: "65 W"},
        )
        # CPU с сокетом LGA1700 (несовместимый с AM4)
        self._create_product_with_attrs(
            ComponentType.CPU,
            f"TEST_CPU_LGA_{self.unique}",
            attrs={ATTR_SOCKET: "LGA1700", ATTR_CPU_TDP: "120 W"},
        )
        # Motherboard с сокетом AM4 (совместимый)
        self._create_product_with_attrs(
            ComponentType.MOTHERBOARD,
            f"TEST_MB_AM4_{self.unique}",
            attrs={ATTR_SOCKET: "AM4"},
        )
        # Motherboard с сокетом LGA1700 (несовместимый)
        self._create_product_with_attrs(
            ComponentType.MOTHERBOARD,
            f"TEST_MB_LGA_{self.unique}",
            attrs={ATTR_SOCKET: "LGA1700"},
        )
        # GPU
        self._create_product_with_attrs(
            ComponentType.GPU,
            f"TEST_GPU_{self.unique}",
            attrs={ATTR_GPU_POWER: "200 W"},
        )
        # RAM
        self._create_product(ComponentType.RAM, f"TEST_RAM_{self.unique}")
        # Case
        self._create_product(ComponentType.CASE, f"TEST_CASE_{self.unique}")
        # Cooler
        self._create_product(ComponentType.COOLER, f"TEST_COOLER_{self.unique}")
        # PSU
        self._create_product_with_attrs(
            ComponentType.PSU,
            f"TEST_PSU_{self.unique}",
            attrs={ATTR_PSU_POWER: "600 W"},
        )
        # Storage
        self._create_product(ComponentType.STORAGE, f"TEST_STORAGE_{self.unique}")

        self.db.commit()

        self.service = ComponentService(self.db)
        self.assistant = BuildAssistant(self.db, self.service)

    def _create_product(self, component_type: ComponentType, name: str):
        """Создаёт продукт с моделью и скором."""
        pt = self.types[component_type]
        model = Model(name=f"TestModel_{name}_{self.unique}", type_id=pt.id)
        self.db.add(model)
        self.db.flush()

        score = ModelScore(model_id=model.id, score=100.0, source="test")
        self.db.add(score)
        self.db.flush()

        product = Product(
            type_id=pt.id,
            model_id=model.id,
            name=name,
            url=f"https://example.com/test-{name}-{self.unique}",
        )
        self.db.add(product)
        self.db.flush()

        price = PriceHistory(product_id=product.id, price=1000.0)
        self.db.add(price)

        self.products[component_type] = product
        return product

    def _create_product_with_attrs(
        self, component_type: ComponentType, name: str, attrs: dict
    ):
        """Создаёт продукт с атрибутами."""
        product = self._create_product(component_type, name)
        for attr_name, attr_value in attrs.items():
            attr = Attribute(name=attr_name, type_id=self.types[component_type].id)
            self.db.add(attr)
            self.db.flush()
            attr_value_obj = AttributeValue(
                product_id=product.id, attribute_id=attr.id, raw_value=attr_value
            )
            self.db.add(attr_value_obj)

    def teardown_method(self):
        """Закрывает соединение с базой данных."""
        self.db.close()
        self.engine.dispose()

    # --- Тесты BuildState ---

    def test_build_state_defaults(self):
        """BuildState инициализируется с пустыми полями."""
        state = BuildState()
        assert state.selected_components == {}
        assert state.current_step is None
        assert state.violations == []
        assert state.total_price == 0.0
        assert state.total_tdp == 0

    # --- Тесты BuildAssistant ---

    def test_initial_state(self):
        """Fresh assistant has empty state."""
        assert self.assistant.get_current_step() is None
        assert self.assistant.get_state().selected_components == {}
        assert self.assistant.get_state().total_price == 0.0

    def test_start_build(self):
        """start_build sets current_step to CPU."""
        state = self.assistant.start_build()
        assert state.current_step == BuildStep.CPU
        assert state.selected_components == {}

    def test_start_build_resets_state(self):
        """start_build wipes prior selections."""
        self.assistant.start_build()
        cpu_product = self.products[ComponentType.CPU]
        self.assistant.select_component(ComponentType.CPU, cpu_product.id)

        self.assistant.start_build()
        assert self.assistant.get_state().selected_components == {}
        assert self.assistant.get_current_step() == BuildStep.CPU

    def test_start_build_with_gpu(self):
        """start_build_with starts at specific step."""
        state = self.assistant.start_build_with(ComponentType.GPU)
        assert state.current_step == BuildStep.GPU

    def test_start_build_with_invalid_type(self):
        """start_build_with raises ValueError on bad type."""
        try:
            self.assistant.start_build_with("INVALID_TYPE")
            assert False, "Expected ValueError"
        except ValueError:
            pass

    def test_get_current_step_none_before_start(self):
        """get_current_step returns None before start_build."""
        assert self.assistant.get_current_step() is None

    def test_get_state_returns_build_state(self):
        """get_state returns BuildState instance."""
        state = self.assistant.get_state()
        assert isinstance(state, BuildState)

    def test_select_cpu_success(self):
        """Select CPU, auto-advances to next step."""
        self.assistant.start_build()
        cpu_product = self.products[ComponentType.CPU]
        state = self.assistant.select_component(ComponentType.CPU, cpu_product.id)

        assert state.is_component_selected(ComponentType.CPU)
        assert state.get_selected(ComponentType.CPU) == cpu_product
        assert state.current_step == BuildStep.GPU

    def test_select_gpu_after_cpu(self):
        """Can select GPU after stepping to it."""
        self.assistant.start_build()
        cpu_product = self.products[ComponentType.CPU]
        self.assistant.select_component(ComponentType.CPU, cpu_product.id)

        gpu_product = self.products[ComponentType.GPU]
        state = self.assistant.select_component(ComponentType.GPU, gpu_product.id)
        assert state.is_component_selected(ComponentType.GPU)

    def test_select_component_invalid_id(self):
        """Raises ValueError for missing product."""
        self.assistant.start_build()
        try:
            self.assistant.select_component(ComponentType.CPU, 999999)
            assert False, "Expected ValueError"
        except ValueError:
            pass

    def test_select_component_wrong_type(self):
        """Raises ValueError for type mismatch."""
        self.assistant.start_build()
        gpu_product = self.products[ComponentType.GPU]
        try:
            self.assistant.select_component(ComponentType.CPU, gpu_product.id)
            assert False, "Expected ValueError"
        except ValueError:
            pass

    def test_deselect_component(self):
        """Deselect removes selection."""
        self.assistant.start_build()
        cpu_product = self.products[ComponentType.CPU]
        self.assistant.select_component(ComponentType.CPU, cpu_product.id)

        assert self.assistant.get_state().is_component_selected(ComponentType.CPU)

        self.assistant.deselect_component(ComponentType.CPU)
        assert not self.assistant.get_state().is_component_selected(ComponentType.CPU)

    def test_deselect_nonexistent(self):
        """Deselect nonexistent is no-op, no error."""
        self.assistant.start_build()
        self.assistant.deselect_component(ComponentType.CPU)

    def test_get_available_options_cpu(self):
        """Returns compatible CPU products."""
        self.assistant.start_build()
        options = self.assistant.get_available_options(ComponentType.CPU)
        assert len(options) >= 2

    def test_get_available_options_empty_type(self):
        """Empty list for type with no products."""
        pt = ProductType(name=f"TestType_Empty_{self.unique}")
        self.db.add(pt)
        self.db.flush()

        options = self.assistant.get_available_options(pt.name)
        assert options == []

    def test_get_current_step_options(self):
        """Returns options for current step."""
        self.assistant.start_build()
        assert self.assistant.get_current_step() == BuildStep.CPU
        options = self.assistant.get_current_step_options()
        assert len(options) >= 2

    def test_get_current_step_options_none_before_start(self):
        """Empty before start."""
        options = self.assistant.get_current_step_options()
        assert options == []

    def test_get_next_recommended_step(self):
        """Returns next unselected step."""
        self.assistant.start_build()
        assert self.assistant.get_next_recommended_step() == BuildStep.CPU

        cpu_product = self.products[ComponentType.CPU]
        self.assistant.select_component(ComponentType.CPU, cpu_product.id)
        assert self.assistant.get_next_recommended_step() == BuildStep.GPU

    def test_get_next_recommended_step_all_selected(self):
        """None when all required selected."""
        self.assistant.start_build()
        for ctype in [
            ComponentType.CPU,
            ComponentType.MOTHERBOARD,
            ComponentType.RAM,
            ComponentType.GPU,
            ComponentType.CASE,
            ComponentType.COOLER,
            ComponentType.PSU,
            ComponentType.STORAGE,
        ]:
            product = self.products[ctype]
            self.assistant.select_component(ctype, product.id)

        assert self.assistant.get_next_recommended_step() is None

    def test_is_build_complete_false(self):
        """is_build_complete returns False initially."""
        self.assistant.start_build()
        assert not self.assistant.is_build_complete()

    def test_is_build_complete_true(self):
        """is_build_complete returns True when all required selected."""
        self.assistant.start_build()
        for ctype in [
            ComponentType.CPU,
            ComponentType.MOTHERBOARD,
            ComponentType.RAM,
            ComponentType.GPU,
            ComponentType.CASE,
            ComponentType.COOLER,
            ComponentType.PSU,
        ]:
            product = self.products[ctype]
            self.assistant.select_component(ctype, product.id)

        assert self.assistant.is_build_complete()

    def test_get_build_summary_empty(self):
        """Summary with no components."""
        self.assistant.start_build()
        summary = self.assistant.get_build_summary()
        assert summary["total_price"] == 0.0
        assert summary["total_tdp"] == 0
        assert summary["is_complete"] is False
        assert summary["components"] == []

    def test_get_build_summary_with_components(self):
        """Summary with components."""
        self.assistant.start_build()
        cpu_product = self.products[ComponentType.CPU]
        self.assistant.select_component(ComponentType.CPU, cpu_product.id)

        summary = self.assistant.get_build_summary()
        assert summary["total_price"] > 0
        assert len(summary["components"]) == 1
        assert summary["components"][0]["type"] == ComponentType.CPU

    def test_reset(self):
        """Reset returns to initial state."""
        self.assistant.start_build()
        cpu_product = self.products[ComponentType.CPU]
        self.assistant.select_component(ComponentType.CPU, cpu_product.id)

        self.assistant.reset()
        assert self.assistant.get_state().selected_components == {}
        assert self.assistant.get_current_step() == BuildStep.CPU

    def test_get_cpu_gpu_combined_score(self):
        """Combined score >= 0."""
        self.assistant.start_build()
        cpu_product = self.products[ComponentType.CPU]
        cpu_comp = self.service.get_product_component(cpu_product)
        gpu_product = self.products[ComponentType.GPU]
        gpu_comp = self.service.get_product_component(gpu_product)

        score = self.assistant.get_cpu_gpu_combined_score(cpu_comp, gpu_comp)
        assert score >= 0.0

    def test_get_cpu_gpu_combined_score_direct(self):
        """Direct CPU/GPU component scoring."""
        self.assistant.start_build()
        cpu_product = self.products[ComponentType.CPU]
        cpu_comp = self.service.get_product_component(cpu_product)
        gpu_product = self.products[ComponentType.GPU]
        gpu_comp = self.service.get_product_component(gpu_product)

        score = self.assistant.get_cpu_gpu_combined_score(cpu_comp, gpu_comp)
        assert isinstance(score, float)
        assert score >= 0.0

    def test_get_gpu_cpu_combined_score_symmetry(self):
        """Symmetric alias."""
        self.assistant.start_build()
        cpu_product = self.products[ComponentType.CPU]
        cpu_comp = self.service.get_product_component(cpu_product)
        gpu_product = self.products[ComponentType.GPU]
        gpu_comp = self.service.get_product_component(gpu_product)

        score1 = self.assistant.get_cpu_gpu_combined_score(cpu_comp, gpu_comp)
        score2 = self.assistant.get_gpu_cpu_combined_score(gpu_comp, cpu_comp)
        assert score1 == score2

    def test_get_combined_score_unknown_product(self):
        """Returns 0.0 for unknown product ID."""
        score = self.assistant.get_combined_score(999999)
        assert score == 0.0

    def test_get_violations_get_critical_get_warnings(self):
        """Empty lists initially."""
        self.assistant.start_build()
        assert self.assistant.get_violations() == []
        assert self.assistant.get_critical_violations() == []
        assert self.assistant.get_warnings() == []

    def test_recommended_steps_order(self):
        """CPU first, 8 steps total."""
        assert RECOMMENDED_STEPS[0] == BuildStep.CPU
        assert len(RECOMMENDED_STEPS) == 8
