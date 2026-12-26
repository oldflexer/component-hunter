#!/usr/bin/env python3
"""
Нагрузочное тестирование (Эпик 11.5).

Генерирует 10 000+ тестовых товаров и замеряет время
выполнения ключевых запросов к БД и сервисам.
"""

import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from random import choice, randint, uniform

sys.path.insert(0, str(Path(__file__).parent.parent))

from dnsight.core.database import SessionLocal, init_db
from dnsight.core.models import (
    ProductType, Product, Model, ModelScore,
    PriceHistory, BenefitHistory, Attribute, AttributeValue,
)
from dnsight.services.component_service import ComponentService
from dnsight.services.compatibility import CompatibilityService
from dnsight.config.settings import ComponentType
from dnsight.core.metrics import get_last_price, get_last_score, get_last_benefit

TARGET_PRODUCTS = 10_000
TARGET_MODELS = 500


def timed(name, func, *args, **kwargs):
    """Замеряет время выполнения функции и выводит результат."""
    start = time.perf_counter()
    result = func(*args, **kwargs)
    elapsed = time.perf_counter() - start
    print(f"  {name}: {elapsed:.3f}s")
    return result, elapsed


def generate_test_data(db):
    """Генерирует тестовые данные для нагрузочного тестирования."""
    print(f"\n=== Генерация тестовых данных ({TARGET_PRODUCTS} товаров) ===")

    existing = db.query(Product).count()
    if existing >= TARGET_PRODUCTS:
        print(f"  Уже есть {existing} товаров, пропускаем генерацию")
        return

    type_names = ["CPU", "GPU", "Motherboard", "RAM", "PSU", "Storage", "Case", "Cooler"]
    types = {}
    for name in type_names:
        pt = db.query(ProductType).filter(ProductType.name == name).first()
        if not pt:
            pt = ProductType(name=name)
            db.add(pt)
            db.flush()
        types[name] = pt

    existing_models = db.query(Model).count()
    models_needed = TARGET_MODELS - existing_models
    if models_needed > 0:
        print(f"  Создаём {models_needed} моделей...")
        for i in range(models_needed):
            ptype = choice(list(types.values()))
            model = Model(
                product_type_id=ptype.id,
                name=f"Test Model {i} {ptype.name}",
                socket=f"LGA{randint(1100, 1700)}" if ptype.name == "CPU" else None,
                form_factor="ATX" if ptype.name in ("Motherboard", "Case") else None,
                ddr_type="DDR5" if ptype.name == "Motherboard" else None,
                pcie_version="4.0" if ptype.name in ("Motherboard", "GPU") else None,
                max_memory_gb=128 if ptype.name == "Motherboard" else None,
            )
            db.add(model)
            db.flush()

            score = ModelScore(
                model_id=model.id,
                score=uniform(1000, 50000),
                source="test",
            )
            db.add(score)

    db.commit()

    existing_products = db.query(Product).count()
    products_needed = TARGET_PRODUCTS - existing_products
    if products_needed > 0:
        print(f"  Создаём {products_needed} товаров...")
        all_models = db.query(Model).all()
        for i in range(products_needed):
            model = choice(all_models)
            product = Product(
                type_id=model.type_id,
                model_id=model.id,
                name=f"Test Product {i} {model.name}",
                url=f"https://example.com/product/{i}",
                image_url=f"https://example.com/img/{i}.jpg",
                is_active=choice([True, True, True, False]),
                updated_at=datetime.now(UTC) - timedelta(days=randint(0, 60)),
            )
            db.add(product)
            db.flush()

            for j in range(randint(1, 5)):
                price_history = PriceHistory(
                    product_id=product.id,
                    price=uniform(1000, 100000),
                    timestamp=datetime.now(UTC) - timedelta(days=randint(0, 60)),
                )
                db.add(price_history)

            benefit_history = BenefitHistory(
                product_id=product.id,
                benefit=uniform(0.01, 10.0),
                timestamp=datetime.now(UTC) - timedelta(days=randint(0, 60)),
            )
            db.add(benefit_history)

            if (i + 1) % 1000 == 0:
                db.commit()
                print(f"    Создано {i + 1}/{products_needed} товаров...")

    db.commit()
    total = db.query(Product).count()
    print(f"  Всего товаров в БД: {total}")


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


def profile_compatibility_service(db):
    """Замеряет время работы CompatibilityService."""
    print("\n=== CompatibilityService ===")
    service = CompatibilityService(db)

    cpu = db.query(Product).join(Product.model).join(Model.product_type).filter(
        ProductType.name == "CPU"
    ).first()
    cpu_product = cpu
    gpu = db.query(Product).join(Product.model).join(Model.product_type).filter(
        ProductType.name == "GPU"
    ).first()
    mb = db.query(Product).join(Product.model).join(Model.product_type).filter(
        ProductType.name == "Motherboard"
    ).first()
    ram = db.query(Product).join(Product.model).join(Model.product_type).filter(
        ProductType.name == "RAM"
    ).first()
    psu = db.query(Product).join(Product.model).join(Model.product_type).filter(
        ProductType.name == "PSU"
    ).first()
    case = db.query(Product).join(Product.model).join(Model.product_type).filter(
        ProductType.name == "Case"
    ).first()
    cooler = db.query(Product).join(Product.model).join(Model.product_type).filter(
        ProductType.name == "Cooler"
    ).first()
    storage = db.query(Product).join(Product.model).join(Model.product_type).filter(
        ProductType.name == "Storage"
    ).first()

    build = {
        "CPU": cpu,
        "GPU": gpu,
        "Motherboard": mb,
        "RAM": ram,
        "PSU": psu,
        "Case": case,
        "Cooler": cooler,
        "Storage": storage,
    }

    build_components = [c for c in build.values() if c is not None]

    timed("check_against_build (полная сборка)",
          service.check_against_build, cpu_product, build_components)
    cpu_candidates = db.query(Product).join(Product.model).join(Model.product_type).filter(
        ProductType.name == "CPU"
    ).all()

    timed("get_compatible_options (CPU)",
          service.get_compatible_options, ComponentType.CPU, build_components, cpu_candidates)


def main():
    print("=" * 60)
    print("Нагрузочное тестирование DNSight (Эпик 11.5)")
    print("=" * 60)

    init_db()
    db = SessionLocal()

    try:
        generate_test_data(db)
        profile_database_queries(db)
        profile_component_service(db)
        profile_dashboard_utils(db)
        profile_compatibility_service(db)
    finally:
        db.close()

    print("\n" + "=" * 60)
    print("Нагрузочное тестирование завершено")
    print("=" * 60)


if __name__ == "__main__":
    main()