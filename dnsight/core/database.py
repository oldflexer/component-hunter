import json

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from ..config.settings import DATABASE_URL
from .models import Base, Setting

_is_sqlite = DATABASE_URL.startswith("sqlite")

_connect_args = {"check_same_thread": False}
if _is_sqlite:
    # Ждать до 30 секунд при блокировке БД вместо мгновенного "database is locked"
    _connect_args["timeout"] = 30

engine = create_engine(
    DATABASE_URL, echo=False, connect_args=_connect_args, poolclass=NullPool
)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


def _init_default_settings() -> None:
    """Инициализация настроек по умолчанию при первом запуске.

    Создаёт типы продуктов (CPU, GPU, Motherboard, RAM, Case, Cooler, PSU, Storage)
    и базовые настройки для категорий парсинга DNS и PassMark.
    """
    from dnsight.config.settings import (
        DNS_CATEGORIES,
        PASSMARK_CATEGORY_TO_TYPE,
        ComponentType,
    )

    from ..config.settings import CATEGORY_MAPPING as CATEGORY_TO_TYPE
    from ..core.models import ProductType

    db = SessionLocal()
    try:
        # Создаём типы продуктов, если их ещё нет
        for component_type in ComponentType:
            existing = (
                db.query(ProductType).filter_by(name=component_type.value).first()
            )
            if not existing:
                pt = ProductType(name=component_type.value)
                db.add(pt)
                db.flush()

        # Настройки DNS категорий
        dns_categories = [k for k in CATEGORY_TO_TYPE if k in DNS_CATEGORIES]
        _set_setting_if_not_exists(
            db,
            "dns_selected_categories",
            json.dumps(dns_categories),
            "Выбранные категории для парсинга DNS (JSON список)",
        )

        # Настройки PassMark категорий
        passmark_categories = (
            list(PASSMARK_CATEGORY_TO_TYPE.keys())
            if PASSMARK_CATEGORY_TO_TYPE
            else ["cpu", "gpu"]
        )
        _set_setting_if_not_exists(
            db,
            "passmark_selected_categories",
            json.dumps(passmark_categories),
            "Выбранные категории для обновления PassMark (JSON список)",
        )
        db.commit()
    except Exception:  # noqa: BLE001
        db.rollback()
    finally:
        db.close()


def _set_setting_if_not_exists(
    db: Session, key: str, value: str, description: str | None = None
) -> None:
    """Установить настройку, если её ещё нет в базе.

    Args:
        db: Активная сессия SQLAlchemy.
        key: Ключ настройки.
        value: Значение настройки (строка).
        description: Описание настройки (опционально).
    """
    existing = db.query(Setting).filter_by(key=key).first()
    if not existing:
        setting = Setting(key=key, value=value, description=description)
        db.add(setting)


# --- Helper функции для работы с настройками ---


def get_setting(key: str, default: str | None = None) -> str | None:
    """Получить значение настройки по ключу.

    Args:
        key: Ключ настройки.
        default: Значение по умолчанию, если настройка не найдена.

    Returns:
        Значение настройки или default, если настройка отсутствует.
    """
    db = SessionLocal()
    try:
        setting = db.query(Setting).filter_by(key=key).first()
        return setting.value if setting else default
    finally:
        db.close()


def set_setting(key: str, value: str, description: str | None = None) -> None:
    """Установить значение настройки.

    Если настройка с таким ключом уже существует — обновляет её значение.
    В противном случае создаёт новую запись.

    Args:
        key: Ключ настройки.
        value: Значение настройки (строка).
        description: Описание настройки (опционально).
    """
    db = SessionLocal()
    try:
        setting = db.query(Setting).filter_by(key=key).first()
        if setting:
            setting.value = value
            if description:
                setting.description = description
        else:
            setting = Setting(key=key, value=value, description=description)
            db.add(setting)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def get_setting_json(key: str, default: list | None = None) -> list:
    """Получить значение настройки как JSON-список.

    Args:
        key: Ключ настройки.
        default: Значение по умолчанию, если настройка не найдена или некорректна.

    Returns:
        Список значений из JSON или default, если настройка отсутствует.
    """
    import json

    value = get_setting(key)
    if value:
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return default or []
    return default or []


def set_setting_json(key: str, value: list, description: str | None = None) -> None:
    """Установить значение настройки как JSON-список.

    Args:
        key: Ключ настройки.
        value: Список значений для сохранения в формате JSON.
        description: Описание настройки (опционально).
    """
    import json

    set_setting(key, json.dumps(value), description)


def get_db() -> Session:
    """Создать и вернуть новую сессию SQLAlchemy.

    Returns:
        Экземпляр сессии SQLAlchemy для работы с базой данных.
    """
    return SessionLocal()


def init_db() -> None:
    """Инициализировать базу данных.

    Создаёт все таблицы по моделям SQLAlchemy и заполняет настройки по умолчанию.
    """
    Base.metadata.create_all(bind=engine)
    _init_default_settings()


@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """Включить поддержку внешних ключей в SQLite при каждом подключении.

    Args:
        dbapi_connection: Соединение DBAPI (sqlite3).
        connection_record: Запись соединения SQLAlchemy.
    """
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON;")
    if _is_sqlite:
        # Ожидание освобождения блокировки до 30 секунд (защита от "database is locked")
        cursor.execute("PRAGMA busy_timeout=30000;")
    cursor.close()
