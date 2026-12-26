import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

import pandas as pd
import streamlit as st
from sqlalchemy import func
from sqlalchemy.orm import Session

from dashboard.utils import safe_image
from dnsight.config.settings import (
    GPU_TARGET_MULTIPLIER,
    INF_REPLACEMENT,
    TDP_PHASE_RATIO,
)
from dnsight.core.database import log_change
from dnsight.core.models import PriceHistory, Product, SavedBuild
from dnsight.services.component_service import ComponentService


def get_all_last_prices(db: Session, product_ids: list[int]) -> dict[int, float]:
    """Загружает последние цены для списка продуктов одним запросом (избегаем N+1)."""
    if not product_ids:
        return {}
    subquery = (
        db.query(
            PriceHistory.product_id, func.max(PriceHistory.timestamp).label("max_ts")
        )
        .filter(PriceHistory.product_id.in_(product_ids))
        .group_by(PriceHistory.product_id)
        .subquery()
    )
    results = (
        db.query(PriceHistory.product_id, PriceHistory.price)
        .join(
            subquery,
            (PriceHistory.product_id == subquery.c.product_id)
            & (PriceHistory.timestamp == subquery.c.max_ts),
        )
        .all()
    )
    return {pid: price for pid, price in results}


def get_cpu_data(db: Session) -> list[dict]:
    service = ComponentService(db)
    cpus = service.get_cpu_components()
    product_ids = [cpu._product.id for cpu in cpus if cpu._product]
    price_map = get_all_last_prices(db, product_ids)
    return [
        {
            "name": cpu.name,
            "score": cpu.get_score(),
            "benefit": cpu.get_benefit(),
            "price": price_map.get(cpu._product.id, 0) if cpu._product else 0,
            "socket": cpu.get_socket(),
            "tdp": cpu.get_tdp() if hasattr(cpu, "get_tdp") else 0,
            "image_url": cpu._product.image_url if cpu._product else None,
        }
        for cpu in cpus
        if cpu.get_score() is not None
    ]


def get_gpu_data(db: Session) -> list[dict]:
    service = ComponentService(db)
    gpus = service.get_gpu_components()
    product_ids = [gpu._product.id for gpu in gpus if gpu._product]
    price_map = get_all_last_prices(db, product_ids)
    return [
        {
            "name": gpu.name,
            "score": gpu.get_score(),
            "benefit": gpu.get_benefit(),
            "price": price_map.get(gpu._product.id, 0) if gpu._product else 0,
            "power": gpu.get_power() if hasattr(gpu, "get_power") else 0,
            "gpu_length": gpu.get_length() if hasattr(gpu, "get_length") else 0,
            "image_url": gpu._product.image_url if gpu._product else None,
        }
        for gpu in gpus
        if gpu.get_score() is not None
    ]


def get_mb_data(db: Session) -> list[dict]:
    service = ComponentService(db)
    mbs = service.get_mb_components()
    # Пакетная загрузка изображений и цен (избегаем N+1)
    mb_product_ids = [mb.product_id for mb in mbs if mb.product_id]
    mb_image_map = {}
    price_map = {}
    if mb_product_ids:
        mb_products = db.query(Product).filter(Product.id.in_(mb_product_ids)).all()
        mb_image_map = {p.id: p.image_url for p in mb_products}
        price_map = get_all_last_prices(db, mb_product_ids)
    return [
        {
            "name": mb.name,
            "benefit": mb.get_benefit(),
            "socket": mb.get_socket(),
            "price": price_map.get(mb.product_id, 0) if mb.product_id else 0,
            "phase": mb.get_phase() if hasattr(mb, "get_phase") else 0,
            "score": mb.get_score() or 0,
            "image_url": mb_image_map.get(mb.product_id) if mb.product_id else None,
        }
        for mb in mbs
    ]


def get_ram_data(db: Session) -> list[dict]:
    service = ComponentService(db)
    rams = service.get_ram_components()
    product_ids = [ram._product.id for ram in rams if ram._product]
    price_map = get_all_last_prices(db, product_ids)
    return [
        {
            "name": ram.name,
            "score": ram.get_score(),
            "benefit": ram.get_benefit(),
            "price": price_map.get(ram._product.id, 0) if ram._product else 0,
            "image_url": ram._product.image_url if ram._product else None,
        }
        for ram in rams
        if ram.get_score() is not None
    ]


