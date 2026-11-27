#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЛР 3. Простые сортировки и QuickSort с рандомизацией. Запуск описан в README.md."""
from __future__ import annotations

import argparse

from experiment_output import line_chart, write_table
import random
import statistics
import sys
import time
import traceback

# ---------------------------------------------------------------------------
# 1. Простые сортировки со счётчиками (сортируют КОПИЮ входа, вход не меняют)
#    Каждая функция возвращает кортеж: (отсортированный список,
#    число сравнений ключей, число обменов/перемещений элементов).
# ---------------------------------------------------------------------------


def bubble_sort(a: list, *, key=lambda x: x) -> tuple[list, int, int]:
    """Сортировка пузырьком.

    Подсказка: досрочный выход, если за проход не было ни одного обмена, —
    именно он даёт лучший случай на упорядоченном входе.
    """
    a = a.copy()
    comparisons = swaps = 0
    for end in range(len(a) - 1, 0, -1):
        changed = False
        for i in range(end):
            comparisons += 1
            if key(a[i]) > key(a[i + 1]):
                a[i], a[i + 1] = a[i + 1], a[i]
                swaps += 1
                changed = True
        if not changed:
            break
    return a, comparisons, swaps


def insertion_sort(a: list, *, key=lambda x: x) -> tuple[list, int, int]:
    """Сортировка вставками."""
    a = a.copy()
    comparisons = shifts = 0
    for i in range(1, len(a)):
        item = a[i]
        item_key = key(item)
        j = i
        while j > 0:
            comparisons += 1
            if key(a[j - 1]) <= item_key:
                break
            a[j] = a[j - 1]
            shifts += 1
            j -= 1
        a[j] = item
    return a, comparisons, shifts


def selection_sort(a: list, *, key=lambda x: x) -> tuple[list, int, int]:
    """Сортировка выбором."""
    a = a.copy()
    comparisons = swaps = 0
    for i in range(len(a) - 1):
        smallest = i
        for j in range(i + 1, len(a)):
            comparisons += 1
            if key(a[j]) < key(a[smallest]):
                smallest = j
        if smallest != i:
            a[i], a[smallest] = a[smallest], a[i]
            swaps += 1
    return a, comparisons, swaps


# ---------------------------------------------------------------------------
# 2. QuickSort с рандомизированным опорным элементом
# ---------------------------------------------------------------------------


def quick_sort(a: list, rng: random.Random | None = None, *, key=lambda x: x) -> list:
    """QuickSort с выбором опорного через rng.randrange. Возвращает новый список.

    rng передаётся снаружи, чтобы
    запуск был воспроизводим по seed варианта.
    """
    if rng is None:
        rng = random.Random()
    a = a.copy()

    def sort(lo, hi):
        while hi - lo > 1:
            pivot = key(a[rng.randrange(lo, hi)])
            left = current = lo
            right = hi
            # [lo, left) < pivot, [left, current) == pivot, [right, hi) > pivot.
            while current < right:
                value = key(a[current])
                if value < pivot:
                    a[left], a[current] = a[current], a[left]
                    left += 1
                    current += 1
                elif value > pivot:
                    right -= 1
                    a[current], a[right] = a[right], a[current]
                else:
                    current += 1
            if left - lo < hi - right:
                sort(lo, left)
                lo = right
            else:
                sort(right, hi)
                hi = left

    sort(0, len(a))
    return a


# ---------------------------------------------------------------------------
# 3. Демонстрация стабильности на парах (ключ, метка)
# ---------------------------------------------------------------------------


def stability_demo() -> None:
    """Показать, какие из четырёх сортировок стабильны.

    План: взять массив пар (ключ, метка) с повторяющимися ключами, например
    [(2, "a"), (1, "b"), (2, "c"), (1, "d")], отсортировать каждой сортировкой
    по ключу (сравнение только по p[0]!) и напечатать порядок меток при равных
    ключах. Вывод о стабильности каждой сортировки включить в отчёт.
    """
    pairs = [(2, "a"), (2, "b"), (1, "c")]
    key = lambda pair: pair[0]
    expected = sorted(pairs, key=key)
    print("Стабильный результат:", expected)
    for fn in (bubble_sort, insertion_sort, selection_sort):
        result, _, _ = fn(pairs, key=key)
        print(fn.__name__, result)
        expect((result == expected) == (fn is not selection_sort), "Стабильность")
    result = quick_sort(pairs, random.Random(5), key=key)
    print("quick_sort", result)
    expect(result != expected and sorted(result) == sorted(pairs), "Контрпример QuickSort")


# ---------------------------------------------------------------------------
# 4. Классы входов (данные по варианту, детерминированно по seed)
# ---------------------------------------------------------------------------


def make_inputs(n: int, seed: int) -> dict[str, list[int]]:
    """Три класса входов размера n: упорядоченный, случайный, обратный."""
    rng = random.Random(seed + n)  # свой поток для каждого размера
    data = [rng.randint(-1_000_000, 1_000_000) for _ in range(n)]
    return {
        "упорядоченный": sorted(data),
        "случайный": data,
        "обратный": sorted(data, reverse=True),
    }


# ---------------------------------------------------------------------------
# 5. Верификация (шаги 1–3 методики docs/ai-verification.md)
# ---------------------------------------------------------------------------

ALGORITHMS = {
    "bubble_sort": lambda a: bubble_sort(a)[0],
    "insertion_sort": lambda a: insertion_sort(a)[0],
    "selection_sort": lambda a: selection_sort(a)[0],
    "quick_sort": lambda a: quick_sort(a, random.Random(0)),
}


