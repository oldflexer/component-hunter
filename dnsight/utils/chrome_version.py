# dnsight/utils/chrome_version.py
"""Утилита для автоматического определения версии установленного Chrome."""
import winreg
import subprocess
import re
import logging

logger = logging.getLogger(__name__)


def detect_chrome_version() -> int:
    """
    Определяет мажорную версию установленного Chrome.
    
    Returns:
        Мажорная версия Chrome (например, 156)
        
    Raises:
        RuntimeError: Если не удалось определить версию
    """
    # Способ 1: Реестр Windows (HKEY_CURRENT_USER)
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Google\Chrome\BLBeacon")
        version, _ = winreg.QueryValueEx(key, "version")
        winreg.CloseKey(key)
        major_version = int(version.split(".")[0])
        logger.debug(f"Chrome version detected via HKCU registry: {major_version}")
        return major_version
    except Exception as e:
        logger.debug(f"Failed to detect Chrome version via HKCU registry: {e}")
    
    # Способ 2: Реестр Windows (HKEY_LOCAL_MACHINE) - для системных установок
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"Software\Google\Chrome\BLBeacon")
        version, _ = winreg.QueryValueEx(key, "version")
        winreg.CloseKey(key)
        major_version = int(version.split(".")[0])
        logger.debug(f"Chrome version detected via HKLM registry: {major_version}")
        return major_version
    except Exception as e:
        logger.debug(f"Failed to detect Chrome version via HKLM registry: {e}")
    
    # Способ 3: Fallback через chrome.exe --version
    try:
        result = subprocess.run(
            ["chrome.exe", "--version"],
            capture_output=True,
            text=True,
            timeout=10,
            creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
        )
        match = re.search(r"(\d+)\.", result.stdout)
        if match:
            major_version = int(match.group(1))
            logger.debug(f"Chrome version detected via chrome.exe --version: {major_version}")
            return major_version
    except Exception as e:
        logger.debug(f"Failed to detect Chrome version via chrome.exe --version: {e}")
    
    # Способ 4: Попытка найти chrome.exe в стандартных путях
    chrome_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Users\{}\AppData\Local\Google\Chrome\Application\chrome.exe".format(
            subprocess.check_output(["cmd", "/c", "echo %USERNAME%"], text=True).strip()
        ),
    ]
    for path in chrome_paths:
        try:
            import os
            if os.path.exists(path):
                result = subprocess.run(
                    [path, "--version"],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, 'CREATE_NO_WINDOW') else 0
                )
                match = re.search(r"(\d+)\.", result.stdout)
                if match:
                    major_version = int(match.group(1))
                    logger.debug(f"Chrome version detected via {path}: {major_version}")
                    return major_version
        except Exception as e:
            logger.debug(f"Failed to detect Chrome version via {path}: {e}")
            continue
    
    raise RuntimeError(
        "Не удалось определить версию Chrome. "
        "Убедитесь, что Google Chrome установлен и доступен в PATH."
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.DEBUG)
    try:
        version = detect_chrome_version()
        print(f"Detected Chrome major version: {version}")
    except RuntimeError as e:
        print(f"Error: {e}")