def get_case_data(db: Session) -> list[dict]:
    service = ComponentService(db)
    cases = service.get_case_components()
    # Пакетная загрузка изображений и цен (избегаем N+1)
    case_product_ids = [case.product_id for case in cases if case.product_id]
    case_image_map = {}
    price_map = {}
    if case_product_ids:
        case_products = db.query(Product).filter(Product.id.in_(case_product_ids)).all()
        case_image_map = {p.id: p.image_url for p in case_products}
        price_map = get_all_last_prices(db, case_product_ids)
    return [
        {
            "name": case.name,
            "score": case.get_score(),
            "benefit": case.get_benefit(),
            "price": price_map.get(case.product_id, 0) if case.product_id else 0,
            "gpu_length_max": case.get_gpu_length_max(),
            "cooler_height_max": case.get_cooler_height_max(),
            "image_url": case_image_map.get(case.product_id)
            if case.product_id
            else None,
        }
        for case in cases
    ]


def get_cooler_data(db: Session) -> list[dict]:
    service = ComponentService(db)
    coolers = service.get_cooler_components()
    # Пакетная загрузка изображений и цен (избегаем N+1)
    cooler_product_ids = [cooler.product_id for cooler in coolers if cooler.product_id]
    cooler_image_map = {}
    price_map = {}
    if cooler_product_ids:
        cooler_products = (
            db.query(Product).filter(Product.id.in_(cooler_product_ids)).all()
        )
        cooler_image_map = {p.id: p.image_url for p in cooler_products}
        price_map = get_all_last_prices(db, cooler_product_ids)
    return [
        {
            "name": cooler.name,
            "score": cooler.get_score(),
            "benefit": cooler.get_benefit(),
            "price": price_map.get(cooler.product_id, 0) if cooler.product_id else 0,
            "tdp": cooler.get_tdp(),
            "image_url": cooler_image_map.get(cooler.product_id)
            if cooler.product_id
            else None,
        }
        for cooler in coolers
    ]


def get_psu_data(db: Session) -> list[dict]:
    service = ComponentService(db)
    psus = service.get_psu_components()
    product_ids = [psu._product.id for psu in psus if psu._product]
    price_map = get_all_last_prices(db, product_ids)
    return [
        {
            "name": psu.name,
            "score": psu.get_score(),
            "benefit": psu.get_benefit(),
            "price": price_map.get(psu._product.id, 0) if psu._product else 0,
            "power": psu.get_power(),
            "image_url": psu._product.image_url if psu._product else None,
        }
        for psu in psus
    ]


def get_storage_data(db: Session) -> list[dict]:
    service = ComponentService(db)
    storages = service.get_storage_components()
    product_ids = [storage._product.id for storage in storages if storage._product]
    price_map = get_all_last_prices(db, product_ids)
    return [
        {
            "name": storage.name,
            "score": storage.get_score(),
            "benefit": storage.get_benefit(),
            "price": price_map.get(storage._product.id, 0) if storage._product else 0,
            "image_url": storage._product.image_url if storage._product else None,
        }
        for storage in storages
    ]


def calculate_combined_gpu(
    cpu_benefit, gpu_benefit, cpu_delta, gpu_delta, cpu_score, gpu_score
):
    if cpu_score is None or gpu_score is None:
        return 0.0
    target = cpu_score * GPU_TARGET_MULTIPLIER
    diff = abs(target - gpu_score)
    optimal = 1.0 / diff if diff != 0 else float("inf")
    combined = cpu_benefit * gpu_benefit * cpu_delta * gpu_delta * optimal
    return combined if combined != float("inf") else INF_REPLACEMENT


def calculate_combined_mb(cpu_benefit, mb_benefit, cpu_tdp, mb_phase):
    if cpu_tdp == 0 or mb_phase == 0:
        return 0.0
    diff = abs(cpu_tdp / TDP_PHASE_RATIO - mb_phase)
    power = (1.0 / diff) ** 0.5 if diff != 0 else INF_REPLACEMENT
    combined = (cpu_benefit * mb_benefit * power) ** 0.5
    return combined


