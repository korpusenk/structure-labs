#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЛР 6. Линейный, бинарный и интерполяционный поиск. Запуск описан в README.md."""

from __future__ import annotations

import argparse

import bisect
import random
import statistics
import sys
import time
from math import log2

from experiment_output import line_chart, write_table

# ---------------------------------------------------------------------------
# 1. Алгоритмы поиска (реализуются вручную, без in/index/bisect в основной части)
# ---------------------------------------------------------------------------


def linear_search(a: list[int], key: int) -> tuple[int, int]:
    """Линейный поиск первого вхождения key.

    Возвращает (индекс первого вхождения или -1, число сравнений ключей).
    """
    for index, value in enumerate(a):
        if value == key:
            return index, index + 1
    return -1, len(a)


def binary_search(a: list[int], key: int) -> tuple[int, int]:
    """Бинарный поиск key в отсортированном массиве.

    Возвращает (индекс любого вхождения или -1, число сравнений ключей).
    Аккуратно поддерживайте инвариант обеих границ lo и hi: искомый элемент,
    если он есть, всегда лежит в текущем отрезке; цикл обязан завершаться.
    """
    lo, hi = 0, len(a) - 1
    comparisons = 0
    while lo <= hi:
        mid = (lo + hi) // 2
        comparisons += 1
        if a[mid] == key:
            return mid, comparisons
        comparisons += 1
        if a[mid] < key:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1, comparisons


def interpolation_search(a: list[int], key: int) -> tuple[int, int]:
    """Интерполяционный поиск key в отсортированном массиве.

    Возвращает (индекс любого вхождения или -1, число сравнений ключей).
    Позиция зонда: mid = lo + (key - a[lo]) * (hi - lo) // (a[hi] - a[lo]).
    Обязательно защититься от деления на ноль при a[hi] == a[lo] и от выхода
    key за пределы [a[lo], a[hi]]. Средняя сложность на равномерных данных O(log log n).
    """
    lo, hi = 0, len(a) - 1
    comparisons = 0
    while lo <= hi:
        lower, upper = a[lo], a[hi]
        comparisons += 1
        if key < lower:
            break
        comparisons += 1
        if key > upper:
            break
        if lower == upper:
            return lo, comparisons
        mid = lo + (key - lower) * (hi - lo) // (upper - lower)
        comparisons += 1
        if a[mid] == key:
            return mid, comparisons
        comparisons += 1
        if a[mid] < key:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1, comparisons


# ---------------------------------------------------------------------------
# 2. Данные по варианту: два распределения, присутствующие/отсутствующие ключи
# ---------------------------------------------------------------------------


def make_dataset(n: int, distribution: str, rng: random.Random) -> list[int]:
    """Отсортированный массив n ключей: 'uniform' — равномерное распределение,
    'exponential' — неравномерное (экспоненциальное, значения сгущаются у нуля)."""
    if distribution == "uniform":
        return sorted(rng.randint(0, 10 * n) for _ in range(n))
    if distribution == "exponential":
        return sorted(int(rng.expovariate(1.0 / 1000.0)) for _ in range(n))
    raise ValueError(f"неизвестное распределение: {distribution!r}")


def pick_keys(a: list[int], rng: random.Random, count: int, present: bool) -> list[int]:
    """count ключей для серии поисков: присутствующие берутся из массива,
    отсутствующие подбираются вне множества его значений."""
    if present:
        return [a[rng.randrange(len(a))] for _ in range(count)]
    have = set(a)
    hi = (a[-1] if a else 0) + 2
    keys: list[int] = []
    while len(keys) < count:
        k = rng.randint(-hi, hi)
        if k not in have:
            keys.append(k)
    return keys


# ---------------------------------------------------------------------------
# 3. Репрезентативные тесты и инварианты (шаги 1–3 методики верификации)
# ---------------------------------------------------------------------------

ALGORITHMS = [
    ("linear", linear_search),
    ("binary", binary_search),
    ("interpolation", interpolation_search),
]


