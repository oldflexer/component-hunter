# dnsight/utils/chrome_version.py
"""Утилита для автоматического определения версии установленного Chrome."""

import logging
import os
import re
import shutil
import subprocess
import sys
import winreg

logger = logging.getLogger(__name__)


def is_chrome_installed() -> bool:
    """Проверяет, установлен ли Chrome в системе.

    Returns:
        True если Chrome найден, False в противном случае
    """
    try:
        detect_chrome_version()
        return True
    except RuntimeError:
        return False


def detect_chrome_version() -> int:
    """
    Определяет мажорную версию установленного Chrome.

    Returns:
        Мажорная версия Chrome (например, 156)

    Raises:
        RuntimeError: Если не удалось определить версию
    """
    # Способ 1: Реестр Windows (HKEY_CURRENT_USER)
    if sys.platform == "win32":
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER, r"Software\Google\Chrome\BLBeacon"
            )
            version, _ = winreg.QueryValueEx(key, "version")
            winreg.CloseKey(key)
            major_version = int(version.split(".")[0])
            logger.debug(f"Chrome version detected via HKCU registry: {major_version}")
            return major_version
        except Exception as e:  # noqa: BLE001
            logger.debug(f"Failed to detect Chrome version via HKCU registry: {e}")

        # Способ 2: Реестр Windows (HKEY_LOCAL_MACHINE) - для системных установок
        try:
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE, r"Software\Google\Chrome\BLBeacon"
            )
            version, _ = winreg.QueryValueEx(key, "version")
            winreg.CloseKey(key)
            major_version = int(version.split(".")[0])
            logger.debug(f"Chrome version detected via HKLM registry: {major_version}")
            return major_version
        except Exception as e:  # noqa: BLE001
            logger.debug(f"Failed to detect Chrome version via HKLM registry: {e}")

    # Способ 3: Fallback через chrome.exe --version (Windows) или google-chrome --version (Linux/macOS)
    chrome_commands = []
    if sys.platform == "win32":
        chrome_commands = ["chrome.exe"]
    else:
        chrome_commands = ["google-chrome", "chromium", "chromium-browser"]

    for cmd in chrome_commands:
        try:
            result = subprocess.run(
                [cmd, "--version"],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
                creationflags=subprocess.CREATE_NO_WINDOW
                if sys.platform == "win32" and hasattr(subprocess, "CREATE_NO_WINDOW")
                else 0,
            )
            match = re.search(r"(\d+)\.", result.stdout)
            if match:
                major_version = int(match.group(1))
                logger.debug(
                    f"Chrome version detected via {cmd} --version: {major_version}"
                )
                return major_version
        except Exception as e:  # noqa: BLE001
            logger.debug(f"Failed to detect Chrome version via {cmd} --version: {e}")

    # Способ 4: Попытка найти chrome.exe в стандартных путях (Windows)
    if sys.platform == "win32":
        chrome_paths = [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
            os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
        ]
        for path in chrome_paths:
            try:
                if os.path.exists(path):
                    result = subprocess.run(
                        [path, "--version"],
                        capture_output=True,
                        text=True,
                        timeout=10,
                        check=False,
                        creationflags=subprocess.CREATE_NO_WINDOW
                        if hasattr(subprocess, "CREATE_NO_WINDOW")
                        else 0,
                    )
                    match = re.search(r"(\d+)\.", result.stdout)
                    if match:
                        major_version = int(match.group(1))
                        logger.debug(
                            f"Chrome version detected via {path}: {major_version}"
                        )
                        return major_version
            except Exception as e:  # noqa: BLE001
                logger.debug(f"Failed to detect Chrome version via {path}: {e}")
                continue
    else:
        # Linux/macOS: поиск в PATH
        for cmd in chrome_commands:
            path = shutil.which(cmd)
            if path:
                try:
                    result = subprocess.run(
                        [path, "--version"],
                        capture_output=True,
                        text=True,
                        timeout=10,
                        check=False,
                    )
                    match = re.search(r"(\d+)\.", result.stdout)
                    if match:
                        major_version = int(match.group(1))
                        logger.debug(
                            f"Chrome version detected via {path}: {major_version}"
                        )
                        return major_version
                except Exception as e:  # noqa: BLE001
                    logger.debug(f"Failed to detect Chrome version via {path}: {e}")
                    continue

    raise RuntimeError(
        "Не удалось определить версию Chrome. "
        "Убедитесь, что Google Chrome (или Chromium) установлен и доступен в PATH."
    )


def main():
    """Точка входа для запуска из командной строки."""
    logging.basicConfig(level=logging.DEBUG)
    try:
        version = detect_chrome_version()
        print(f"Detected Chrome major version: {version}")
    except RuntimeError as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
