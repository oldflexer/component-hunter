import json

from sqlalchemy import create_engine, event
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from ..config.settings import DATABASE_URL
from .models import Base, ChangeLog, Setting

_is_sqlite = DATABASE_URL.startswith("sqlite")

_connect_args = {"check_same_thread": False}
if _is_sqlite:
    # Ждать до 30 секунд при блокировке БД вместо мгновенного "database is locked"
    _connect_args["timeout"] = 30

engine = create_engine(
    DATABASE_URL, echo=False, connect_args=_connect_args, poolclass=NullPool
)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


def _init_default_settings(db: Session | None = None) -> None:
    """Инициализация настроек по умолчанию при первом запуске.

    Создаёт типы продуктов (CPU, GPU, Motherboard, RAM, Case, Cooler, PSU, Storage)
    и базовые настройки для категорий парсинга DNS и PassMark.

    Args:
        db: Активная сессия SQLAlchemy. Если не передана — создаётся через SessionLocal.
    """
    from dnsight.config.settings import (
        DNS_CATEGORIES,
        PASSMARK_CATEGORY_TO_TYPE,
        ComponentType,
    )

    from ..config.settings import CATEGORY_MAPPING as CATEGORY_TO_TYPE
    from ..core.models import ProductType

    own_session = False
    if db is None:
        db = SessionLocal()
        own_session = True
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
    except SQLAlchemyError:
        db.rollback()
        raise
    finally:
        if own_session:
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


def get_setting(key: str, default: str | None = None, db: Session | None = None) -> str | None:
    """Получить значение настройки по ключу.

    Args:
        key: Ключ настройки.
        default: Значение по умолчанию, если настройка не найдена.
        db: Активная сессия SQLAlchemy. Если не передана — создаётся через SessionLocal.

    Returns:
        Значение настройки или default, если настройка отсутствует.
    """
    own_session = False
    if db is None:
        db = SessionLocal()
        own_session = True
    try:
        setting = db.query(Setting).filter_by(key=key).first()
        return setting.value if setting else default
    finally:
        if own_session:
            db.close()


def set_setting(
    key: str, value: str, description: str | None = None, db: Session | None = None
) -> None:
    """Установить значение настройки.

    Если настройка с таким ключом уже существует — обновляет её значение.
    В противном случае создаёт новую запись.

    Args:
        key: Ключ настройки.
        value: Значение настройки (строка).
        description: Описание настройки (опционально).
        db: Активная сессия SQLAlchemy. Если не передана — создаётся через SessionLocal.
    """
    own_session = False
    if db is None:
        db = SessionLocal()
        own_session = True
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
        if own_session:
            db.close()


def get_setting_json(
    key: str, default: list | None = None, db: Session | None = None
) -> list:
    """Получить значение настройки как JSON-список.

    Args:
        key: Ключ настройки.
        default: Значение по умолчанию, если настройка не найдена или некорректна.
        db: Активная сессия SQLAlchemy. Если не передана — создаётся через SessionLocal.

    Returns:
        Список значений из JSON или default, если настройка отсутствует.
    """
    own_session = False
    if db is None:
        db = SessionLocal()
        own_session = True
    try:
        value = get_setting(key, db=db)
        if value:
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return default or []
        return default or []
    finally:
        if own_session:
            db.close()


def set_setting_json(
    key: str,
    value: list,
    description: str | None = None,
    db: Session | None = None,
) -> None:
    """Установить значение настройки как JSON-список.

    Args:
        key: Ключ настройки.
        value: Список значений для сохранения в формате JSON.
        description: Описание настройки (опционально).
        db: Активная сессия SQLAlchemy. Если не передана — создаётся через SessionLocal.
    """
    set_setting(key, json.dumps(value), description, db=db)


def get_db() -> Session:
    """Создать и вернуть новую сессию SQLAlchemy.

    Returns:
        Экземпляр сессии SQLAlchemy для работы с базой данных.
    """
    return SessionLocal()


def init_db(engine=None, db=None) -> None:
    """Инициализировать базу данных.

    Создаёт все таблицы по моделям SQLAlchemy и заполняет настройки по умолчанию.

    Args:
        engine: Движок SQLAlchemy. Если не передан — используется модульный engine.
        db: Активная сессия SQLAlchemy. Если передана — используется она.
    """
    bind_engine = engine if engine is not None else globals().get("engine")
    Base.metadata.create_all(bind=bind_engine)
    if db is not None:
        _init_default_settings(db)
    else:
        # Создаём сессию привязанную к переданному engine (или модульному)
        from sqlalchemy.orm import sessionmaker as _sessionmaker
        session_db = _sessionmaker(bind=bind_engine)()
        try:
            _init_default_settings(session_db)
        finally:
            session_db.close()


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


# --- Аудит-лог изменений (Эпик 12.4) ---

from datetime import datetime as _datetime

_TRACKED_TABLES = [
    "product_types",
    "models",
    "products",
    "attributes",
    "attribute_values",
    "model_scores",
    "saved_builds",
]


def _serialize_value(val):
    """Сериализовать значение для записи в JSON аудит-лога."""
    if val is None:
        return None
    if isinstance(val, _datetime):
        return val.isoformat()
    return str(val)


def _extract_values(target):
    """Извлечь значения атрибутов объекта в словарь."""
    from sqlalchemy import inspect  # noqa: E402

    insp = inspect(target)
    values = {}
    for attr in insp.attrs:
        if attr.key in ("_sa_instance_state",):
            continue
        try:
            values[attr.key] = _serialize_value(getattr(target, attr.key))
        except Exception:  # noqa: BLE001
            values[attr.key] = None
    return values


def log_change(
    session: Session,
    table_name: str,
    record_id: int,
    action: str,
    old_values: dict | None = None,
    new_values: dict | None = None,
    changed_by: str | None = None,
) -> None:
    """Создать запись в ChangeLog об изменении записи.

    Args:
        session: Активная сессия SQLAlchemy.
        table_name: Имя таблицы.
        record_id: ID изменённой записи.
        action: Тип действия (INSERT, UPDATE, DELETE).
        old_values: Старые значения (для UPDATE/DELETE).
        new_values: Новые значения (для INSERT/UPDATE).
        changed_by: Кем изменено (опционально).
    """
    import json  # noqa: E402

    log_entry = ChangeLog(
        table_name=table_name,
        record_id=record_id,
        action=action,
        old_values=json.dumps(old_values, ensure_ascii=False) if old_values else None,
        new_values=json.dumps(new_values, ensure_ascii=False) if new_values else None,
        changed_by=changed_by,
    )
    session.add(log_entry)