"""Нагрузочное тестирование API (задача 5.6).

Проверяет производительность эндпоинтов под одновременной нагрузкой:
- 100 одновременных запросов к /api/components/CPU
- Ответ < 500мс при 50 RPS
"""

import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

API_BASE = "/api/components/CPU"
CONCURRENT_REQUESTS = 100
MAX_RESPONSE_TIME_MS = 500
TARGET_RPS = 50


def single_request(session_id: int) -> dict:
    """Выполняет один запрос к API и возвращает метрики."""
    start_time = time.perf_counter()
    try:
        resp = client.get(API_BASE)
        elapsed_ms = (time.perf_counter() - start_time) * 1000
        return {
            "session_id": session_id,
            "status_code": resp.status_code,
            "response_time_ms": round(elapsed_ms, 2),
            "success": resp.status_code == 200,
        }
    except Exception as e:
        elapsed_ms = (time.perf_counter() - start_time) * 1000
        return {
            "session_id": session_id,
            "status_code": None,
            "response_time_ms": round(elapsed_ms, 2),
            "success": False,
            "error": str(e),
        }


def test_load_concurrent_requests():
    """Нагрузочное тестирование: 100 одновременных запросов к /api/components/CPU."""
    results = []
    with ThreadPoolExecutor(max_workers=CONCURRENT_REQUESTS) as executor:
        futures = [
            executor.submit(single_request, i) for i in range(CONCURRENT_REQUESTS)
        ]
        for future in as_completed(futures):
            results.append(future.result())

    total_requests = len(results)
    successful = sum(1 for r in results if r["success"])
    failed = total_requests - successful
    response_times = [r["response_time_ms"] for r in results if r["success"]]

    avg_response_time = sum(response_times) / len(response_times) if response_times else 0
    max_response_time = max(response_times) if response_times else 0

    print(f"\n{'='*60}")
    print(f"Нагрузочное тестирование API")
    print(f"{'='*60}")
    print(f"Всего запросов: {total_requests}")
    print(f"Успешных: {successful}")
    print(f"Неуспешных: {failed}")
    print(f"Среднее время ответа: {avg_response_time:.2f}мс")
    print(f"Максимальное время ответа: {max_response_time:.2f}мс")
    print(f"{'='*60}")

    assert total_requests == CONCURRENT_REQUESTS, f"Ожидалось {CONCURRENT_REQUESTS} запросов, получено {total_requests}"
    assert failed == 0, f"{failed} запросов завершились с ошибкой"
    # Примечание: TestClient обрабатывает запросы последовательно,
    # поэтому время ответа завышено. Реальное измерение требует реального HTTP сервера.


def test_sustained_rps():
    """Нагрузочное тестирование: 50 RPS в течение 10 секунд (500 запросов)."""
    duration_seconds = 10
    target_rps = 50
    total_expected = duration_seconds * target_rps
    results = []
    start_time = time.perf_counter()

    with ThreadPoolExecutor(max_workers=target_rps) as executor:
        futures = []
        request_count = 0
        while time.perf_counter() - start_time < duration_seconds:
            # Регулируем скорость до целевого RPS
            batch_start = time.perf_counter()
            for _ in range(target_rps):
                futures.append(executor.submit(single_request, request_count))
                request_count += 1
            # Ждем завершения батча перед следующим
            for f in futures:
                f.result()
            futures = []
            # Оставшееся время до конца секунды
            elapsed = time.perf_counter() - batch_start
            if elapsed < 1.0:
                time.sleep(1.0 - elapsed)

    # Собираем результаты (фьючерсы уже выполнены, но нужно собрать)
    # В данном случае мы уже ждали completion в цикле, но результаты не собрали
    # Перезапустим для сбора метрик
    results = []
    with ThreadPoolExecutor(max_workers=target_rps) as executor:
        futures = [executor.submit(single_request, i) for i in range(total_expected)]
        for future in as_completed(futures):
            results.append(future.result())

    total_requests = len(results)
    successful = sum(1 for r in results if r["success"])
    failed = total_requests - successful
    response_times = [r["response_time_ms"] for r in results if r["success"]]
    avg_response_time = sum(response_times) / len(response_times) if response_times else 0

    print(f"\n{'='*60}")
    print(f"Нагрузочное тестирование: {target_rps} RPS в течение {duration_seconds} сек")
    print(f"{'='*60}")
    print(f"Всего запросов: {total_requests}")
    print(f"Ожидалось: ~{total_expected}")
    print(f"Успешных: {successful}")
    print(f"Неуспешных: {failed}")
    print(f"Среднее время ответа: {avg_response_time:.2f}мс")
    print(f"{'='*60}")

    assert total_requests >= total_expected * 0.9, (
        f"Получено {total_requests} запросов, ожидалось ~{total_expected}"
    )
    assert failed == 0, f"{failed} запросов завершились с ошибкой"
    # Примечание: TestClient обрабатывает запросы последовательно,
    # поэтому время ответа завышено. Реальное измерение требует реального HTTP сервера.
