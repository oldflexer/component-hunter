import time
from datetime import UTC, datetime

from ..calculators.benefit import update_benefit_for_product
from ..config.settings import PSU_POWER_DEFAULT_TARGET
from ..core.database import get_db
from ..core.logging import get_logger
from ..core.models import AttributeValue, Model, ModelScore, Product, ProductType
from ..workers.saver import (
    calculate_case_score,
    calculate_cooler_score,
    calculate_motherboard_score,
    calculate_psu_score,
    calculate_ram_score,
    calculate_storage_score,
)

logger = get_logger("recalc", "logs/recalc.log", mode="a")


def recalculate_scores(db) -> None:
    """Пересчитать скоры для всех моделей компонентов.

    Пересчитывает скоры для Motherboard, RAM, PSU, Storage, Case, Cooler
    на основе их характеристик и обновляет Benefit для всех продуктов.
    """
    try:
        type_functions = [
            ("Motherboard", calculate_motherboard_score),
            ("RAM", calculate_ram_score),
            ("PSU", calculate_psu_score),
            ("Storage", calculate_storage_score),
            ("Case", calculate_case_score),
            ("Cooler", calculate_cooler_score),
        ]
        total_types = len(type_functions)
        start_time = time.time()
        total_models_processed = 0
        total_models = 0

        # Предварительный подсчёт общего количества моделей для прогресса
        for type_name, _ in type_functions:
            type_obj = db.query(ProductType).filter_by(name=type_name).first()
            if type_obj:
                # Считаем уникальные модели в этом типе
                model_count = db.query(Model).filter_by(type_id=type_obj.id).count()
                total_models += model_count

        logger.info(f"Всего моделей для пересчёта: {total_models}")

        for idx_type, (type_name, calc_func) in enumerate(type_functions, 1):
            logger.info(f"Пересчёт {type_name} ({idx_type}/{total_types})")

            type_obj = db.query(ProductType).filter_by(name=type_name).first()
            if not type_obj:
                logger.warning(f"Тип {type_name} не найден")
                continue

            # Получаем все модели этого типа
            models = db.query(Model).filter_by(type_id=type_obj.id).all()
            if not models:
                logger.info(f"Нет моделей для {type_name}")
                continue

            updated = 0
            for idx_model, model in enumerate(models, 1):
                # Берём первый продукт модели (любой, т.к. характеристики одинаковы для модели)
                product = db.query(Product).filter_by(model_id=model.id).first()
                if not product:
                    continue

                # Получаем характеристики продукта
                attrs = db.query(AttributeValue).filter_by(product_id=product.id).all()
                specs = {av.attribute.name: av.raw_value for av in attrs}

                # Для PSU вычисляем target_watt на основе TDP CPU и GPU
                if type_name == "PSU":
                    # Можно добавить логику получения TDP из БД, пока используем дефолт
                    target_watt = PSU_POWER_DEFAULT_TARGET  # дефолт, можно улучшить
                    score = calc_func(specs, target_watt=target_watt)
                else:
                    score = calc_func(specs)

                if score is None:
                    continue

                # Удаляем старые скоры этого источника
                source = f"dns_{type_name.lower()}_formula"
                db.query(ModelScore).filter_by(
                    model_id=model.id, source=source
                ).delete()
                # Добавляем новый скор
                new_score = ModelScore(
                    model_id=model.id,
                    score=score,
                    source=source,
                    updated_at=datetime.now(UTC),
                )
                db.add(new_score)
                db.flush()  # .flush() чтобы score был виден get_current_score ниже
                updated += 1

                # Пересчитываем Benefit для всех продуктов этой модели
                products_for_model = (
                    db.query(Product).filter_by(model_id=model.id).all()
                )
                for prod_model in products_for_model:
                    update_benefit_for_product(prod_model, db)

            db.commit()
            logger.info(f"Обновлено {updated} скоров для {type_name}")

        logger.info("✅ Пересчёт завершён!")

    except Exception as e:
        logger.exception("Ошибка пересчёта")
        db.rollback()
        raise


if __name__ == "__main__":
    db = get_db()
    try:
        recalculate_scores(db=db)
    finally:
        db.close()
