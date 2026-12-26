"""
Тесты для сервиса совместимости (dnsight/services/compatibility.py)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.components.case import CaseComponent
from dnsight.components.cooler import CoolerComponent
from dnsight.components.cpu import CPUComponent
from dnsight.components.gpu import GPUComponent
from dnsight.components.motherboard import MotherboardComponent
from dnsight.components.psu import PSUComponent
from dnsight.components.ram import RAMComponent
from dnsight.config.settings import ComponentType
from dnsight.services.compatibility import (
    CompatibilityService,
    CompatibilityViolation,
    Severity,
)


class TestCompatibilityService:
    """Тесты для CompatibilityService."""

    def _make_cpu(self, socket="AM4", tdp=65):
        cpu = CPUComponent.__new__(CPUComponent)
        cpu.name = "Test CPU"
        cpu._attrs = {"Сокет": socket, "Тепловыделение (TDP)": f"{tdp} W"}
        return cpu

    def _make_mb(
        self,
        socket="AM4",
        memory_type="DDR4",
        ram_ff="DIMM",
        form_factor="atx",
        pcie=4.0,
        phases=12,
    ):
        mb = MotherboardComponent.__new__(MotherboardComponent)
        mb.name = "Test MB"
        mb._attrs = {
            "Сокет": socket,
            "Тип поддерживаемой памяти": memory_type,
            "Форм-фактор поддерживаемой памяти": ram_ff,
            "Форм-фактор": form_factor,
            "Версия PCI Express": f"PCIe {pcie}",
            "Количество фаз питания": str(phases),
        }
        return mb

    def test_cpu_mb_socket_match(self):
        cpu = self._make_cpu(socket="AM4")
        mb = self._make_mb(socket="AM4")
        service = CompatibilityService.__new__(CompatibilityService)
        violations = service._check_cpu_mb(cpu, mb)
        assert len(violations) == 0

    def test_cpu_mb_socket_mismatch(self):
        cpu = self._make_cpu(socket="AM4")
        mb = self._make_mb(socket="LGA1700")
        service = CompatibilityService.__new__(CompatibilityService)
        violations = service._check_cpu_mb(cpu, mb)
        assert len(violations) == 1
        assert violations[0].severity == Severity.CRITICAL
        assert violations[0].rule_id == "R1"

    def test_ram_mb_type_match(self):
        ram = RAMComponent.__new__(RAMComponent)
        ram.name = "Test RAM"
        ram._attrs = {"Тип памяти": "DDR4", "Форм-фактор": "DIMM"}
        mb = self._make_mb(memory_type="DDR4", ram_ff="DIMM")
        service = CompatibilityService.__new__(CompatibilityService)
        violations = service._check_ram_mb(ram, mb)
        assert len(violations) == 0

    def test_ram_mb_type_mismatch(self):
        ram = RAMComponent.__new__(RAMComponent)
        ram.name = "Test RAM"
        ram._attrs = {"Тип памяти": "DDR5", "Форм-фактор": "DIMM"}
        mb = self._make_mb(memory_type="DDR4", ram_ff="DIMM")
        service = CompatibilityService.__new__(CompatibilityService)
        violations = service._check_ram_mb(ram, mb)
        assert len(violations) >= 1
        critical = [v for v in violations if v.severity == Severity.CRITICAL]
        assert len(critical) >= 1

    def test_gpu_case_fits(self):
        gpu = GPUComponent.__new__(GPUComponent)
        gpu.name = "Test GPU"
        gpu._attrs = {"Длина видеокарты": "250 мм"}
        case = CaseComponent.__new__(CaseComponent)
        case.name = "Test Case"
        case._attrs = {"Максимальная длина видеокарты": "300 мм"}
        service = CompatibilityService.__new__(CompatibilityService)
        violations = service._check_gpu_case(gpu, case)
        assert len(violations) == 0

    def test_gpu_case_too_long(self):
        gpu = GPUComponent.__new__(GPUComponent)
        gpu.name = "Test GPU"
        gpu._attrs = {"Длина видеокарты": "350 мм"}
        case = CaseComponent.__new__(CaseComponent)
        case.name = "Test Case"
        case._attrs = {"Максимальная длина видеокарты": "300 мм"}
        service = CompatibilityService.__new__(CompatibilityService)
        violations = service._check_gpu_case(gpu, case)
        assert len(violations) == 1
        assert violations[0].severity == Severity.CRITICAL
        assert violations[0].rule_id == "R5"

    def test_cooler_case_fits(self):
        cooler = CoolerComponent.__new__(CoolerComponent)
        cooler.name = "Test Cooler"
        cooler._attrs = {"Высота": "150 мм"}
        case = CaseComponent.__new__(CaseComponent)
        case.name = "Test Case"
        case._attrs = {"Максимальная высота кулера CPU": "160 мм"}
        service = CompatibilityService.__new__(CompatibilityService)
        violations = service._check_cooler_case(cooler, case)
        assert len(violations) == 0

    def test_cooler_case_too_tall(self):
        cooler = CoolerComponent.__new__(CoolerComponent)
        cooler.name = "Test Cooler"
        cooler._attrs = {"Высота": "180 мм"}
        case = CaseComponent.__new__(CaseComponent)
        case.name = "Test Case"
        case._attrs = {"Максимальная высота кулера CPU": "160 мм"}
        service = CompatibilityService.__new__(CompatibilityService)
        violations = service._check_cooler_case(cooler, case)
        assert len(violations) == 1
        assert violations[0].severity == Severity.CRITICAL
        assert violations[0].rule_id == "R6"

    def test_psu_power_sufficient(self):
        psu = PSUComponent.__new__(PSUComponent)
        psu.name = "Test PSU"
        psu._attrs = {"Мощность (номинал)": "600 W"}
        cpu = self._make_cpu(tdp=65)
        gpu = GPUComponent.__new__(GPUComponent)
        gpu.name = "Test GPU"
        gpu._attrs = {"Потребляемая мощность": "150 W"}
        service = CompatibilityService.__new__(CompatibilityService)
        violations = service.check_psu_total_power(psu, cpu, gpu)
        assert len(violations) == 0

    def test_psu_power_insufficient(self):
        psu = PSUComponent.__new__(PSUComponent)
        psu.name = "Test PSU"
        psu._attrs = {"Мощность (номинал)": "300 W"}
        cpu = self._make_cpu(tdp=125)
        gpu = GPUComponent.__new__(GPUComponent)
        gpu.name = "Test GPU"
        gpu._attrs = {"Потребляемая мощность": "300 W"}
        service = CompatibilityService.__new__(CompatibilityService)
        violations = service.check_psu_total_power(psu, cpu, gpu)
        assert len(violations) == 1
        assert violations[0].severity == Severity.CRITICAL
        assert violations[0].rule_id == "R7"

    def test_severity_enum(self):
        assert Severity.CRITICAL.value == "critical"
        assert Severity.WARNING.value == "warning"
        assert Severity.INFO.value == "info"

    def test_violation_dataclass(self):
        v = CompatibilityViolation(
            rule_id="R1",
            severity=Severity.CRITICAL,
            component_a="CPU: Test",
            component_b="MB: Test",
            message="Test message",
            suggestion="Test suggestion",
        )
        assert v.rule_id == "R1"
        assert v.severity == Severity.CRITICAL
        assert v.suggestion == "Test suggestion"

    def test_cooler_cpu_socket_match(self):
        """R3: Сокет кулера совпадает с сокетом CPU."""
        cpu = self._make_cpu(socket="AM4")
        cooler = CoolerComponent.__new__(CoolerComponent)
        cooler.name = "Test Cooler"
        cooler._attrs = {"Сокет": "AM4"}
        service = CompatibilityService.__new__(CompatibilityService)
        violations = service._check_cooler_cpu(cooler, cpu)
        assert len(violations) == 0

    def test_cooler_cpu_socket_mismatch(self):
        """R3: Сокет кулера не совпадает с сокетом CPU."""
        cpu = self._make_cpu(socket="AM4")
        cooler = CoolerComponent.__new__(CoolerComponent)
        cooler.name = "Test Cooler"
        cooler._attrs = {"Сокет": "LGA1700"}
        service = CompatibilityService.__new__(CompatibilityService)
        violations = service._check_cooler_cpu(cooler, cpu)
        assert len(violations) == 1
        assert violations[0].severity == Severity.CRITICAL
        assert violations[0].rule_id == "R3"

    def test_cooler_cpu_tdp_warning(self):
        """R9: TDP кулера меньше TDP CPU — предупреждение."""
        cpu = self._make_cpu(socket="AM4", tdp=125)
        cooler = CoolerComponent.__new__(CoolerComponent)
        cooler.name = "Test Cooler"
        cooler._attrs = {"Сокет": "AM4", "Рассеиваемая мощность": "65 W"}
        service = CompatibilityService.__new__(CompatibilityService)
        violations = service._check_cooler_cpu(cooler, cpu)
        warnings = [v for v in violations if v.severity == Severity.WARNING]
        assert len(warnings) == 1
        assert warnings[0].rule_id == "R9"

    def test_mb_case_form_factor_match(self):
        """R4: Форм-фактор MB поддерживается Case."""
        mb = self._make_mb(form_factor="atx")
        case = CaseComponent.__new__(CaseComponent)
        case.name = "Test Case"
        case._attrs = {"Форм-фактор совместимых плат": "atx, matx, itx"}
        service = CompatibilityService.__new__(CompatibilityService)
        violations = service._check_mb_case(mb, case)
        assert len(violations) == 0

    def test_mb_gpu_pcie_match(self):
        """W1: PCIe версия MB >= PCIe версия GPU."""
        mb = self._make_mb(pcie=4.0)
        gpu = GPUComponent.__new__(GPUComponent)
        gpu.name = "Test GPU"
        gpu._attrs = {"Интерфейс подключения": "PCIe 4.0"}
        service = CompatibilityService.__new__(CompatibilityService)
        violations = service._check_mb_gpu_pcie(mb, gpu)
        assert len(violations) == 0

    def test_mb_gpu_pcie_warning(self):
        """W1: PCIe версия MB < PCIe версия GPU — предупреждение."""
        mb = self._make_mb(pcie=3.0)
        gpu = GPUComponent.__new__(GPUComponent)
        gpu.name = "Test GPU"
        gpu._attrs = {"Интерфейс подключения": "PCIe 4.0"}
        service = CompatibilityService.__new__(CompatibilityService)
        violations = service._check_mb_gpu_pcie(mb, gpu)
        warnings = [v for v in violations if v.severity == Severity.WARNING]
        assert len(warnings) == 1
        assert warnings[0].rule_id == "W1"

    def test_check_against_build_all_compatible(self):
        """check_against_build не находит нарушений для совместимых компонентов."""
        cpu = self._make_cpu(socket="AM4")
        mb = self._make_mb(socket="AM4")
        ram = RAMComponent.__new__(RAMComponent)
        ram.name = "Test RAM"
        ram._attrs = {"Тип памяти": "DDR4", "Форм-фактор": "DIMM"}
        service = CompatibilityService.__new__(CompatibilityService)
        violations = service.check_against_build(mb, [cpu, ram])
        assert len(violations) == 0

    def test_check_against_build_has_violations(self):
        """check_against_build находит нарушения для несовместимых компонентов."""
        cpu = self._make_cpu(socket="AM4")
        mb = self._make_mb(socket="LGA1700")
        service = CompatibilityService.__new__(CompatibilityService)
        violations = service.check_against_build(mb, [cpu])
        assert len(violations) >= 1
        critical = [v for v in violations if v.severity == Severity.CRITICAL]
        assert len(critical) >= 1

    def test_validate_full_build_compatible(self):
        """validate_full_build не находит нарушений для совместимой сборки."""
        cpu = self._make_cpu(socket="AM4")
        mb = self._make_mb(socket="AM4")
        ram = RAMComponent.__new__(RAMComponent)
        ram.name = "Test RAM"
        ram._attrs = {"Тип памяти": "DDR4", "Форм-фактор": "DIMM"}
        service = CompatibilityService.__new__(CompatibilityService)
        violations = service.validate_full_build([cpu, mb, ram])
        assert len(violations) == 0

    def test_validate_full_build_incompatible(self):
        """validate_full_build находит нарушения для несовместимой сборки."""
        cpu = self._make_cpu(socket="AM4")
        mb = self._make_mb(socket="LGA1700")
        service = CompatibilityService.__new__(CompatibilityService)
        violations = service.validate_full_build([cpu, mb])
        assert len(violations) >= 1
        critical = [v for v in violations if v.severity == Severity.CRITICAL]
        assert len(critical) >= 1

    def test_get_compatible_options_all_compatible(self):
        """get_compatible_options возвращает все кандидаты без критических нарушений."""
        cpu = self._make_cpu(socket="AM4")
        mb1 = self._make_mb(socket="AM4")
        mb1.name = "MB1"
        mb2 = self._make_mb(socket="LGA1700")
        mb2.name = "MB2"
        service = CompatibilityService.__new__(CompatibilityService)
        result = service.get_compatible_options(
            ComponentType.MOTHERBOARD, [cpu], [mb1, mb2]
        )
        assert len(result) == 1
        assert result[0].name == "MB1"

    def test_get_compatible_options_all_incompatible(self):
        """get_compatible_options возвращает пустой список если все несовместимы."""
        cpu = self._make_cpu(socket="AM4")
        mb1 = self._make_mb(socket="LGA1700")
        mb1.name = "MB1"
        mb2 = self._make_mb(socket="LGA1200")
        mb2.name = "MB2"
        service = CompatibilityService.__new__(CompatibilityService)
        result = service.get_compatible_options(
            ComponentType.MOTHERBOARD, [cpu], [mb1, mb2]
        )
        assert result == []