def render_cpu_gpu_tab(cpu_data, gpu_data):
    st.header("Подбор CPU + GPU")
    st.markdown(
        "Для каждого процессора показаны три лучшие видеокарты по комбинированной оценке."
    )
    if not cpu_data or not gpu_data:
        st.warning("Нет данных о CPU или GPU")
        return

    col1, col2 = st.columns(2)
    with col1:
        min_score = st.number_input(
            "Минимальная сумма баллов CPU+GPU",
            min_value=0,
            value=0,
            step=1000,
            key="min_score_gpu",
        )
    with col2:
        max_price = st.number_input(
            "Максимальная стоимость (₽)",
            min_value=0,
            value=500_000,
            step=10000,
            key="max_price_gpu",
        )

    all_pairs = []
    for cpu in cpu_data:
        if not cpu["price"]:
            continue
        cpu_score = cpu["score"]
        if cpu_score is None:
            continue
        cpu_benefit = cpu["benefit"]
        for gpu in gpu_data:
            if not gpu["price"]:
                continue
            gpu_score = gpu["score"]
            if gpu_score is None:
                continue
            total_score = cpu_score + gpu_score
            total_price = cpu["price"] + gpu["price"]
            if total_score < min_score or total_price > max_price:
                continue
            combined = calculate_combined_gpu(
                cpu_benefit, gpu["benefit"], 1.0, 1.0, cpu_score, gpu_score
            )
            all_pairs.append(
                {
                    "CPU": cpu["name"],
                    "GPU": gpu["name"],
                    "Сумма баллов": total_score,
                    "Стоимость (₽)": total_price,
                    "Combined": combined,
                }
            )

    if not all_pairs:
        st.warning("Нет пар, удовлетворяющих условиям.")
        return

    cpu_groups = {}
    for pair in all_pairs:
        cpu_name = pair["CPU"]
        cpu_groups.setdefault(cpu_name, []).append(pair)
    top_pairs = []
    for cpu_name, pairs in cpu_groups.items():
        sorted_pairs = sorted(pairs, key=lambda x: x["Combined"], reverse=True)
        top_pairs.extend(sorted_pairs[:3])

    df = pd.DataFrame(top_pairs)
    st.subheader(f"Топ-3 видеокарты для каждого процессора (всего {len(df)} записей)")
    st.dataframe(
        df[["CPU", "GPU", "Сумма баллов", "Стоимость (₽)", "Combined"]], width="stretch"
    )


def render_cpu_mb_tab(cpu_data, mb_data):
    st.header("Подбор CPU + Motherboard")
    st.markdown("Для каждого процессора показаны три самые выгодные материнские платы.")
    if not cpu_data or not mb_data:
        st.warning("Нет данных о CPU или MB")
        return

    # Фильтры (аналогично CPU+GPU)
    col1, col2 = st.columns(2)
    with col1:
        min_score = st.number_input(
            "Минимальная сумма баллов CPU+MB",
            min_value=0,
            value=0,
            step=1000,
            key="min_score_mb",
        )
    with col2:
        max_price = st.number_input(
            "Максимальная стоимость (₽)",
            min_value=0,
            value=500_000,
            step=10000,
            key="max_price_mb",
        )

    mb_by_socket = {}
    for mb in mb_data:
        socket = mb["socket"]
        if socket:
            mb_by_socket.setdefault(socket, []).append(mb)

    all_pairs = []
    for cpu in cpu_data:
        cpu_socket = cpu["socket"]
        if not cpu_socket or cpu_socket not in mb_by_socket:
            continue
        cpu_score = cpu["score"] or 0
        cpu_price = cpu["price"] or 0
        for mb in mb_by_socket[cpu_socket]:
            mb_score = mb["score"] or 0
            mb_price = mb["price"] or 0
            total_score = cpu_score + mb_score
            total_price = cpu_price + mb_price
            # Фильтрация
            if total_score < min_score or total_price > max_price:
                continue
            combined = calculate_combined_mb(
                cpu["benefit"], mb["benefit"], cpu["tdp"], mb["phase"]
            )
            all_pairs.append(
                {
                    "CPU": cpu["name"],
                    "Motherboard": mb["name"],
                    "Сумма баллов": total_score,
                    "Стоимость (₽)": total_price,
                    "Combined": combined,
                }
            )

    if not all_pairs:
        st.warning("Нет пар, удовлетворяющих условиям.")
        return

    # Группировка по CPU и выбор топ-3 MB
    cpu_groups = {}
    for pair in all_pairs:
        cpu_name = pair["CPU"]
        cpu_groups.setdefault(cpu_name, []).append(pair)
    top_pairs = []
    for cpu_name, pairs in cpu_groups.items():
        sorted_pairs = sorted(pairs, key=lambda x: x["Combined"], reverse=True)
        top_pairs.extend(sorted_pairs[:3])

    df = pd.DataFrame(top_pairs)
    st.subheader(
        f"Топ-3 материнские платы для каждого процессора (всего {len(df)} записей)"
    )
    st.dataframe(
        df[["CPU", "Motherboard", "Сумма баллов", "Стоимость (₽)", "Combined"]],
        width="stretch",
    )


def _filter_by_budget(components, max_price):
    return sorted(
        [c for c in components if c.get("price") and 0 < c["price"] <= max_price],
        key=lambda x: x.get("benefit", 0) or 0,
        reverse=True,
    )


