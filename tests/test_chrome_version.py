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
        with patch(
            "dnsight.utils.chrome_version.detect_chrome_version", return_value=120
        ):
            assert is_chrome_installed() is True

    def test_is_chrome_installed_false(self):
        """is_chrome_installed возвращает False когда Chrome не установлен."""
        with patch(
            "dnsight.utils.chrome_version.detect_chrome_version",
            side_effect=RuntimeError("Chrome not found"),
        ):
            assert is_chrome_installed() is False


class TestDetectChromeVersionExtended:
    """Дополнительные тесты для detect_chrome_version."""

    def test_detect_via_subprocess_version(self):
        """Обнаружение через subprocess --version."""
        with (
            patch("sys.platform", "win32"),
            patch("winreg.OpenKey", side_effect=FileNotFoundError()),
            patch("subprocess.run") as mock_run,
            patch("os.path.exists", return_value=False),
        ):
            mock_result = MagicMock()
            mock_result.stdout = "Google Chrome 125.0.0.0"
            mock_run.return_value = mock_result
            version = detect_chrome_version()
            assert version == 125

    def test_detect_via_chrome_exe_path(self):
        """Обнаружение через путь к chrome.exe."""
        with (
            patch("sys.platform", "win32"),
            patch("winreg.OpenKey", side_effect=FileNotFoundError()),
            patch("subprocess.run", side_effect=FileNotFoundError()),
            patch("os.path.exists", return_value=True),
            patch("subprocess.run") as mock_run,
        ):
            mock_result = MagicMock()
            mock_result.stdout = "Google Chrome 118.0.0.0"
            mock_run.return_value = mock_result
            version = detect_chrome_version()
            assert version == 118

    def test_detect_non_windows_platform(self):
        """Не-Windows платформа использует google-chrome/chromium."""
        with (
            patch("sys.platform", "linux"),
            patch("shutil.which", return_value="/usr/bin/google-chrome"),
            patch("subprocess.run") as mock_run,
        ):
            mock_result = MagicMock()
            mock_result.stdout = "Google Chrome 130.0.0.0"
            mock_run.return_value = mock_result
            version = detect_chrome_version()
            assert version == 130

    def test_detect_all_methods_fail_raises_runtime_error(self):
        """Все методы не удались - RuntimeError."""
        with (
            patch("sys.platform", "win32"),
            patch("winreg.OpenKey", side_effect=FileNotFoundError()),
            patch("subprocess.run", side_effect=FileNotFoundError()),
            patch("os.path.exists", return_value=False),
        ):
            try:
                detect_chrome_version()
                assert False, "Expected RuntimeError"
            except RuntimeError:
                pass

    def test_detect_via_hklm_registry(self):
        """Обнаружение через HKLM реестр (когда HKCU падает)."""
        import winreg

        with (
            patch("sys.platform", "win32"),
            patch("dnsight.utils.chrome_version.winreg") as mock_winreg,
            patch(
                "dnsight.utils.chrome_version.subprocess.run",
                side_effect=FileNotFoundError(),
            ),
            patch("dnsight.utils.chrome_version.os.path.exists", return_value=False),
        ):
            mock_hklm_key = MagicMock()
            mock_hklm_key.__enter__ = MagicMock(return_value=mock_hklm_key)
            mock_hklm_key.__exit__ = MagicMock(return_value=False)

            def open_key_side_effect(root, path, *args, **kwargs):
                if root == winreg.HKEY_CURRENT_USER:
                    raise FileNotFoundError()
                return mock_hklm_key

            mock_winreg.OpenKey.side_effect = open_key_side_effect
            mock_winreg.QueryValueEx.return_value = ("120.0.0.0", None)
            mock_winreg.HKEY_CURRENT_USER = winreg.HKEY_CURRENT_USER
            mock_winreg.HKEY_LOCAL_MACHINE = winreg.HKEY_LOCAL_MACHINE

            version = detect_chrome_version()
            assert version == 120


class TestMainBlock:
    """Тесты для блока if __name__ == '__main__'."""

    def test_main_block_runtime_error(self):
        """Блок main обрабатывает RuntimeError."""
        import dnsight.utils.chrome_version as cv_module

        with (
            patch.object(
                cv_module,
                "detect_chrome_version",
                side_effect=RuntimeError("No Chrome"),
            ),
            patch("builtins.print") as mock_print,
        ):
            cv_module.main()
            mock_print.assert_called_with("Error: No Chrome")

    def test_main_block_success(self):
        """Блок main при успешном определении версии."""
        import dnsight.utils.chrome_version as cv_module

        with patch.object(cv_module, "detect_chrome_version", return_value=120):
            with patch("builtins.print") as mock_print:
                cv_module.main()
                mock_print.assert_called_with("Detected Chrome major version: 120")
