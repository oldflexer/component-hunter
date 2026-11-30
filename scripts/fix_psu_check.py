with open('dnsight/services/compatibility.py', 'r', encoding='utf-8') as f:
    content = f.read()

old = '''    def check_against_build(self, candidate, build_components: list) -> list[CompatibilityViolation]:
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
        return violations'''

new = '''    def check_against_build(self, candidate, build_components: list) -> list[CompatibilityViolation]:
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
            cpu = next((c for c in build_components if isinstance(c, CPUComponent)), None)
            gpu = next((c for c in build_components if isinstance(c, GPUComponent)), None)
            violations.extend(self.check_psu_total_power(candidate, cpu, gpu))

        return violations'''

if old in content:
    content = content.replace(old, new, 1)
    with open('dnsight/services/compatibility.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print('Done')
else:
    print('Pattern not found')