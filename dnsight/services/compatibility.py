# compatibility.py
"""
Сервис проверки совместимости компонентов ПК.
"""

from dataclasses import dataclass
from enum import Enum

from sqlalchemy.orm import Session

from dnsight.components.case import CaseComponent
from dnsight.components.cooler import CoolerComponent
from dnsight.components.cpu import CPUComponent
from dnsight.components.gpu import GPUComponent
from dnsight.components.motherboard import MotherboardComponent
from dnsight.components.psu import PSUComponent
from dnsight.components.ram import RAMComponent
from dnsight.config.settings import ComponentType


class Severity(str, Enum):
    """Уровень серьёзности нарушения совместимости."""

    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


@dataclass
class CompatibilityViolation:
    """Запись о нарушении совместимости между двумя компонентами.

    Attributes:
        rule_id: Идентификатор правила (R1, R2, ..., W1).
        severity: Уровень серьёзности (CRITICAL, WARNING, INFO).
        component_a: Название первого компонента.
        component_b: Название второго компонента.
        message: Описание нарушения.
        suggestion: Предложение по устранению (опционально).
    """

    rule_id: str
    severity: Severity
    component_a: str
    component_b: str
    message: str
    suggestion: str | None = None


class CompatibilityService:
    """Сервис проверки совместимости компонентов ПК."""

    def __init__(self, db: Session):
        """Инициализация сервиса с сессией базы данных.

        Args:
            db: Активная сессия SQLAlchemy.
        """
        self.db = db

    def check_pair(self, comp_a, comp_b) -> list[CompatibilityViolation]:
        """Проверить совместимость пары компонентов.

        Args:
            comp_a: Первый компонент.
            comp_b: Второй компонент.

        Returns:
            Список нарушений совместимости.
        """
        violations = []

        if isinstance(comp_a, CPUComponent) and isinstance(
            comp_b, MotherboardComponent
        ):
            violations.extend(self._check_cpu_mb(comp_a, comp_b))
        elif isinstance(comp_a, MotherboardComponent) and isinstance(
            comp_b, CPUComponent
        ):
            violations.extend(self._check_cpu_mb(comp_b, comp_a))

        if isinstance(comp_a, RAMComponent) and isinstance(
            comp_b, MotherboardComponent
        ):
            violations.extend(self._check_ram_mb(comp_a, comp_b))
        elif isinstance(comp_a, MotherboardComponent) and isinstance(
            comp_b, RAMComponent
        ):
            violations.extend(self._check_ram_mb(comp_b, comp_a))

        if isinstance(comp_a, CoolerComponent) and isinstance(comp_b, CPUComponent):
            violations.extend(self._check_cooler_cpu(comp_a, comp_b))
        elif isinstance(comp_a, CPUComponent) and isinstance(comp_b, CoolerComponent):
            violations.extend(self._check_cooler_cpu(comp_b, comp_a))

        if isinstance(comp_a, MotherboardComponent) and isinstance(
            comp_b, CaseComponent
        ):
            violations.extend(self._check_mb_case(comp_a, comp_b))
        elif isinstance(comp_a, CaseComponent) and isinstance(
            comp_b, MotherboardComponent
        ):
            violations.extend(self._check_mb_case(comp_b, comp_a))

        if isinstance(comp_a, GPUComponent) and isinstance(comp_b, CaseComponent):
            violations.extend(self._check_gpu_case(comp_a, comp_b))
        elif isinstance(comp_a, CaseComponent) and isinstance(comp_b, GPUComponent):
            violations.extend(self._check_gpu_case(comp_b, comp_a))

        if isinstance(comp_a, CoolerComponent) and isinstance(comp_b, CaseComponent):
            violations.extend(self._check_cooler_case(comp_a, comp_b))
        elif isinstance(comp_a, CaseComponent) and isinstance(comp_b, CoolerComponent):
            violations.extend(self._check_cooler_case(comp_b, comp_a))

        if isinstance(comp_a, MotherboardComponent) and isinstance(
            comp_b, GPUComponent
        ):
            violations.extend(self._check_mb_gpu_pcie(comp_a, comp_b))
        elif isinstance(comp_a, GPUComponent) and isinstance(
            comp_b, MotherboardComponent
        ):
            violations.extend(self._check_mb_gpu_pcie(comp_b, comp_a))

        return violations

    def check_against_build(
        self, candidate, build_components: list
    ) -> list[CompatibilityViolation]:
        """Проверить кандидата против всех компонентов сборки.

        Args:
            candidate: Кандидатский компонент.
            build_components: Список уже выбранных компонентов сборки.

        Returns:
            Список нарушений совместимости.
        """
        violations = []
        for comp in build_components:
            violations.extend(self.check_pair(candidate, comp))

        # R7: Мощность БП >= (TDP CPU + TDP GPU) * 1.5
        if isinstance(candidate, PSUComponent):
            cpu = next(
                (c for c in build_components if isinstance(c, CPUComponent)), None
            )
            gpu = next(
                (c for c in build_components if isinstance(c, GPUComponent)), None
            )
            violations.extend(self.check_psu_total_power(candidate, cpu, gpu))

        return violations

    def validate_full_build(self, components: list) -> list[CompatibilityViolation]:
        """Проверить совместимость всей сборки между всеми парами компонентов.

        Также проверяет мощность БП против суммарного TDP CPU + GPU.

        Args:
            components: Список всех компонентов сборки.

        Returns:
            Список всех нарушений совместимости.
        """
        violations = []
        for i, comp_a in enumerate(components):
            for comp_b in components[i + 1 :]:
                violations.extend(self.check_pair(comp_a, comp_b))

        cpu = next((c for c in components if isinstance(c, CPUComponent)), None)
        gpu = next((c for c in components if isinstance(c, GPUComponent)), None)
        psu = next((c for c in components if isinstance(c, PSUComponent)), None)
        if psu:
            violations.extend(self.check_psu_total_power(psu, cpu, gpu))

        return violations

    def get_compatible_options(
        self,
        component_type: ComponentType,
        build_components: list,
        all_candidates: list,
    ) -> list:
        """Получить список совместимых вариантов компонента для текущей сборки.

        Args:
            component_type: Тип искомого компонента.
            build_components: Список уже выбранных компонентов.
            all_candidates: Все возможные кандидаты данного типа.

        Returns:
            Список кандидатов без критических нарушений совместимости.
        """
        compatible = []
        for candidate in all_candidates:
            violations = self.check_against_build(candidate, build_components)
            critical_violations = [
                v for v in violations if v.severity == Severity.CRITICAL
            ]
            if not critical_violations:
                compatible.append(candidate)
        return compatible

    def _normalize_memory_type(self, memory_type: str) -> set:
        """Нормализовать строку типа памяти во множество типов (DDR2, DDR3, DDR4, DDR5).

        Args:
            memory_type: Строка с типом памяти.

        Returns:
            Множество нормализованных типов памяти.
        """
        types = set()
        mt = memory_type.upper()
        if "DDR5" in mt:
            types.add("DDR5")
        if "DDR4" in mt:
            types.add("DDR4")
        if "DDR3" in mt:
            types.add("DDR3")
        if "DDR2" in mt:
            types.add("DDR2")
        return types

    def _check_cpu_mb(
        self, cpu: CPUComponent, mb: MotherboardComponent
    ) -> list[CompatibilityViolation]:
        """R1: Сокет CPU = Сокет Motherboard"""
        violations = []
        cpu_socket = cpu.get_socket().strip()
        mb_socket = mb.get_socket().strip()

        if cpu_socket and mb_socket and cpu_socket != mb_socket:
            violations.append(
                CompatibilityViolation(
                    rule_id="R1",
                    severity=Severity.CRITICAL,
                    component_a=f"CPU: {cpu.name}",
                    component_b=f"MB: {mb.name}",
                    message=f"Сокеты не совпадают: CPU={cpu_socket}, MB={mb_socket}",
                    suggestion=f"Выберите материнскую плату с сокетом {cpu_socket} или процессор с сокетом {mb_socket}",
                )
            )
        return violations

    def _check_ram_mb(
        self, ram: RAMComponent, mb: MotherboardComponent
    ) -> list[CompatibilityViolation]:
        """R2: Тип RAM = Тип памяти Motherboard"""
        violations = []
        ram_type = ram.get_memory_type().strip().upper()
        mb_memory_type = mb.get_memory_type().strip().upper()

        if ram_type and mb_memory_type:
            ram_types = self._normalize_memory_type(ram_type)
            mb_types = self._normalize_memory_type(mb_memory_type)

            if not ram_types.intersection(mb_types):
                violations.append(
                    CompatibilityViolation(
                        rule_id="R2",
                        severity=Severity.CRITICAL,
                        component_a=f"RAM: {ram.name}",
                        component_b=f"MB: {mb.name}",
                        message=f"Типы памяти несовместимы: RAM={ram_type}, MB={mb_memory_type}",
                        suggestion=f"Выберите память типа {mb_memory_type} или материнскую плату, поддерживающую {ram_type}",
                    )
                )

        # R8: Форм-фактор RAM ∈ Поддерживаемые форм-факторы Motherboard
        ram_ff = ram.get_form_factor().strip().upper()
        mb_supported_ffs = mb.get_supported_ram_form_factors()

        if ram_ff and mb_supported_ffs:
            if ram_ff not in mb_supported_ffs:
                violations.append(
                    CompatibilityViolation(
                        rule_id="R8",
                        severity=Severity.CRITICAL,
                        component_a=f"RAM: {ram.name}",
                        component_b=f"MB: {mb.name}",
                        message=f"Форм-фактор памяти не поддерживается материнской платой: RAM={ram_ff}, MB поддерживает={', '.join(mb_supported_ffs)}",
                        suggestion=f"Выберите память с форм-фактором из: {', '.join(mb_supported_ffs)} или материнскую плату с поддержкой {ram_ff}",
                    )
                )
        # Если MB не указывает поддерживаемые форм-факторы, не флажить нарушение (неизвестно)

        return violations

    def _check_cooler_cpu(
        self, cooler: CoolerComponent, cpu: CPUComponent
    ) -> list[CompatibilityViolation]:
        """R3: Сокет кулера ∈ Сокеты CPU"""
        violations = []
        cpu_socket = cpu.get_socket().strip()
        cooler_sockets = cooler.get_sockets()

        if cpu_socket and cooler_sockets:
            if cpu_socket not in cooler_sockets:
                violations.append(
                    CompatibilityViolation(
                        rule_id="R3",
                        severity=Severity.CRITICAL,
                        component_a=f"Cooler: {cooler.name}",
                        component_b=f"CPU: {cpu.name}",
                        message=f"Кулер не поддерживает сокет процессора: CPU={cpu_socket}, Cooler поддерживает={', '.join(cooler_sockets)}",
                        suggestion=f"Выберите кулер с поддержкой сокета {cpu_socket}",
                    )
                )

        # R9: TDP кулера >= TDP процессора (предупреждение)
        cooler_tdp = cooler.get_tdp()
        cpu_tdp = cpu.get_tdp()
        if cooler_tdp > 0 and cpu_tdp > 0 and cooler_tdp < cpu_tdp:
            violations.append(
                CompatibilityViolation(
                    rule_id="R9",
                    severity=Severity.WARNING,
                    component_a=f"Cooler: {cooler.name}",
                    component_b=f"CPU: {cpu.name}",
                    message=f"Кулер может быть недостаточно мощным: кулер={cooler_tdp}W, CPU TDP={cpu_tdp}W",
                    suggestion=f"Выберите кулер с TDP >= {cpu_tdp}W",
                )
            )

        return violations

    def _check_mb_case(
        self, mb: MotherboardComponent, case: CaseComponent
    ) -> list[CompatibilityViolation]:
        """R4: Форм-фактор MB ∈ Поддерживаемые форм-факторы Case"""
        violations = []
        mb_ff = mb.get_form_factor().strip().lower()
        case_ffs = case.get_supported_form_factors()

        if mb_ff and case_ffs:
            if mb_ff not in case_ffs:
                violations.append(
                    CompatibilityViolation(
                        rule_id="R4",
                        severity=Severity.CRITICAL,
                        component_a=f"MB: {mb.name}",
                        component_b=f"Case: {case.name}",
                        message=f"Форм-фактор материнской платы не помещается в корпус: MB={mb_ff}, Case поддерживает={', '.join(case_ffs)}",
                        suggestion=f"Выберите корпус с поддержкой форм-фактора {mb_ff.upper()}",
                    )
                )
        return violations

    def _check_gpu_case(
        self, gpu: GPUComponent, case: CaseComponent
    ) -> list[CompatibilityViolation]:
        """R5: Длина GPU ≤ Макс. длина GPU в Case"""
        violations = []
        gpu_length = gpu.get_length()
        case_max_gpu = case.get_gpu_length_max()

        if gpu_length > 0 and case_max_gpu > 0 and gpu_length > case_max_gpu:
            violations.append(
                CompatibilityViolation(
                    rule_id="R5",
                    severity=Severity.CRITICAL,
                    component_a=f"GPU: {gpu.name}",
                    component_b=f"Case: {case.name}",
                    message=f"Видеокарта не помещается в корпус: GPU={gpu_length}мм, Case макс.={case_max_gpu}мм",
                    suggestion=f"Выберите корпус с поддержкой видеокарт длиной >={gpu_length}мм или более компактную видеокарту",
                )
            )
        return violations

    def _check_cooler_case(
        self, cooler: CoolerComponent, case: CaseComponent
    ) -> list[CompatibilityViolation]:
        """R6: Высота кулера ≤ Макс. высота кулера в Case"""
        violations = []
        cooler_height = cooler.get_height()
        case_max_cooler = case.get_cooler_height_max()

        if (
            cooler_height > 0
            and case_max_cooler > 0
            and cooler_height > case_max_cooler
        ):
            violations.append(
                CompatibilityViolation(
                    rule_id="R6",
                    severity=Severity.CRITICAL,
                    component_a=f"Cooler: {cooler.name}",
                    component_b=f"Case: {case.name}",
                    message=f"Кулер не помещается в корпус: Cooler={cooler_height}мм, Case макс.={case_max_cooler}мм",
                    suggestion=f"Выберите корпус с поддержкой кулеров высотой >={cooler_height}мм или более низкий кулер",
                )
            )
        return violations

    def _check_mb_gpu_pcie(
        self, mb: MotherboardComponent, gpu: GPUComponent
    ) -> list[CompatibilityViolation]:
        """W1: PCIe версия материнской платы >= PCIe версия видеокарты (предупреждение)"""
        violations = []
        mb_pcie = mb.get_pcie_version()
        gpu_pcie = gpu.get_pcie_version()

        if mb_pcie > 0 and gpu_pcie > 0 and mb_pcie < gpu_pcie:
            violations.append(
                CompatibilityViolation(
                    rule_id="W1",
                    severity=Severity.WARNING,
                    component_a=f"MB: {mb.name}",
                    component_b=f"GPU: {gpu.name}",
                    message=f"PCIe версия материнской платы ({mb_pcie}) ниже версии видеокарты ({gpu_pcie})",
                    suggestion=f"Видеокарта будет работать в режиме PCIe {mb_pcie}, возможна потеря производительности",
                )
            )
        return violations

    def check_psu_total_power(
        self, psu: PSUComponent, cpu: CPUComponent | None, gpu: GPUComponent | None
    ) -> list[CompatibilityViolation]:
        """Проверить, достаточно ли мощности БП для CPU + GPU (правило R7).

        Требуемая мощность = (TDP CPU + TDP GPU) * 1.5.

        Args:
            psu: Блок питания.
            cpu: Процессор (опционально).
            gpu: Видеокарта (опционально).

        Returns:
            Список нарушений (пустой, если мощности достаточно).
        """
        violations = []
        psu_power = psu.get_power()

        if psu_power <= 0:
            return violations

        total_tdp = 0
        if cpu:
            cpu_tdp = cpu.get_tdp()
            if cpu_tdp > 0:
                total_tdp += cpu_tdp

        if gpu:
            gpu_power = gpu.get_power()
            if gpu_power > 0:
                total_tdp += gpu_power

        if total_tdp > 0:
            required_power = int(total_tdp * 1.5)
            if psu_power < required_power:
                violations.append(
                    CompatibilityViolation(
                        rule_id="R7",
                        severity=Severity.CRITICAL,
                        component_a=f"PSU: {psu.name}",
                        component_b="System (CPU+GPU)",
                        message=f"Мощность БП недостаточна: PSU={psu_power}W, требуется >={required_power}W (CPU+GPU={total_tdp}W x 1.5)",
                        suggestion=f"Выберите БП мощностью >={required_power}W",
                    )
                )

        return violations