def _socket_match(cpu_socket, mb_socket):
    return bool(cpu_socket and mb_socket and cpu_socket == mb_socket)


def select_builds_by_budget(
    cpu_data,
    gpu_data,
    mb_data,
    ram_data,
    case_data,
    cooler_data,
    psu_data,
    storage_data,
    budget,
    num_variants=3,
    optimization_criterion="benefit",
):
    if budget <= 0:
        return []

    cpus = _filter_by_budget(cpu_data, budget)
    gpus = _filter_by_budget(gpu_data, budget)
    mbs = _filter_by_budget(mb_data, budget)
    rams = _filter_by_budget(ram_data, budget)
    cases = _filter_by_budget(case_data, budget)
    coolers = _filter_by_budget(cooler_data, budget)
    psus = _filter_by_budget(psu_data, budget)
    storages = _filter_by_budget(storage_data, budget)

    if (
        not cpus
        or not mbs
        or not gpus
        or not rams
        or not cases
        or not coolers
        or not psus
        or not storages
    ):
        return []

    variants = []
    used_combos = set()

    for cpu in cpus[:10]:
        cpu_price = cpu["price"] or 0
        if cpu_price >= budget:
            continue

        cpu_socket = cpu.get("socket")
        compatible_mbs = [
            mb for mb in mbs if _socket_match(cpu_socket, mb.get("socket"))
        ]
        if not compatible_mbs:
            continue

        for mb in compatible_mbs[:5]:
            mb_price = mb["price"] or 0
            subtotal = cpu_price + mb_price
            if subtotal >= budget:
                continue

            remaining = budget - subtotal

            gpu = _select_best_by_criterion(
                gpus,
                remaining,
                {cpu["name"], mb["name"]},
                criterion=optimization_criterion,
            )
            if not gpu:
                continue
            remaining -= gpu["price"] or 0

            ram = _select_best_by_criterion(
                rams,
                remaining,
                {cpu["name"], mb["name"], gpu["name"]},
                criterion=optimization_criterion,
            )
            if not ram:
                continue
            remaining -= ram["price"] or 0

            case = _select_best_by_criterion(
                cases,
                remaining,
                {cpu["name"], mb["name"], gpu["name"], ram["name"]},
                criterion=optimization_criterion,
            )
            if not case:
                continue
            gpu_length = gpu.get("gpu_length") or 0
            case_gpu_max = case.get("gpu_length_max") or 0
            if gpu_length and case_gpu_max and gpu_length > case_gpu_max:
                alt_cases = [
                    c
                    for c in cases
                    if c["name"] != case["name"]
                    and c.get("price")
                    and 0 < c["price"] <= remaining
                ]
                alt_case = None
                for c in sorted(
                    alt_cases, key=lambda x: x.get("benefit", 0) or 0, reverse=True
                ):
                    c_gpu_max = c.get("gpu_length_max") or 0
                    if not gpu_length or not c_gpu_max or gpu_length <= c_gpu_max:
                        alt_case = c
                        break
                if not alt_case:
                    continue
                case = alt_case
            remaining -= case["price"] or 0

            cooler = _select_best_by_criterion(
                coolers,
                remaining,
                {cpu["name"], mb["name"], gpu["name"], ram["name"], case["name"]},
                criterion=optimization_criterion,
            )
            if not cooler:
                continue
            remaining -= cooler["price"] or 0

            psu = _select_best_by_criterion(
                psus,
                remaining,
                {
                    cpu["name"],
                    mb["name"],
                    gpu["name"],
                    ram["name"],
                    case["name"],
                    cooler["name"],
                },
                criterion=optimization_criterion,
            )
            if not psu:
                continue
            cpu_tdp = cpu.get("tdp") or 0
            gpu_power = gpu.get("power") or 0
            required_psu = (
                int((cpu_tdp + gpu_power) * 1.5) if (cpu_tdp or gpu_power) else 0
            )
            psu_power = psu.get("power") or 0
            if required_psu and psu_power and psu_power < required_psu:
                alt_psus = [
                    p
                    for p in psus
                    if p["name"] != psu["name"]
                    and p.get("price")
                    and 0 < p["price"] <= remaining
                ]
                alt_psu = None
                for p in sorted(
                    alt_psus, key=lambda x: x.get("benefit", 0) or 0, reverse=True
                ):
                    p_power = p.get("power") or 0
                    if not required_psu or p_power >= required_psu:
                        alt_psu = p
                        break
                if not alt_psu:
                    continue
                psu = alt_psu
            remaining -= psu["price"] or 0

            storage = _select_best_by_criterion(
                storages,
                remaining,
                {
                    cpu["name"],
                    mb["name"],
                    gpu["name"],
                    ram["name"],
                    case["name"],
                    cooler["name"],
                    psu["name"],
                },
                criterion=optimization_criterion,
            )
            if not storage:
                continue
            remaining -= storage["price"] or 0

            total_price = (
                (cpu["price"] or 0)
                + (mb["price"] or 0)
                + (gpu["price"] or 0)
                + (ram["price"] or 0)
                + (case["price"] or 0)
                + (cooler["price"] or 0)
                + (psu["price"] or 0)
                + (storage["price"] or 0)
            )
            total_benefit = sum(
                c.get("benefit", 0) or 0
                for c in [cpu, mb, gpu, ram, case, cooler, psu, storage]
            )
            total_tdp = (cpu.get("tdp") or 0) + (gpu.get("power") or 0)
            recommended_psu_power = int(total_tdp * 1.5) if total_tdp else 0

            combo_key = tuple(
                sorted(
                    c["name"] for c in [cpu, mb, gpu, ram, case, cooler, psu, storage]
                )
            )
            if combo_key in used_combos:
                continue
            used_combos.add(combo_key)

            variants.append(
                {
                    "total_price": total_price,
                    "total_benefit": total_benefit,
                    "total_tdp": total_tdp,
                    "recommended_psu_power": recommended_psu_power,
                    "remaining_budget": budget - total_price,
                    "components": {
                        "CPU": cpu,
                        "Motherboard": mb,
                        "GPU": gpu,
                        "RAM": ram,
                        "Case": case,
                        "Cooler": cooler,
                        "PSU": psu,
                        "Storage": storage,
                    },
                }
            )

            if len(variants) >= num_variants:
                break

        if len(variants) >= num_variants:
            break

    variants.sort(key=lambda v: v["total_benefit"], reverse=True)
    return variants[:num_variants]


