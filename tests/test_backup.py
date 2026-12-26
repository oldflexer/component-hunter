"""
Тесты для системы бэкапов (scripts/backup_db.py)
"""
import os
import shutil
import tempfile
import sqlite3
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from scripts.backup_db import (
    create_backup,
    safe_create_backup,
    get_existing_backups,
    rotate_backups,
    check_db_integrity,
    vacuum_database,
    DB_PATH,
    BACKUP_DIR,
    MAX_BACKUPS,
)


class TestBackupSystem:
    """Тесты для системы бэкапов."""

    def setup_method(self):
        self.temp_dir = Path(tempfile.mkdtemp())
        self.db_path = self.temp_dir / "test.db"
        self.backup_dir = self.temp_dir / "backups"
        self.backup_dir.mkdir(exist_ok=True)

        conn = sqlite3.connect(self.db_path)
        conn.execute("CREATE TABLE test (id INTEGER PRIMARY KEY, name TEXT)")
        conn.execute("INSERT INTO test (name) VALUES ('test1'), ('test2')")
        conn.commit()
        conn.close()

        import scripts.backup_db as backup_module
        self.original_db_path = backup_module.DB_PATH
        self.original_backup_dir = backup_module.BACKUP_DIR
        backup_module.DB_PATH = self.db_path
        backup_module.BACKUP_DIR = self.backup_dir

    def teardown_method(self):
        import scripts.backup_db as backup_module
        backup_module.DB_PATH = self.original_db_path
        backup_module.BACKUP_DIR = self.original_backup_dir
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_check_db_integrity_valid(self):
        from scripts.backup_db import check_db_integrity
        assert check_db_integrity(self.db_path) is True

    def test_check_db_integrity_invalid(self):
        from scripts.backup_db import check_db_integrity
        bad_db = self.temp_dir / "bad.db"
        bad_db.write_bytes(b"not a sqlite database")
        assert check_db_integrity(bad_db) is False

    def test_create_backup_basic(self):
        result = create_backup()
        assert result is True
        backups = list(self.backup_dir.glob("dnsight_*.db"))
        assert len(backups) == 1

    def test_backup_filename_format(self):
        create_backup()
        backups = list(self.backup_dir.glob("dnsight_*.db"))
        assert len(backups) == 1
        name = backups[0].stem
        parts = name.split('_')
        assert len(parts) >= 4
        assert parts[0] == "dnsight"
        assert len(parts[1]) == 8
        assert len(parts[2]) == 6
        assert len(parts[3]) == 6

    def test_backup_rotation_keeps_max(self):
        for _ in range(MAX_BACKUPS + 2):
            create_backup()
        backups = get_existing_backups()
        assert len(backups) == MAX_BACKUPS

    def test_backup_rotation_removes_oldest(self):
        import time
        for _ in range(MAX_BACKUPS + 1):
            create_backup()
            time.sleep(0.01)
        backups = get_existing_backups()
        assert len(backups) == MAX_BACKUPS
        timestamps = []
        for b in backups:
            name = b.stem
            parts = name.split('_')
            ts = '_'.join(parts[1:4])
            timestamps.append(ts)
        assert timestamps == sorted(timestamps, reverse=True)

    def test_safe_create_backup_returns_bool(self):
        result = safe_create_backup()
        assert isinstance(result, bool)
        assert result is True

    def test_safe_create_backup_with_callback(self):
        messages = []
        def callback(msg):
            messages.append(msg)
        result = safe_create_backup(text_callback=callback)
        assert result is True
        assert len(messages) == 1
        assert "📦 Бэкап БД создан" in messages[0]

    def test_vacuum_database(self):
        from scripts.backup_db import vacuum_database
        conn = sqlite3.connect(self.db_path)
        for i in range(100):
            conn.execute("INSERT INTO test (name) VALUES (?)", (f"item{i}",))
        conn.commit()
        conn.execute("DELETE FROM test WHERE id > 50")
        conn.commit()
        conn.close()
        result = vacuum_database(self.db_path)
        assert result is True

    def test_backup_preserves_data(self):
        create_backup()
        backups = list(self.backup_dir.glob("dnsight_*.db"))
        backup_path = backups[0]
        conn = sqlite3.connect(backup_path)
        cursor = conn.execute("SELECT COUNT(*) FROM test")
        count = cursor.fetchone()[0]
        conn.close()
        assert count == 2


class TestBackupEdgeCases:
    """Тесты граничных случаев."""

    def setup_method(self):
        self.temp_dir = Path(tempfile.mkdtemp())
        self.db_path = self.temp_dir / "test.db"
        self.backup_dir = self.temp_dir / "backups"
        self.backup_dir.mkdir(exist_ok=True)

        conn = sqlite3.connect(self.db_path)
        conn.execute("CREATE TABLE test (id INTEGER PRIMARY KEY)")
        conn.commit()
        conn.close()

        import scripts.backup_db as backup_module
        self.original_db_path = backup_module.DB_PATH
        self.original_backup_dir = backup_module.BACKUP_DIR
        backup_module.DB_PATH = self.db_path
        backup_module.BACKUP_DIR = self.backup_dir

    def teardown_method(self):
        import scripts.backup_db as backup_module
        backup_module.DB_PATH = self.original_db_path
        backup_module.BACKUP_DIR = self.original_backup_dir
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_create_backup_missing_db(self):
        import scripts.backup_db as backup_module
        backup_module.DB_PATH = self.temp_dir / "nonexistent.db"
        result = create_backup()
        assert result is False

    def test_duplicate_timestamp_handling(self):
        create_backup()
        create_backup()
        backups = list(self.backup_dir.glob("dnsight_*.db"))
        assert len(backups) == 2


if __name__ == "__main__":
    import pytest
    pytest.main([__file__, "-v"])
