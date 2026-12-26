#!/usr/bin/env python3
"""
Скрипт профилирования производительности загрузки страниц дашборда.
Замеряет время выполнения ключевых функций получения данных.
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.core.database import SessionLocal, init_db
from dnsight.core.models import ProductType, Product, Model, ModelScore, PriceHistory, BenefitHistory, Attribute, AttributeValue
from dnsight.services.component_service import ComponentService
from dnsight.services.compatibility import CompatibilityService
from dnsight.config.settings import ComponentType
from dnsight.core.metrics import get_last_price, get_last_score, get_last_benefit


def timed(name, func, *args, **kwargs):
    """Замеряет время выполнения функции и выводит результат."""
    start = time.perf_counter()
    result = func(*args, **kwargs)
    elapsed = time.perf_counter() - start
    print(f"  {name}: {elapsed:.3f}s")
    return result, elapsed


def profile_database_queries(db):
    """Замеряет время базовых запросов к БД."""
    print("\n=== Базовые запросы к БД ===")
    timed("ProductType.count", db.query(ProductType).count)
    timed("Product.count", db.query(Product).count)
    timed("Model.count", db.query(Model).count)
    timed("ModelScore.count", db.query(ModelScore).count)
    timed("PriceHistory.count", db.query(PriceHistory).count)
    timed("BenefitHistory.count", db.query(BenefitHistory).count)
    timed("Attribute.count", db.query(Attribute).count)
    timed("AttributeValue.count", db.query(AttributeValue).count)


def profile_component_service(db):
    """Замеряет время работы ComponentService."""
    print("\n=== ComponentService ===")
    service = ComponentService(db)

    for ctype in ComponentType:
        timed(f"get_models_by_type({ctype.value})",
              service.get_models_by_type, ctype)
        timed(f"get_products_by_type({ctype.value})",
              service.get_products_by_type, ctype)

    timed("get_cpu_components", service.get_cpu_components)
    timed("get_gpu_components", service.get_gpu_components)
    timed("get_mb_components", service.get_mb_components)
    timed("get_case_components", service.get_case_components)
    timed("get_ram_components", service.get_ram_components)
    timed("get_psu_components", service.get_psu_components)
    timed("get_storage_components", service.get_storage_components)
    timed("get_cooler_components", service.get_cooler_components)

    timed("get_all_components_with_products(CPU)",
          service.get_all_components_with_products, ComponentType.CPU)
    timed("get_all_components_with_products(GPU)",
          service.get_all_components_with_products, ComponentType.GPU)
    timed("get_all_components_with_products(MOTHERBOARD)",
          service.get_all_components_with_products, ComponentType.MOTHERBOARD)


def profile_dashboard_utils(db):
    """Замеряет время утилит дашборда."""
    print("\n=== Dashboard utils ===")
    products = db.query(Product).limit(100).all()
    for p in products[:5]:
        timed(f"get_last_price({p.id})", get_last_price, db, p.id)
    models = db.query(Model).limit(5).all()
    for m in models[:5]:
        timed(f"get_last_score({m.id})", get_last_score, db, m.id)


def profile_build_assistant(db):
    """Замеряет время инициализации BuildAssistant."""
    print("\n=== BuildAssistant ===")
    from dnsight.assistants.build_assistant import BuildAssistant
    service = ComponentService(db)

    timed("BuildAssistant init",
          BuildAssistant, db, service)

    assistant = BuildAssistant(db, service)
    timed("assistant.start_build()", assistant.start_build)

    cpu_product = db.query(Product).join(Product.model).join(Model.product_type).filter(
        ProductType.name == "CPU"
    ).first()
    if cpu_product:
        timed(f"select_component(CPU, {cpu_product.id})",
              assistant.select_component, ComponentType.CPU, cpu_product.id)

    timed("get_available_options(CPU)",
          assistant.get_available_options, ComponentType.CPU)
    timed("get_current_step_options()", assistant.get_current_step_options)
    timed("get_build_summary()", assistant.get_build_summary)


def main():
    print("=" * 60)
    print("Профилирование производительности дашборда DNSight")
    print("=" * 60)

    init_db()
    db = SessionLocal()

    try:
        profile_database_queries(db)
        profile_component_service(db)
        profile_dashboard_utils(db)
        profile_build_assistant(db)
    finally:
        db.close()

    print("\n" + "=" * 60)
    print("Профилирование завершено")
    print("=" * 60)


if __name__ == "__main__":
    main()