def _select_best_by_criterion(
    components, max_price, exclude_names=None, criterion="benefit"
):
    exclude_names = exclude_names or set()
    candidates = [
        c
        for c in components
        if c.get("price")
        and 0 < c["price"] <= max_price
        and c["name"] not in exclude_names
    ]
    if not candidates:
        return None
    if criterion == "performance":
        return max(candidates, key=lambda x: x.get("score", 0) or 0)
    elif criterion == "balanced":
        return max(
            candidates,
            key=lambda x: (
                (x.get("benefit", 0) or 0) * 0.6 + (x.get("score", 0) or 0) / 100 * 0.4
            ),
        )
    else:
        return max(candidates, key=lambda x: x.get("benefit", 0) or 0)


def save_build(db: Session, name: str, variant: dict):
    """Сохраняет сборку в БД."""
    components_serializable = {}
    for comp_type, comp in variant["components"].items():
        components_serializable[comp_type] = {
            "name": comp.get("name", ""),
            "price": comp.get("price", 0),
            "benefit": comp.get("benefit", 0),
            "score": comp.get("score", 0),
            "image_url": comp.get("image_url"),
        }

    existing = db.query(SavedBuild).filter_by(name=name).first()
    if existing:
        existing.total_price = variant["total_price"]
        existing.total_benefit = variant["total_benefit"]
        existing.total_tdp = variant.get("total_tdp", 0)
        existing.recommended_psu_power = variant.get("recommended_psu_power", 0)
        existing.components_json = json.dumps(
            components_serializable, ensure_ascii=False
        )
        existing.updated_at = datetime.now(UTC)
        log_change(
            db,
            table_name="saved_builds",
            record_id=existing.id,
            action="UPDATE",
            new_values={
                "name": name,
                "total_price": variant["total_price"],
                "total_benefit": variant["total_benefit"],
                "total_tdp": variant.get("total_tdp", 0),
                "recommended_psu_power": variant.get("recommended_psu_power", 0),
            },
        )
    else:
        new_build = SavedBuild(
            name=name,
            total_price=variant["total_price"],
            total_benefit=variant["total_benefit"],
            total_tdp=variant.get("total_tdp", 0),
            recommended_psu_power=variant.get("recommended_psu_power", 0),
            components_json=json.dumps(components_serializable, ensure_ascii=False),
        )
        db.add(new_build)
        db.flush()  # Чтобы получить id перед коммитом
        log_change(
            db,
            table_name="saved_builds",
            record_id=new_build.id,
            action="INSERT",
            new_values={
                "name": name,
                "total_price": variant["total_price"],
                "total_benefit": variant["total_benefit"],
                "total_tdp": variant.get("total_tdp", 0),
                "recommended_psu_power": variant.get("recommended_psu_power", 0),
            },
        )
    db.commit()


