"""
Тесты для dashboard/pages/settings.py и связанных функций настроек/бэкапа.
"""

import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from dnsight.core.backup import (
    check_db_integrity,
    create_backup,
    get_existing_backups,
    rotate_backups,
    safe_create_backup,
)
from dnsight.core.database import (
    Base,
    get_setting,
    get_setting_json,
    init_db,
    set_setting,
    set_setting_json,
)


class TestGetSetSetting:
    """Тесты для get_setting / set_setting."""

    def setup_method(self):
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()
        self.db.execute(text("PRAGMA busy_timeout = 30000"))

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_set_and_get_setting(self):
        """Установка и получение строковой настройки."""
        set_setting("test_key", "test_value", "Test description")
        value = get_setting("test_key")
        assert value == "test_value"

    def test_get_setting_default(self):
        """Получение несуществующей настройки возвращает default."""
        value = get_setting("nonexistent_key", default="default_val")
        assert value == "default_val"

    def test_get_setting_no_default(self):
        """Получение несуществующей настройки без default возвращает None."""
        value = get_setting("nonexistent_key")
        assert value is None

    def test_update_existing_setting(self):
        """Обновление существующей настройки."""
        set_setting("test_key", "value1")
        set_setting("test_key", "value2")
        value = get_setting("test_key")
        assert value == "value2"


class TestGetSetSettingJson:
    """Тесты для get_setting_json / set_setting_json."""

    def setup_method(self):
        self.engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=self.engine)
        SessionFactory = sessionmaker(bind=self.engine)
        self.db = SessionFactory()
        self.db.execute(text("PRAGMA busy_timeout = 30000"))

    def teardown_method(self):
        self.db.close()
        self.engine.dispose()

    def test_set_and_get_setting_json(self):
        """Установка и получение JSON-настройки."""
        set_setting_json("test_list", ["a", "b", "c"])
        value = get_setting_json("test_list")
        assert value == ["a", "b", "c"]

    def test_get_setting_json_default(self):
        """Получение несуществующей JSON-настройки возвращает default."""
        value = get_setting_json("nonexistent", default=["x", "y"])
        assert value == ["x", "y"]

    def test_get_setting_json_invalid_json(self):
        """Получение настройки с некорректным JSON возвращает default."""
        set_setting("bad_json", "{invalid json}")
        value = get_setting_json("bad_json", default=["fallback"])
        assert value == ["fallback"]

    def test_get_setting_json_empty_default(self):
        """Получение несуществующей настройки без default возвращает []."""
        value = get_setting_json("nonexistent")
        assert value == []