def is_sorted(a: list) -> bool:
    """Инвариант 1: неубывающий порядок элементов."""
    return all(a[i] <= a[i + 1] for i in range(len(a) - 1))


class SelfCheckError(Exception):
    """Нарушен контракт или инвариант реализации."""


def expect(condition: bool, message: str) -> None:
    """Явная проверка вместо assert: assert-ы исчезают при запуске python -O."""
    if not condition:
        raise SelfCheckError(message)


def check_algorithm(fn) -> None:
    """Граничные случаи, инварианты сортировки и сверка с эталоном sorted()."""
    boundary = [
        [],                    # пустой массив
        [7],                   # один элемент
        [5, 5, 5, 5],          # все элементы равны
        [1, 2, 3, 4, 5],       # уже отсортирован
        [5, 4, 3, 2, 1],       # обратный порядок
    ]
    for a in boundary:
        res = fn(list(a))
        expect(isinstance(res, list), f"на {a} возвращён {type(res).__name__}, а не список")
        expect(is_sorted(res), f"нарушен порядок на {a}: получено {res}")
        expect(sorted(res) == sorted(a), f"не перестановка входа {a}: получено {res}")

    # Сверка с эталоном из стандартной библиотеки на сотнях случайных входов.
    rng = random.Random(0)
    for _ in range(300):
        a = [rng.randint(-100, 100) for _ in range(rng.randint(0, 80))]
        res = fn(list(a))
        expect(res == sorted(a), f"расходится с sorted() на {a}: получено {res}")


def check_counters() -> None:
    """Счётчики: у сортировки выбором ровно n*(n-1)/2 сравнений на любом входе."""
    expect(bubble_sort([1, 2, 3])[1:] == (2, 0), "Досрочный выход пузырька")
    expect(insertion_sort([3, 2, 1])[1:] == (3, 3), "Сдвиги вставок")
    _, comparisons, _ = selection_sort([3, 1, 2, 5, 4])
    expect(comparisons == 10,
           f"selection_sort: неверный счётчик сравнений — {comparisons}, ожидалось 10")


def self_check() -> None:
    """Все проверки по разделам; при любой ошибке замеры не выполняются."""
    # fn=fn фиксирует функцию текущего шага цикла (иначе все лямбды увидят последнюю)
    checks = [(name, lambda fn=fn: check_algorithm(fn)) for name, fn in ALGORITHMS.items()]
    checks.append(("счётчики", check_counters))
    failed = 0
    print("self_check:")
    for name, check in checks:
        try:
            check()
        except SelfCheckError as err:
            print(f"  {name}: ОШИБКА — {err}")
            failed += 1
        except Exception:  # noqa: BLE001 — падение реализации тоже результат проверки
            print(f"  {name}: ИСКЛЮЧЕНИЕ")
            traceback.print_exc(file=sys.stdout)
            failed += 1
        else:
            print(f"  {name}: OK")
    if failed:
        raise SystemExit(f"self_check: не пройдено разделов — {failed}; "
                         f"замеры выполняются только после всех проверок.")
    print("self_check: OK")


# ---------------------------------------------------------------------------
# 6. Бенчмарк (методика — docs/reproducibility.md)
# ---------------------------------------------------------------------------

SIZES_QUADRATIC = [500, 1_000, 2_000, 4_000, 8_000]     # для простых сортировок
SIZES_QUICK = [1_000, 3_000, 10_000, 30_000, 100_000]   # для QuickSort
REPEATS = 5


def bench(fn, data: list) -> float:
    """Медиана времени выполнения fn(копия data) по REPEATS запускам, с прогревом."""
    fn(list(data))  # прогрев — не учитывается
    times = []
    for _ in range(REPEATS):
        arg = list(data)  # свежая копия: сортировка не должна получать свой результат
        t0 = time.perf_counter()
        fn(arg)
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


def run_benchmarks(seed: int) -> None:
    sorters = (bubble_sort, insertion_sort, selection_sort)
    rows = []
    for n in sorted(set(SIZES_QUADRATIC + SIZES_QUICK)):
        for kind, data in make_inputs(n, seed).items():
            if n in SIZES_QUADRATIC:
                for fn in sorters:
                    seconds = bench(fn, data)
                    _, comparisons, movements = fn(data)
                    rows.append((kind, fn.__name__, n, seconds, comparisons, movements))
            if n in SIZES_QUICK:
                seconds = bench(lambda a: quick_sort(a, random.Random(seed)), data)
                rows.append((kind, "quick_sort", n, seconds, "", ""))
    write_table("lab03", ("input", "algorithm", "n", "seconds", "comparisons", "moves"), rows)
    line_chart("lab03", rows, y_index=3, x_label="Длина массива n", y_label="Время, с")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--variant", type=int, required=True, help="номер варианта")
    args = ap.parse_args()
    seed = 30 + args.variant
    random.seed(seed)
    self_check()
    stability_demo()
    run_benchmarks(seed)


def demo() -> None:
    """Проверки и короткий пример для показа на защите."""
    self_check()
    values = [3, 1, 2]
    print(f"Вход: {values} (результат, сравнения, обмены/сдвиги)")
    for sort in (bubble_sort, insertion_sort, selection_sort):
        print(f"{sort.__name__}: {sort(values)}")
    print(f"quick_sort: {quick_sort(values, random.Random(33))}")
    stability_demo()

if __name__ == "__main__":
    import sys

    if sys.argv[1:]:
        main()
    else:
        demo()