def load_saved_builds(db: Session):
    """Загружает все сохраненные сборки."""
    return db.query(SavedBuild).order_by(SavedBuild.created_at.desc()).all()


def delete_saved_build(db: Session, build_id: int):
    """Удаляет сохраненную сборку."""
    build = db.query(SavedBuild).filter_by(id=build_id).first()
    if build:
        build_name = build.name
        db.delete(build)
        db.commit()
        log_change(
            db,
            table_name="saved_builds",
            record_id=build_id,
            action="DELETE",
            old_values={"name": build_name},
        )


def get_build_components_from_saved(build: SavedBuild):
    """Возвращает компоненты из сохраненной сборки в формате для ассистента."""
    components = json.loads(build.components_json)
    return components


def render_budget_tab(
    db: Session,
    cpu_data,
    gpu_data,
    mb_data,
    ram_data,
    case_data,
    cooler_data,
    psu_data,
    storage_data,
):
    st.header("Подбор сборки по бюджету")
    st.markdown(
        "Укажите общий бюджет сборки, и система подберет оптимальные варианты "
        "комплектующих во всех категориях с учетом совместимости (сокет CPU→MB, "
        "TDP CPU+GPU → БП, длина GPU → корпус, высота кулера → корпус)."
    )

    col1, col2 = st.columns(2)
    with col1:
        budget = st.number_input(
            "Общий бюджет сборки (₽)",
            min_value=0,
            value=100_000,
            step=10_000,
            key="budget_input",
        )
    with col2:
        num_variants = st.number_input(
            "Количество вариантов",
            min_value=1,
            max_value=10,
            value=3,
            step=1,
            key="num_variants",
        )
        optimization_criterion = st.selectbox(
            "Критерий подбора",
            options=["benefit", "performance", "balanced"],
            format_func=lambda x: {
                "benefit": "Выгода (Benefit)",
                "performance": "Производительность",
                "balanced": "Сбалансировано",
            }[x],
            key="optimization_criterion",
        )

    if st.button("Подобрать сборку", key="budget_select", type="primary"):
        if budget <= 0:
            st.warning("Укажите бюджет больше 0.")
            return

        variants = select_builds_by_budget(
            cpu_data,
            gpu_data,
            mb_data,
            ram_data,
            case_data,
            cooler_data,
            psu_data,
            storage_data,
            budget,
            num_variants,
            optimization_criterion=optimization_criterion,
        )

        if not variants:
            st.warning("Не удалось подобрать сборку в рамках указанного бюджета.")
            return

        st.subheader(f"Найдено {len(variants)} вариантов сборки")
        for i, variant in enumerate(variants, 1):
            with st.expander(
                f"Вариант {i} — стоимость {variant['total_price']:,.0f} ₽, "
                f"Benefit {variant['total_benefit']:.2f}, "
                f"TDP {variant['total_tdp']} Вт, "
                f"реком. БП {variant['recommended_psu_power']} Вт, "
                f"остаток {variant['remaining_budget']:,.0f} ₽"
            ):
                col1, col2 = st.columns(2)
                with col1:
                    st.write("**Комплектующие:**")
                    for comp_type, comp in variant["components"].items():
                        price = comp.get("price") or 0
                        benefit = comp.get("benefit", 0) or 0
                        img_col, txt_col = st.columns([1, 5])
                        with img_col:
                            safe_image(
                                comp.get("image_url"),
                                width=60,
                                caption=comp.get("name", ""),
                            )
                        with txt_col:
                            st.write(
                                f"• **{comp_type}:** {comp['name']} — {price:,.0f} ₽ "
                                f"(Benefit {benefit:.2f})"
                            )
                with col2:
                    st.write("**Итоги сборки:**")
                    st.metric("Суммарная стоимость", f"{variant['total_price']:,.0f} ₽")
                    st.metric("Суммарный TDP", f"{variant['total_tdp']} Вт")
                    st.metric(
                        "Реком. мощность БП", f"{variant['recommended_psu_power']} Вт"
                    )
                    st.metric("Суммарный Benefit", f"{variant['total_benefit']:.2f}")
                    st.metric(
                        "Остаток бюджета", f"{variant['remaining_budget']:,.0f} ₽"
                    )

                if st.button(
                    "Редактировать в ассистенте",
                    key=f"edit_build_{i}",
                    use_container_width=True,
                ):
                    st.session_state["build_from_budget"] = variant["components"]
                    st.session_state["selected_page"] = "Ассистент сборки"
                    st.rerun()

                if st.button(
                    "Сохранить сборку",
                    key=f"save_build_{i}",
                    use_container_width=True,
                ):
                    default_name = f"Сборка {i} ({variant['total_price']:,.0f} ₽)"
                    save_name = st.text_input(
                        "Название сборки",
                        value=default_name,
                        key=f"save_name_{i}",
                    )
                    if st.button("Подтвердить сохранение", key=f"confirm_save_{i}"):
                        save_build(db, save_name, variant)
                        st.success(f"Сборка '{save_name}' сохранена!")
                        st.rerun()