class TestCheckDbIntegrity:
    """Тесты для check_db_integrity."""

    def test_check_db_integrity_valid(self):
        """Проверка целостности валидной БД."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            import sqlite3

            conn = sqlite3.connect(db_path)
            conn.execute("CREATE TABLE test (id INTEGER PRIMARY KEY)")
            conn.execute("INSERT INTO test (id) VALUES (1)")
            conn.commit()
            conn.close()

            assert check_db_integrity(db_path) is True

    def test_check_db_integrity_nonexistent(self):
        """Проверка целостности несуществующего файла."""
        assert check_db_integrity(Path("/nonexistent/path/test.db")) is False


class TestGetExistingBackups:
    """Тесты для get_existing_backups."""

    def test_get_existing_backups_empty(self):
        """Пустая директория бэкапов возвращает пустой список."""
        with tempfile.TemporaryDirectory() as tmpdir:
            backup_dir = Path(tmpdir) / "backups"
            backup_dir.mkdir()
            with patch("dnsight.core.backup.BACKUP_DIR", backup_dir):
                backups = get_existing_backups()
                assert backups == []

    def test_get_existing_backups_sorted(self):
        """Бэкапы сортируются по времени (новые первые)."""
        with tempfile.TemporaryDirectory() as tmpdir:
            backup_dir = Path(tmpdir) / "backups"
            backup_dir.mkdir()

            names = [
                "dnsight_20260101_100000_000000.db",
                "dnsight_20260102_100000_000000.db",
                "dnsight_20260103_100000_000000.db",
            ]
            for name in names:
                (backup_dir / name).touch()

            with patch("dnsight.core.backup.BACKUP_DIR", backup_dir):
                backups = get_existing_backups()
                assert len(backups) == 3
                assert backups[0].name == "dnsight_20260103_100000_000000.db"
                assert backups[1].name == "dnsight_20260102_100000_000000.db"
                assert backups[2].name == "dnsight_20260101_100000_000000.db"


class TestRotateBackups:
    """Тесты для rotate_backups."""

    def test_rotate_backups_keeps_max(self):
        """Ротация оставляет только MAX_BACKUPS последних."""
        with tempfile.TemporaryDirectory() as tmpdir:
            backup_dir = Path(tmpdir) / "backups"
            backup_dir.mkdir()

            names = [f"dnsight_2026010{i}_100000_000000.db" for i in range(1, 6)]
            for name in names:
                (backup_dir / name).touch()

            with (
                patch("dnsight.core.backup.BACKUP_DIR", backup_dir),
                patch("dnsight.core.backup.MAX_BACKUPS", 3),
            ):
                rotate_backups()

                remaining = list(backup_dir.glob("dnsight_*.db"))
                assert len(remaining) == 3
                remaining_names = sorted([b.name for b in remaining])
                assert remaining_names == [
                    "dnsight_20260103_100000_000000.db",
                    "dnsight_20260104_100000_000000.db",
                    "dnsight_20260105_100000_000000.db",
                ]


class TestCreateBackup:
    """Тесты для create_backup."""

    def test_create_backup_success(self):
        """Успешное создание бэкапа."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            backup_dir = Path(tmpdir) / "backups"
            backup_dir.mkdir()

            import sqlite3

            conn = sqlite3.connect(db_path)
            conn.execute("CREATE TABLE test (id INTEGER PRIMARY KEY)")
            conn.execute("INSERT INTO test (id) VALUES (1)")
            conn.commit()
            conn.close()

            with (
                patch("dnsight.core.backup.DB_PATH", db_path),
                patch("dnsight.core.backup.BACKUP_DIR", backup_dir),
            ):
                success = create_backup()
                assert success is True

                backups = list(backup_dir.glob("dnsight_*.db"))
                assert len(backups) == 1

    def test_create_backup_db_not_exists(self):
        """Бэкап несуществующей БД возвращает False."""
        with tempfile.TemporaryDirectory() as tmpdir:
            backup_dir = Path(tmpdir) / "backups"
            backup_dir.mkdir()
            db_path = Path(tmpdir) / "nonexistent.db"

            with (
                patch("dnsight.core.backup.DB_PATH", db_path),
                patch("dnsight.core.backup.BACKUP_DIR", backup_dir),
            ):
                success = create_backup()
                assert success is False


class TestSafeCreateBackup:
    """Тесты для safe_create_backup."""

    def test_safe_create_backup_success(self):
        """Успешное безопасное создание бэкапа."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            backup_dir = Path(tmpdir) / "backups"
            backup_dir.mkdir()

            import sqlite3

            conn = sqlite3.connect(db_path)
            conn.execute("CREATE TABLE test (id INTEGER PRIMARY KEY)")
            conn.execute("INSERT INTO test (id) VALUES (1)")
            conn.commit()
            conn.close()

            callback_calls = []

            def callback(msg):
                callback_calls.append(msg)

            with (
                patch("dnsight.core.backup.DB_PATH", db_path),
                patch("dnsight.core.backup.BACKUP_DIR", backup_dir),
            ):
                success = safe_create_backup(text_callback=callback)
                assert success is True
                assert len(callback_calls) == 1
                assert "Бэкап БД создан" in callback_calls[0]

    def test_safe_create_backup_failure(self):
        """Безопасное создание бэкапа при ошибке возвращает False."""
        with tempfile.TemporaryDirectory() as tmpdir:
            backup_dir = Path(tmpdir) / "backups"
            backup_dir.mkdir()
            db_path = Path(tmpdir) / "nonexistent.db"

            callback_calls = []

            def callback(msg):
                callback_calls.append(msg)

            with (
                patch("dnsight.core.backup.DB_PATH", db_path),
                patch("dnsight.core.backup.BACKUP_DIR", backup_dir),
            ):
                success = safe_create_backup(text_callback=callback)
                assert success is False
                assert len(callback_calls) == 1
                assert (
                    "Бэкап не создан" in callback_calls[0]
                    or "Ошибка бэкапа" in callback_calls[0]
                )


class TestInitDb:
    """Тесты для init_db."""

    def test_init_db_creates_settings(self):
        """Инициализация БД создаёт настройки по умолчанию."""
        engine = create_engine(
            "sqlite:///:memory:", connect_args={"check_same_thread": False}
        )
        Base.metadata.create_all(bind=engine)
        SessionFactory = sessionmaker(bind=engine)
        db = SessionFactory()
        try:
            init_db(engine=engine)
            dns_cats = get_setting_json("dns_selected_categories", db=db)
            assert isinstance(dns_cats, list)
            assert len(dns_cats) > 0

            pm_cats = get_setting_json("passmark_selected_categories", db=db)
            assert isinstance(pm_cats, list)
            assert len(pm_cats) > 0
        finally:
            db.close()
            engine.dispose()
