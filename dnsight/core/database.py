from sqlalchemy import create_engine, event
from sqlalchemy.pool import NullPool
from sqlalchemy.orm import sessionmaker, Session
from ..config.settings import DATABASE_URL
from .models import Base, Setting
import json

engine = create_engine(
    DATABASE_URL,
    echo=False,
    connect_args={'check_same_thread': False},
    poolclass=NullPool
)
SessionLocal = sessionmaker(bind=engine)

def _init_default_settings():
    """Инициализация настроек по умолчанию."""
    from dnsight.config.settings import DNS_CATEGORIES, CATEGORY_MAPPING
    from dnsight.config.settings import PASSMARK_CATEGORIES, PASSMARK_CATEGORY_TO_TYPE
    from dnsight.config.settings import ComponentType
    from ..config.settings import CATEGORY_MAPPING as CATEGORY_TO_TYPE
    from ..core.models import ProductType
    
    db = SessionLocal()
    try:
        # Создаём типы продуктов, если их ещё нет
        for component_type in ComponentType:
            existing = db.query(ProductType).filter_by(name=component_type.value).first()
            if not existing:
                pt = ProductType(name=component_type.value)
                db.add(pt)
                db.flush()

        # Настройки DNS категорий
        dns_categories = [k for k in CATEGORY_TO_TYPE if k in DNS_CATEGORIES]
        _set_setting_if_not_exists(db, "dns_selected_categories", json.dumps(dns_categories), 
                                   "Выбранные категории для парсинга DNS (JSON список)")
        
        # Настройки PassMark категорий
        passmark_categories = list(PASSMARK_CATEGORY_TO_TYPE.keys()) if PASSMARK_CATEGORY_TO_TYPE else ["cpu", "gpu"]
        _set_setting_if_not_exists(db, "passmark_selected_categories", json.dumps(passmark_categories),
                                   "Выбранные категории для обновления PassMark (JSON список)")
        db.commit()
    except Exception:
        db.rollback()
    finally:
        db.close()

def _set_setting_if_not_exists(db, key: str, value: str, description: str = None):
    """Установить настройку, если её ещё нет."""
    existing = db.query(Setting).filter_by(key=key).first()
    if not existing:
        setting = Setting(key=key, value=value, description=description)
        db.add(setting)

# --- Helper функции для работы с настройками ---

def get_setting(key: str, default: str = None) -> str:
    """Получить значение настройки по ключу."""
    db = SessionLocal()
    try:
        setting = db.query(Setting).filter_by(key=key).first()
        return setting.value if setting else default
    finally:
        db.close()

def set_setting(key: str, value: str, description: str = None) -> None:
    """Установить значение настройки."""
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

def get_setting_json(key: str, default: list = None) -> list:
    """Получить значение настройки как JSON-список."""
    import json
    value = get_setting(key)
    if value:
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return default or []
    return default or []

def set_setting_json(key: str, value: list, description: str = None) -> None:
    """Установить значение настройки как JSON-список."""
    import json
    set_setting(key, json.dumps(value), description)

def get_db() -> Session:
    return SessionLocal()

def init_db():
    Base.metadata.create_all(bind=engine)
    _init_default_settings()

@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON;")
    cursor.close()