def render_build_comparison_tab(db: Session):
    """Вкладка сравнения сохранённых сборок side-by-side."""
    st.header("Сравнение сборок")
    st.markdown(
        "Выберите 2–3 сохранённые сборки для сравнения по цене, TDP, Benefit и комплектующим."
    )

    builds = load_saved_builds(db)

    if not builds:
        st.info(
            "Нет сохраненных сборок. Подберите сборку во вкладке «Подбор по бюджету» и сохраните её."
        )
        return

    if len(builds) < 2:
        st.info(
            "Для сравнения нужно минимум 2 сохранённые сборки. Сейчас сохранена только 1."
        )
        return

    build_options = {f"{b.name} ({b.total_price:,.0f} ₽)": b for b in builds}

    col1, col2, col3 = st.columns(3)
    with col1:
        build1_name = st.selectbox(
            "Сборка 1", options=list(build_options.keys()), key="cmp_build_1"
        )
    with col2:
        build2_name = st.selectbox(
            "Сборка 2", options=list(build_options.keys()), key="cmp_build_2"
        )
    with col3:
        build3_name = st.selectbox(
            "Сборка 3 (опционально)",
            options=["—"] + list(build_options.keys()),
            key="cmp_build_3",
        )

    selected_builds = []
    if build1_name:
        selected_builds.append(build_options[build1_name])
    if build2_name and build2_name != build1_name:
        selected_builds.append(build_options[build2_name])
    if build3_name and build3_name != "—" and build3_name not in [build1_name, build2_name]:
        selected_builds.append(build_options[build3_name])

    if len(selected_builds) < 2:
        st.warning("Выберите минимум 2 разные сборки для сравнения.")
        return

    # Таблица сравнения общих характеристик
    st.subheader("Общие характеристики")
    comparison_rows = []
    for b in selected_builds:
        components = json.loads(b.components_json)
        comparison_rows.append(
            {
                "Название": b.name,
                "Стоимость (₽)": f"{b.total_price:,.0f}",
                "Benefit": f"{b.total_benefit:.2f}",
                "TDP (Вт)": b.total_tdp,
                "Реком. БП (Вт)": b.recommended_psu_power,
                "Создана": b.created_at.strftime("%d.%m.%Y %H:%M")
                if b.created_at
                else "—",
            }
        )

    df_compare = pd.DataFrame(comparison_rows)
    st.dataframe(df_compare, width="stretch", hide_index=True)

    # Сравнение по компонентам
    st.subheader("Сравнение по компонентам")
    comp_types = ["CPU", "Motherboard", "GPU", "RAM", "Case", "Cooler", "PSU", "Storage"]

    for comp_type in comp_types:
        comp_data = []
        for b in selected_builds:
            components = json.loads(b.components_json)
            comp = components.get(comp_type, {})
            comp_data.append(
                {
                    "Сборка": b.name,
                    comp_type: comp.get("name", "—"),
                    "Цена (₽)": f"{comp.get('price', 0):,.0f}",
                    "Benefit": f"{comp.get('benefit', 0):.2f}",
                }
            )
        df_comp = pd.DataFrame(comp_data)
        st.dataframe(df_comp, width="stretch", hide_index=True)
        st.markdown("---")


