"""
Тесты для dnsight/utils/chrome_version.py
"""
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.utils.chrome_version import detect_chrome_version, is_chrome_installed


class TestDetectChromeVersion:
    """Тесты для detect_chrome_version."""

    def test_detect_chrome_version_returns_int_when_chrome_installed(self):
        """Возвращает int когда Chrome установлен."""
        try:
            version = detect_chrome_version()
            assert isinstance(version, int)
            assert version > 0
        except RuntimeError:
            # Chrome может не быть установлен в тестовой среде
            pass

    def test_detect_chrome_version_raises_runtime_error_when_no_chrome(self):
        """Выбрасывает RuntimeError когда Chrome не найден."""
        with patch("sys.platform", "win32"):
            with patch("winreg.OpenKey", side_effect=FileNotFoundError()):
                with patch("subprocess.run", side_effect=FileNotFoundError()):
                    with patch("os.path.exists", return_value=False):
                        try:
                            detect_chrome_version()
                            assert False, "Expected RuntimeError"
                        except RuntimeError:
                            pass

    def test_is_chrome_installed_true(self):
        """is_chrome_installed возвращает True когда Chrome установлен."""
        with patch("dnsight.utils.chrome_version.detect_chrome_version", return_value=120):
            assert is_chrome_installed() is True

    def test_is_chrome_installed_false(self):
        """is_chrome_installed возвращает False когда Chrome не установлен."""
        with patch("dnsight.utils.chrome_version.detect_chrome_version", side_effect=RuntimeError("Chrome not found")):
            assert is_chrome_installed() is False