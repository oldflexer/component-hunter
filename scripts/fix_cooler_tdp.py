with open('dnsight/services/compatibility.py', 'r', encoding='utf-8') as f:
    content = f.read()

old = '''    def _check_cooler_cpu(self, cooler: CoolerComponent, cpu: CPUComponent) -> list[CompatibilityViolation]:
        """R3: Сокет кулера ∈ Сокеты CPU"""
        violations = []
        cpu_socket = cpu.get_socket().strip()
        cooler_sockets = cooler.get_sockets()

        if cpu_socket and cooler_sockets:
            if cpu_socket not in cooler_sockets:
                violations.append(CompatibilityViolation(
                    rule_id="R3",
                    severity=Severity.CRITICAL,
                    component_a=f"Cooler: {cooler.name}",
                    component_b=f"CPU: {cpu.name}",
                    message=f"Кулер не поддерживает сокет процессора: CPU={cpu_socket}, Cooler поддерживает={', '.join(cooler_sockets)}",
                    suggestion=f"Выберите кулер с поддержкой сокета {cpu_socket}"
                ))
        return violations'''

new = '''    def _check_cooler_cpu(self, cooler: CoolerComponent, cpu: CPUComponent) -> list[CompatibilityViolation]:
        """R3: Сокет кулера ∈ Сокеты CPU"""
        violations = []
        cpu_socket = cpu.get_socket().strip()
        cooler_sockets = cooler.get_sockets()

        if cpu_socket and cooler_sockets:
            if cpu_socket not in cooler_sockets:
                violations.append(CompatibilityViolation(
                    rule_id="R3",
                    severity=Severity.CRITICAL,
                    component_a=f"Cooler: {cooler.name}",
                    component_b=f"CPU: {cpu.name}",
                    message=f"Кулер не поддерживает сокет процессора: CPU={cpu_socket}, Cooler поддерживает={', '.join(cooler_sockets)}",
                    suggestion=f"Выберите кулер с поддержкой сокета {cpu_socket}"
                ))

        # R9: TDP кулера >= TDP процессора (предупреждение)
        cooler_tdp = cooler.get_tdp()
        cpu_tdp = cpu.get_tdp()
        if cooler_tdp > 0 and cpu_tdp > 0 and cooler_tdp < cpu_tdp:
            violations.append(CompatibilityViolation(
                rule_id="R9",
                severity=Severity.WARNING,
                component_a=f"Cooler: {cooler.name}",
                component_b=f"CPU: {cpu.name}",
                message=f"Кулер может быть недостаточно мощным: кулер={cooler_tdp}W, CPU TDP={cpu_tdp}W",
                suggestion=f"Выберите кулер с TDP >= {cpu_tdp}W"
            ))

        return violations'''

if old in content:
    content = content.replace(old, new, 1)
    with open('dnsight/services/compatibility.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print('Done')
else:
    print('Pattern not found')