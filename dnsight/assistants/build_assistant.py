# build_assistant.py
"""
Ассистент подбора компонентов ПК.
Управляет состоянием сборки, фильтрует совместимые компоненты на каждом шаге.
"""

from dataclasses import dataclass, field
from enum import Enum

from sqlalchemy.orm import Session

from dnsight.components.cpu import CPUComponent
from dnsight.components.gpu import GPUComponent
from dnsight.config.settings import GPU_TARGET_MULTIPLIER, ComponentType
from dnsight.core.models import Product
from dnsight.services.compatibility import (
    CompatibilityService,
    CompatibilityViolation,
    Severity,
)
from dnsight.services.component_service import ComponentService


class BuildStep(Enum):
    """Этапы подбора компонентов в рекомендуемом порядке."""

    CPU = ComponentType.CPU
    MOTHERBOARD = ComponentType.MOTHERBOARD
    RAM = ComponentType.RAM
    GPU = ComponentType.GPU
    CASE = ComponentType.CASE
    COOLER = ComponentType.COOLER
    PSU = ComponentType.PSU
    STORAGE = ComponentType.STORAGE


# Рекомендуемый порядок шагов (можно менять пользователем)
RECOMMENDED_STEPS = [
    BuildStep.CPU,
    BuildStep.GPU,
    BuildStep.MOTHERBOARD,
    BuildStep.RAM,
    BuildStep.STORAGE,
    BuildStep.PSU,
    BuildStep.COOLER,
    BuildStep.CASE,
]


@dataclass
class BuildState:
    """Состояние текущей сборки."""

    selected_components: dict[ComponentType, Product] = field(default_factory=dict)
    current_step: BuildStep | None = None
    violations: list[CompatibilityViolation] = field(default_factory=list)
    total_price: float = 0.0
    total_tdp: int = 0
    compatible_options: dict[ComponentType, list[Product]] = field(default_factory=dict)
    combined_scores: dict[int, float] = field(default_factory=dict)

    def get_selected(self, component_type: ComponentType) -> Product | None:
        return self.selected_components.get(component_type)

    def is_component_selected(self, component_type: ComponentType) -> bool:
        return component_type in self.selected_components

    def get_selected_count(self) -> int:
        return len(self.selected_components)

    def is_complete(self) -> bool:
        required = [
            BuildStep.CPU,
            BuildStep.MOTHERBOARD,
            BuildStep.RAM,
            BuildStep.GPU,
            BuildStep.CASE,
            BuildStep.COOLER,
            BuildStep.PSU,
        ]
        return all(self.is_component_selected(step.value) for step in required)