def render(db: Session):
    st.markdown(
        "<h2><i class='fas fa-circle-check'></i> ПК-подбор</h2>", unsafe_allow_html=True
    )

    # Загружаем данные параллельно — каждый поток создаёт свою сессию (Session не потобезопасен)
    from dnsight.core.database import SessionLocal

    def _load_cpu():
        d = SessionLocal()
        try:
            return get_cpu_data(d)
        finally:
            d.close()

    def _load_gpu():
        d = SessionLocal()
        try:
            return get_gpu_data(d)
        finally:
            d.close()

    def _load_mb():
        d = SessionLocal()
        try:
            return get_mb_data(d)
        finally:
            d.close()

    def _load_ram():
        d = SessionLocal()
        try:
            return get_ram_data(d)
        finally:
            d.close()

    def _load_case():
        d = SessionLocal()
        try:
            return get_case_data(d)
        finally:
            d.close()

    def _load_cooler():
        d = SessionLocal()
        try:
            return get_cooler_data(d)
        finally:
            d.close()

    def _load_psu():
        d = SessionLocal()
        try:
            return get_psu_data(d)
        finally:
            d.close()

    def _load_storage():
        d = SessionLocal()
        try:
            return get_storage_data(d)
        finally:
            d.close()

    with ThreadPoolExecutor() as executor:
        future_cpu = executor.submit(_load_cpu)
        future_gpu = executor.submit(_load_gpu)
        future_mb = executor.submit(_load_mb)
        future_ram = executor.submit(_load_ram)
        future_case = executor.submit(_load_case)
        future_cooler = executor.submit(_load_cooler)
        future_psu = executor.submit(_load_psu)
        future_storage = executor.submit(_load_storage)
        cpu_data = future_cpu.result()
        gpu_data = future_gpu.result()
        mb_data = future_mb.result()
        ram_data = future_ram.result()
        case_data = future_case.result()
        cooler_data = future_cooler.result()
        psu_data = future_psu.result()
        storage_data = future_storage.result()

    tabs = st.tabs(
        ["CPU+GPU", "CPU+MB", "Подбор по бюджету", "Сохранённые сборки", "Сравнение сборок"]
    )
    with tabs[0]:
        render_cpu_gpu_tab(cpu_data, gpu_data)
    with tabs[1]:
        render_cpu_mb_tab(cpu_data, mb_data)
    with tabs[2]:
        render_budget_tab(
            db,
            cpu_data,
            gpu_data,
            mb_data,
            ram_data,
            case_data,
            cooler_data,
            psu_data,
            storage_data,
        )
    with tabs[3]:
        render_saved_builds_tab(db)
    with tabs[4]:
        render_build_comparison_tab(db)


def render_saved_builds_tab(db: Session):
    """Вкладка с сохраненными сборками."""
    st.header("Сохранённые сборки")
    builds = load_saved_builds(db)

    if not builds:
        st.info(
            "Нет сохраненных сборок. Подберите сборку во вкладке «Подбор по бюджету» и сохраните её."
        )
        return

    for build in builds:
        with st.expander(
            f"{build.name} — {build.total_price:,.0f} ₽, "
            f"Benefit {build.total_benefit:.2f}, "
            f"TDP {build.total_tdp} Вт, "
            f"создана {build.created_at.strftime('%d.%m.%Y %H:%M') if build.created_at else '—'}"
        ):
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Стоимость", f"{build.total_price:,.0f} ₽")
                st.metric("Benefit", f"{build.total_benefit:.2f}")
            with col2:
                st.metric("TDP", f"{build.total_tdp} Вт")
                st.metric("Реком. БП", f"{build.recommended_psu_power} Вт")
            with col3:
                if st.button(
                    "Редактировать в ассистенте",
                    key=f"edit_saved_{build.id}",
                    use_container_width=True,
                ):
                    components = get_build_components_from_saved(build)
                    st.session_state["build_from_budget"] = components
                    st.session_state["selected_page"] = "Ассистент сборки"
                    st.rerun()
                if st.button(
                    "Удалить",
                    key=f"delete_saved_{build.id}",
                    use_container_width=True,
                ):
                    delete_saved_build(db, build.id)
                    st.success("Сборка удалена")
                    st.rerun()

            st.write("**Комплектующие:**")
            components = json.loads(build.components_json)
            for comp_type, comp in components.items():
                img_col, txt_col = st.columns([1, 5])
                with img_col:
                    safe_image(
                        comp.get("image_url"), width=60, caption=comp.get("name", "")
                    )
                with txt_col:
                    st.write(
                        f"• **{comp_type}:** {comp.get('name', '—')} — "
                        f"{comp.get('price', 0):,.0f} ₽ (Benefit {comp.get('benefit', 0):.2f})"
                    )

            # Кнопка экспорта сборки в JSON
            export_col = st.columns(1)[0]
            with export_col:
                build_export = {
                    "name": build.name,
                    "total_price": build.total_price,
                    "total_benefit": build.total_benefit,
                    "total_tdp": build.total_tdp,
                    "recommended_psu_power": build.recommended_psu_power,
                    "created_at": str(build.created_at) if build.created_at else None,
                    "components": components,
                }
                export_json = json.dumps(build_export, ensure_ascii=False, indent=2)
                st.download_button(
                    label="Экспорт в JSON",
                    data=export_json,
                    file_name=f"build_{build.name.replace(' ', '_')}_{build.id}.json",
                    mime="application/json",
                    key=f"export_build_{build.id}",
                    use_container_width=True,
                )