def self_check(seed: int = 33) -> None:
    """Граничные случаи + сверка с эталоном (оператор in, list.index, bisect)."""
    for name, fn in ALGORITHMS:
        # Пустой массив: элемент не найден, сравнений нет.
        assert fn([], 1) == (-1, 0), f"{name}: пустой массив"
        # Один элемент: найден / не найден.
        assert fn([7], 7)[0] == 0, f"{name}: один элемент, ключ найден"
        assert fn([7], 3)[0] == -1, f"{name}: один элемент, ключ отсутствует"
        # Первый, последний и отсутствующие ключи (внутри и вне диапазона).
        a = [1, 3, 3, 5, 8, 13, 21]
        assert fn(a, 1)[0] == 0, f"{name}: первый элемент"
        assert fn(a, 21)[0] == len(a) - 1, f"{name}: последний элемент"
        assert fn(a, 4)[0] == -1, f"{name}: отсутствующий ключ внутри диапазона"
        assert fn(a, 100)[0] == -1, f"{name}: ключ вне диапазона"

    if interpolation_search([4, 4, 4], 4) != (0, 2):
        raise ValueError("Интерполяционный поиск на одинаковых ключах")

    # Сверка с эталоном стандартной библиотеки на случайных массивах.
    rng = random.Random(seed)
    for _ in range(300):
        a = sorted(rng.randint(0, 60) for _ in range(rng.randint(1, 40)))
        key = rng.randint(-5, 65)
        # Эталон присутствия ключа — bisect_left (и, эквивалентно, оператор in).
        j = bisect.bisect_left(a, key)
        present = j < len(a) and a[j] == key
        assert present == (key in a)
        for name, fn in ALGORITHMS:
            idx, cmp_count = fn(a, key)
            assert cmp_count >= 1, f"{name}: счётчик сравнений не ведётся"
            if present:
                # При дубликатах бинарный/интерполяционный могут вернуть
                # любое вхождение — проверяем значение по индексу.
                assert idx != -1 and a[idx] == key, f"{name}: ключ не найден"
            else:
                assert idx == -1, f"{name}: найден отсутствующий ключ"
        # Линейный поиск обязан возвращать первое вхождение — эталон list.index.
        if present:
            assert linear_search(a, key)[0] == a.index(key)
    print("self_check: OK")


# ---------------------------------------------------------------------------
# 4. Бенчмарк: сравнения и время от n (методика — docs/reproducibility.md)
# ---------------------------------------------------------------------------

SIZES = [1_000, 3_000, 10_000, 30_000, 100_000]
REPEATS = 5  # число повторов серии замеров (берётся медиана)
N_KEYS = 200  # число ключей в одной серии поисков


def bench(fn, a: list[int], keys: list[int]) -> float:
    """Медиана времени одной серии поисков по REPEATS запускам, с прогревом."""
    for k in keys:  # прогрев — не учитывается
        fn(a, k)
    times = []
    for _ in range(REPEATS):
        t0 = time.perf_counter()
        for k in keys:
            fn(a, k)
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


def mean_comparisons(fn, a: list[int], keys: list[int]) -> float:
    """Среднее число сравнений ключей на один поиск."""
    return statistics.mean(fn(a, k)[1] for k in keys)


def run_benchmarks(seed: int) -> None:
    """Измерить сравнения и время поиска на двух распределениях."""
    rng = random.Random(seed)
    rows = []
    for distribution in ("uniform", "exponential"):
        for n in SIZES:
            a = make_dataset(n, distribution, rng)
            for present in (True, False):
                keys = pick_keys(a, rng, N_KEYS, present)
                group = f"{distribution} / {'есть' if present else 'нет'}"
                for name, fn in ALGORITHMS:
                    comparisons = mean_comparisons(fn, a, keys)
                    seconds = bench(fn, a, keys) / len(keys)
                    rows.append((group, name, n, comparisons, seconds))
    write_table("lab06", ("input", "algorithm", "n", "comparisons", "seconds"), rows)
    line_chart(
        "lab06_comparisons",
        rows,
        y_index=3,
        x_label="Длина массива n",
        y_label="Сравнений на запрос",
    )
    line_chart(
        "lab06_time",
        rows,
        y_index=4,
        x_label="Длина массива n",
        y_label="Время на запрос, с",
    )
    binary_rows = [
        (group, algorithm, log2(n), comparisons, seconds)
        for group, algorithm, n, comparisons, seconds in rows
        if algorithm == "binary"
    ]
    line_chart(
        "lab06_binary_log_n",
        binary_rows,
        y_index=4,
        x_label="log₂ n",
        y_label="Время на запрос, с",
        log_x=False,
        log_y=False,
    )


def main() -> None:
    """Запустить проверки и эксперимент для выбранного варианта."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--variant", type=int, required=True, help="номер варианта")
    args = ap.parse_args()
    seed = 30 + args.variant
    random.seed(seed)
    self_check(seed)
    run_benchmarks(seed)


def demo() -> None:
    """Проверки и короткий пример для показа на защите."""
    self_check()
    values = [1, 3, 5, 8, 13]
    print(f"Ищем 8 в {values} (индекс, число сравнений)")
    for name, search in ALGORITHMS:
        print(f"{name}: {search(values, 8)}")


if __name__ == "__main__":
    if sys.argv[1:]:
        main()
    else:
        demo()