class BuildAssistant:
    """
    Ассистент подбора компонентов ПК.
    Управляет процессом пошагового выбора компонентов с проверкой совместимости.
    """

    def __init__(self, db: Session, component_service: ComponentService):
        self.db = db
        self.component_service = component_service
        self.compatibility_service = CompatibilityService(db)
        self.state = BuildState()
        self._available_options_cache: dict[ComponentType, list[Product]] = {}
        self._cache_key: frozenset | None = None

    def _get_cache_key(self) -> frozenset:
        """Ключ кэша на основе выбранных компонентов."""
        return frozenset((ct, p.id) for ct, p in self.state.selected_components.items())

    def start_build(self) -> BuildState:
        """Начать новую сборку."""
        self.state = BuildState()
        self.state.current_step = RECOMMENDED_STEPS[0]
        self._cache_key = None  # Инвалидировать кэш
        self._update_compatible_options()
        return self.state

    def start_build_with(self, first_component_type: ComponentType) -> BuildState:
        """Начать новую сборку с выбранного компонента."""
        self.state = BuildState()
        # Convert ComponentType to BuildStep enum
        self.state.current_step = BuildStep(first_component_type)
        self._cache_key = None  # Инвалидировать кэш
        self._update_compatible_options()
        return self.state

    def get_current_step(self) -> BuildStep | None:
        return self.state.current_step

    def get_state(self) -> BuildState:
        return self.state

    def get_violations(self) -> list[CompatibilityViolation]:
        return self.state.violations

    def get_critical_violations(self) -> list[CompatibilityViolation]:
        return [v for v in self.state.violations if v.severity == Severity.CRITICAL]

    def get_warnings(self) -> list[CompatibilityViolation]:
        return [v for v in self.state.violations if v.severity == Severity.WARNING]

    def set_current_step(self, step: BuildStep) -> BuildState:
        """Установить текущий шаг подбора."""
        self.state.current_step = step
        self._update_compatible_options()
        return self.state

    def go_to_next_step(self) -> BuildState:
        """Перейти к следующему рекомендуемому шагу (пропуская уже выбранные)."""
        next_step = self.get_next_recommended_step()
        if next_step:
            self.state.current_step = next_step
        self._update_compatible_options()
        return self.state

    def go_to_previous_step(self) -> BuildState:
        """Вернуться к предыдущему шагу."""
        current_idx = (
            RECOMMENDED_STEPS.index(self.state.current_step)
            if self.state.current_step in RECOMMENDED_STEPS
            else -1
        )
        if current_idx > 0:
            self.state.current_step = RECOMMENDED_STEPS[current_idx - 1]
        self._update_compatible_options()
        return self.state

    def select_component(
        self, component_type: ComponentType, product_id: int
    ) -> BuildState:
        """
        Выбрать компонент для текущей сборки.
        Проверяет совместимость с уже выбранными компонентами.
        """
        # Получить продукт
        product = self.component_service.get_product_by_id(product_id)
        if not product:
            raise ValueError(f"Product with id {product_id} not found")

        # Проверить, что тип продукта соответствует ожидаемому
        if product.type_id != self.component_service.get_type_id(component_type):
            raise ValueError(f"Product {product_id} is not of type {component_type}")

        # Проверить совместимость с уже выбранными компонентами
        candidate = self.component_service.get_product_component(product)
        if not candidate:
            raise ValueError(f"Cannot create component for product {product_id}")

        # Convert selected products to components for compatibility check
        selected_components = []
        for prod in self.state.selected_components.values():
            comp = self.component_service.get_product_component(prod)
            if comp:
                selected_components.append(comp)

        violations = self.compatibility_service.check_against_build(
            candidate, selected_components
        )
        critical_violations = [v for v in violations if v.severity == Severity.CRITICAL]

        if critical_violations:
            self.state.violations = [
                v for v in self.state.violations if v not in critical_violations
            ] + critical_violations
        else:
            self.state.violations = [
                v for v in self.state.violations if v not in violations
            ] + violations

        # Добавить компонент в сборку
        self.state.selected_components[component_type] = product
        self._recalculate_totals()
        self._cache_key = None  # Инвалидировать кэш
        self._update_compatible_options()

        # Автоматически перейти к следующему шагу, если текущий завершён
        if self.state.current_step and self.state.current_step.value == component_type:
            self.go_to_next_step()

        return self.state

    def deselect_component(self, component_type: ComponentType) -> BuildState:
        """Убрать компонент из сборки."""
        if component_type in self.state.selected_components:
            del self.state.selected_components[component_type]
            self._recalculate_totals()
            self._cache_key = None  # Инвалидировать кэш
            self._update_compatible_options()
        return self.state

    def get_available_options(self, component_type: ComponentType) -> list[Product]:
        """Получить список доступных вариантов для типа компонента с учётом совместимости."""
        # Получаем все продукты с компонентами (уже отфильтрованные по цене)
        product_component_pairs, _ = (
            self.component_service.get_all_components_with_products(component_type)
        )
        if not product_component_pairs:
            return []

        # Convert selected products to components for compatibility check
        selected_components = []
        for prod in self.state.selected_components.values():
            comp = self.component_service.get_product_component(prod)
            if comp:
                selected_components.append(comp)

        # Check if we're selecting GPU and CPU is already selected
        cpu_component = None
        if component_type == ComponentType.GPU:
            cpu_prod = self.state.selected_components.get(ComponentType.CPU)
            if cpu_prod:
                cpu_component = self.component_service.get_product_component(cpu_prod)

        # Store combined scores keyed by product ID
        combined_scores = {}

        # First pass: collect compatible options
        compatible = []
        for product, candidate in product_component_pairs:
            violations = self.compatibility_service.check_against_build(
                candidate, selected_components
            )
            critical = [v for v in violations if v.severity == Severity.CRITICAL]

            if not critical:
                # Calculate combined score for GPU when CPU is selected
                if cpu_component and component_type == ComponentType.GPU:
                    combined_scores[product.id] = self.get_cpu_gpu_combined_score(
                        cpu_component, candidate
                    )
                compatible.append(product)

        # Fallback: if no compatible options at all, return all options with warning
        if not compatible:
            for product, candidate in product_component_pairs:
                compatible.append(product)

        # Cache combined scores for later retrieval
        if combined_scores:
            self.state.combined_scores = combined_scores

        self.state.compatible_options[component_type] = compatible
        return compatible

    def get_current_step_options(self) -> list[Product]:
        """Получить варианты для текущего шага."""
        if self.state.current_step:
            return self.get_available_options(self.state.current_step.value)
        return []

    def get_current_step_options_with_components(self) -> list[tuple]:
        """Получить варианты для текущего шага с компонентами (product, component)."""
        if not self.state.current_step:
            return []

        component_type = self.state.current_step.value
        product_component_pairs, _ = (
            self.component_service.get_all_components_with_products(component_type)
        )
        if not product_component_pairs:
            return []

        compatible = []
        selected_components = []
        for prod in self.state.selected_components.values():
            comp = self.component_service.get_product_component(prod)
            if comp:
                selected_components.append(comp)

        cpu_component = None
        if component_type == ComponentType.GPU:
            cpu_prod = self.state.selected_components.get(ComponentType.CPU)
            if cpu_prod:
                cpu_component = self.component_service.get_product_component(cpu_prod)

        combined_scores = {}

        for product, candidate in product_component_pairs:
            violations = self.compatibility_service.check_against_build(
                candidate, selected_components
            )
            critical = [v for v in violations if v.severity == Severity.CRITICAL]
            if not critical:
                if cpu_component and component_type == ComponentType.GPU:
                    combined_scores[product.id] = self.get_cpu_gpu_combined_score(
                        cpu_component, candidate
                    )
                compatible.append((product, candidate, False))

        # Fallback: if no compatible options, return all with warning flag
        if not compatible:
            for product, candidate in product_component_pairs:
                violations = self.compatibility_service.check_against_build(
                    candidate, selected_components
                )
                critical = [v for v in violations if v.severity == Severity.CRITICAL]
                compatible.append((product, candidate, True))

        if combined_scores:
            self.state.combined_scores = combined_scores

        self.state.compatible_options[component_type] = [p for p, *_ in compatible]
        return compatible

    def get_combined_score(self, product_id: int) -> float:
        """Получить комбинированный скор для продукта (если был рассчитан)."""
        return getattr(self.state, "combined_scores", {}).get(product_id, 0.0)

    def get_cpu_gpu_combined_score(
        self, cpu: "CPUComponent", gpu: "GPUComponent"
    ) -> float:
        """Вычислить комбинированный скор CPU+GPU на основе тепловых карт.

        Комбинирует:
        - Benefit: cpu.get_benefit() * gpu.get_benefit() (если есть цены)
        - Оптимальность: (1 / |cpu_score * GPU_TARGET_MULTIPLIER - gpu_score|)^0.5
        """
        cpu_score = cpu.get_score()
        gpu_score = gpu.get_score()
        cpu_benefit = cpu.get_benefit()
        gpu_benefit = gpu.get_benefit()

        if cpu_score is None or cpu_score <= 0 or gpu_score is None or gpu_score <= 0:
            return 0.0

        # Optimal component (from heatmap logic) - primary factor
        target = cpu_score * GPU_TARGET_MULTIPLIER
        diff = abs(target - gpu_score)
        if diff == 0:
            optimal_score = 1000.0
        else:
            optimal_score = (1 / diff) ** 0.5

        # Benefit component - secondary factor (only if both have benefits)
        benefit_score = 0.0
        if cpu_benefit > 0 and gpu_benefit > 0:
            benefit_score = cpu_benefit * gpu_benefit

        # Combined score: weighted towards optimal when benefit unavailable
        if benefit_score > 0:
            # Geometric mean of benefit and optimal
            return (benefit_score * optimal_score) ** 0.5
        else:
            # Use optimal score normalized to reasonable range
            return min(optimal_score, 100.0)

    def get_gpu_cpu_combined_score(
        self, gpu: "GPUComponent", cpu: "CPUComponent"
    ) -> float:
        """Алиас для симметрии."""
        return self.get_cpu_gpu_combined_score(cpu, gpu)

    def get_next_recommended_step(self) -> BuildStep | None:
        """Получить следующий рекомендуемый шаг."""
        for step in RECOMMENDED_STEPS:
            if not self.state.is_component_selected(step.value):
                return step
        return None

    def is_build_complete(self) -> bool:
        return self.state.is_complete()

    def _recalculate_totals(self) -> None:
        """Пересчитать итоговую цену и TDP."""
        total_price = 0.0
        total_tdp = 0

        for product in self.state.selected_components.values():
            last_price = self.component_service.get_last_price(product.id)
            if last_price:
                total_price += last_price

            component = self.component_service.get_product_component(product)
            if component:
                if hasattr(component, "get_tdp"):
                    tdp = component.get_tdp()
                    if tdp:
                        total_tdp += tdp
                if hasattr(component, "get_power"):
                    power = component.get_power()
                    if power:
                        total_tdp += power

        self.state.total_price = total_price
        self.state.total_tdp = total_tdp

    def _update_compatible_options(self) -> None:
        """Обновить кэш совместимых вариантов для текущего этапа."""
        current_key = self._get_cache_key()
        if self._cache_key == current_key and self._available_options_cache:
            # Кэш актуален, не пересчитываем
            self.state.compatible_options = dict(self._available_options_cache)
            return

        # Вычисляем опции только для текущего этапа (ленивая загрузка)
        if self.state.current_step:
            self.state.compatible_options[self.state.current_step.value] = (
                self.get_available_options(self.state.current_step.value)
            )

        self._available_options_cache = dict(self.state.compatible_options)
        self._cache_key = current_key

    def get_build_summary(self) -> dict:
        """Получить сводку текущей сборки."""
        components = []
        for step in RECOMMENDED_STEPS:
            product = self.state.selected_components.get(step.value)
            if product:
                last_price = self.component_service.get_last_price(product.id)
                component = self.component_service.get_product_component(product)
                components.append(
                    {
                        "type": step.value,
                        "name": product.name,
                        "price": last_price,
                        "benefit": component.get_benefit() if component else 0,
                        "image_url": product.image_url,
                    }
                )

        return {
            "components": components,
            "total_price": self.state.total_price,
            "total_tdp": self.state.total_tdp,
            "recommended_psu_power": int(self.state.total_tdp * 1.5)
            if self.state.total_tdp > 0
            else 0,
            "is_complete": self.is_build_complete(),
            "critical_violations": len(self.get_critical_violations()),
            "warnings": len(self.get_warnings()),
        }

    def reset(self) -> BuildState:
        """Сбросить сборку."""
        return self.start_build()
