"""
Тесты для dnsight/core/backup.py
"""
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

import sqlite3
import tempfile
from pathlib import Path as PathLib

from dnsight.core.backup import (
    vacuum_database,
    check_db_integrity,
    create_backup,
    safe_create_backup,
    get_existing_backups,
    rotate_backups,
)


class TestVacuumDatabase:
    """Тесты для vacuum_database."""

    def test_vacuum_valid_db(self):
        """VACUUM на валидной БД."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        try:
            conn = sqlite3.connect(db_path)
            conn.execute("CREATE TABLE test (id INTEGER PRIMARY KEY, name TEXT)")
            conn.execute("INSERT INTO test (name) VALUES ('test')")
            conn.commit()
            conn.close()

            result = vacuum_database(db_path)
            assert result is True
        finally:
            PathLib(db_path).unlink(missing_ok=True)

    def test_vacuum_nonexistent_db(self):
        """VACUUM на несуществующем пути."""
        try:
            vacuum_database("/nonexistent/dir/path.db")
            assert False, "Expected sqlite3.OperationalError"
        except sqlite3.OperationalError:
            pass


class TestCheckDbIntegrity:
    """Тесты для check_db_integrity."""

    def test_valid_db(self):
        """Проверка целостности валидной БД."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name
        try:
            conn = sqlite3.connect(db_path)
            conn.execute("CREATE TABLE test (id INTEGER PRIMARY KEY)")
            conn.commit()
            conn.close()

            result = check_db_integrity(db_path)
            assert result is True
        finally:
            PathLib(db_path).unlink(missing_ok=True)

    def test_invalid_db(self):
        """Проверка целостности невалидной БД."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            f.write(b"not a sqlite database")
            db_path = f.name
        try:
            result = check_db_integrity(db_path)
            assert result is False
        finally:
            try:
                PathLib(db_path).unlink(missing_ok=True)
            except PermissionError:
                pass


class TestCreateBackup:
    """Тесты для create_backup."""

    def setup_method(self):
        self.temp_dir = PathLib(tempfile.mkdtemp())
        self.db_path = self.temp_dir / "test.db"
        self.backup_dir = self.temp_dir / "backups"
        self.backup_dir.mkdir(exist_ok=True)

        conn = sqlite3.connect(self.db_path)
        conn.execute("CREATE TABLE test (id INTEGER PRIMARY KEY, name TEXT)")
        conn.execute("INSERT INTO test (name) VALUES ('test1'), ('test2')")
        conn.commit()
        conn.close()

    def teardown_method(self):
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_create_backup_success(self):
        """Успешное создание бэкапа."""
        import dnsight.core.backup as backup_module
        orig_db_path = backup_module.DB_PATH
        orig_backup_dir = backup_module.BACKUP_DIR
        backup_module.DB_PATH = self.db_path
        backup_module.BACKUP_DIR = self.backup_dir

        try:
            result = create_backup()
            assert result is True
            backups = list(self.backup_dir.glob("dnsight_*.db"))
            assert len(backups) == 1
        finally:
            backup_module.DB_PATH = orig_db_path
            backup_module.BACKUP_DIR = orig_backup_dir

    def test_create_backup_missing_db(self):
        """Бэкап когда БД не существует."""
        import dnsight.core.backup as backup_module
        orig_db_path = backup_module.DB_PATH
        backup_module.DB_PATH = self.temp_dir / "nonexistent.db"

        try:
            result = create_backup()
            assert result is False
        finally:
            backup_module.DB_PATH = orig_db_path

    def test_create_backup_integrity_check(self):
        """Бэкап не создается при ошибке целостности."""
        import dnsight.core.backup as backup_module
        orig_db_path = backup_module.DB_PATH
        backup_module.DB_PATH = self.db_path

        # Портим БД
        with open(self.db_path, "wb") as f:
            f.write(b"not a sqlite database")

        try:
            result = create_backup()
            assert result is False
        finally:
            backup_module.DB_PATH = orig_db_path