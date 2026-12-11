#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЛР 8. Хеш-таблица с отдельным цепочечным хешированием. Запуск описан в README.md."""

from __future__ import annotations

import argparse
import random
import statistics
import string
import sys
import time
from collections import Counter

from experiment_output import line_chart, output_dir, write_table

# ---------------------------------------------------------------------------
# 1. Хеш-функции для строковых ключей
# ---------------------------------------------------------------------------

P = 31  # основание полинома (простое число, близкое к размеру алфавита)


def poly_hash(key: str, mod: int) -> int:
    """Полиномиальный хеш строки по модулю mod.

    h(s) = (s[0]·P^(k-1) + s[1]·P^(k-2) + … + s[k-1]) mod mod,
    где s[i] — код символа (ord). Ожидаемое свойство: равномерное
    распределение ключей по бакетам (обосновать в отчёте).
    """
    value = 0
    for char in key:
        value = (value * P + ord(char)) % mod
    return value


def bad_hash(key: str, mod: int) -> int:
    """Заведомо плохая хеш-функция: только первый символ ключа.

    Все ключи с общим первым символом попадают в один бакет — используется
    в эксперименте с гистограммой длин цепочек как контрпример.
    """
    return (ord(key[0]) if key else 0) % mod


# ---------------------------------------------------------------------------
# 2. Хеш-таблица с отдельными цепочками
# ---------------------------------------------------------------------------


class HashTable:
    """Хеш-таблица: бакеты — списки пар (ключ, значение) (отдельные цепочки).

    Инварианты (проверяются в check_invariants):
      1) каждая пара лежит в бакете с индексом hash_fn(ключ, число бакетов);
      2) сумма длин всех цепочек равна len(таблицы);
      3) ключи внутри таблицы не повторяются.
    """

    INITIAL_CAPACITY = 8

    def __init__(
        self,
        capacity: int = INITIAL_CAPACITY,
        hash_fn=poly_hash,
        max_load_factor: float = 0.75,
    ) -> None:
        if not (capacity > 0 and max_load_factor > 0):
            raise ValueError("Ёмкость и порог загрузки должны быть положительными")
        self._buckets: list[list[tuple[str, object]]] = [[] for _ in range(capacity)]
        self._size = 0
        self._hash_fn = hash_fn
        # max_load_factor=float("inf") отключает rehash — нужно в эксперименте,
        # где коэффициент загрузки задаётся вручную
        self._max_load_factor = max_load_factor

    def _bucket_index(self, key: str) -> int:
        """Индекс бакета для ключа при текущем числе бакетов."""
        return self._hash_fn(key, len(self._buckets))

    @property
    def load_factor(self) -> float:
        """Коэффициент загрузки α = размер / число бакетов."""
        return self._size / len(self._buckets)

    def put(self, key: str, value: object) -> None:
        """Вставить пару или обновить значение существующего ключа.

        После вставки нового ключа при load_factor > max_load_factor
        вызвать _rehash(). Ожидаемая амортизированная стоимость O(1) для коротких ключей.
        """
        bucket = self._buckets[self._bucket_index(key)]
        for i, (stored, _) in enumerate(bucket):
            if key == stored:
                bucket[i] = (key, value)
                return
        bucket.append((key, value))
        self._size += 1
        while self.load_factor > self._max_load_factor:
            self._rehash()

    def get(self, key: str, default: object = None) -> object:
        """Вернуть значение по ключу или default, если ключа нет."""
        for stored, value in self._buckets[self._bucket_index(key)]:
            if key == stored:
                return value
        return default

    def delete(self, key: str) -> None:
        """Удалить ключ; если ключа нет — возбудить KeyError."""
        bucket = self._buckets[self._bucket_index(key)]
        for i, (stored, _) in enumerate(bucket):
            if key == stored:
                del bucket[i]
                self._size -= 1
                return
        raise KeyError(key)

    def __len__(self) -> int:
        return self._size

    def _rehash(self) -> None:
        """Удвоить число бакетов и заново распределить все пары."""
        capacity = 2 * len(self._buckets)
        buckets = [[] for _ in range(capacity)]
        for bucket in self._buckets:
            for key, value in bucket:
                buckets[self._hash_fn(key, capacity)].append((key, value))
        self._buckets = buckets

    def chain_lengths(self) -> list[int]:
        """Длины всех цепочек — сырьё для гистограммы."""
        return [len(bucket) for bucket in self._buckets]


# ---------------------------------------------------------------------------
# 3. Верификация: инварианты, граничные случаи, сверка с dict
# ---------------------------------------------------------------------------


def check_invariants(table: HashTable) -> None:
    """Программная проверка инвариантов таблицы (см. docstring HashTable)."""
    n_buckets = len(table._buckets)
    seen: set[str] = set()
    for i, bucket in enumerate(table._buckets):
        for key, _value in bucket:
            assert (
                table._hash_fn(key, n_buckets) == i
            ), f"ключ {key!r} лежит не в своём бакете"
            assert key not in seen, f"ключ {key!r} встречается дважды"
            seen.add(key)
    assert sum(table.chain_lengths()) == len(
        table
    ), "сумма длин цепочек не равна размеру таблицы"


def random_keys(rng: random.Random, n: int, length: int = 8) -> list[str]:
    """n различных случайных строковых ключей фиксированной длины."""
    if length < 0 or not 0 <= n <= len(string.ascii_lowercase) ** length:
        raise ValueError("Невозможно создать столько уникальных ключей")
    keys: dict[str, None] = {}
    while len(keys) < n:
        keys["".join(rng.choice(string.ascii_lowercase) for _ in range(length))] = None
    return list(keys)


def self_check(seed: int = 33) -> None:
    """Граничные и типовые случаи + сверка поведения с эталоном dict."""
    t = HashTable()
    assert len(t) == 0
    assert t.get("нет") is None  # отсутствующий ключ -> default
    t.put("a", 1)
    t.put("a", 2)  # обновление значения, а не дубликат
    assert len(t) == 1 and t.get("a") == 2
    t.delete("a")
    assert len(t) == 0
    try:
        t.delete("a")
        raise AssertionError("delete отсутствующего ключа обязан дать KeyError")
    except KeyError:
        pass

    collisions = HashTable(hash_fn=bad_hash)
    collisions.put("alpha", 1)
    collisions.put("atom", 2)
    collisions.delete("alpha")
    assert collisions.get("atom") == 2 and len(collisions) == 1
    check_invariants(collisions)

    # rehash: после массовой вставки α не превышает порога, ключи не теряются
    t = HashTable()
    rng = random.Random(seed)
    keys = random_keys(rng, 100)
    for value, key in enumerate(keys[:6]):
        t.put(key, value)
    assert t.load_factor == 0.75
    t.put(keys[6], 6)
    assert t.load_factor == 7 / 16
    for value, key in enumerate(keys[7:], start=7):
        t.put(key, value)
    assert len(t) == 100 and t.load_factor <= 0.75
    check_invariants(t)
    assert all(t.get(key) == value for value, key in enumerate(keys))

    # сверка с dict на последовательности случайных операций
    t, etalon = HashTable(), {}
    keys = random_keys(rng, 40)
    for _ in range(2000):
        key, op = rng.choice(keys), rng.random()
        if op < 0.5:
            value = rng.randint(0, 999)
            t.put(key, value)
            etalon[key] = value
        elif op < 0.8:
            assert t.get(key, -1) == etalon.get(key, -1)
        elif key in etalon:
            t.delete(key)
            del etalon[key]
        assert len(t) == len(etalon)
    assert {key: value for bucket in t._buckets for key, value in bucket} == etalon
    check_invariants(t)
    print("self_check: OK")


# ---------------------------------------------------------------------------
# 4. Эксперимент: гистограмма длин цепочек для двух хеш-функций
# ---------------------------------------------------------------------------


def chain_length_experiment(seed: int, n_keys: int = 2000, capacity: int = 512) -> None:
    """Построить гистограммы длин цепочек на одинаковых ключах."""
    import matplotlib.pyplot as plt

    keys = random_keys(random.Random(seed), n_keys)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=True)
    rows = []
    for ax, fn in zip(axes, (poly_hash, bad_hash)):
        table = HashTable(capacity=capacity, hash_fn=fn, max_load_factor=float("inf"))
        for key in keys:
            table.put(key, 0)
        check_invariants(table)
        lengths = Counter(table.chain_lengths())
        ax.bar(list(lengths), list(lengths.values()))
        ax.set_yscale("log")
        ax.set_title(fn.__name__)
        ax.set_xlabel("Длина цепочки")
        rows.extend(
            (fn.__name__, length, frequency)
            for length, frequency in sorted(lengths.items())
        )
    axes[0].set_ylabel("Число бакетов")
    fig.suptitle(f"{n_keys} ключей, {capacity} бакетов")
    fig.tight_layout()
    fig.savefig(output_dir() / "lab08_chains.png", dpi=120)
    plt.close(fig)
    write_table("lab08_chains", ("hash", "length", "buckets"), rows)


# ---------------------------------------------------------------------------
# 5. Бенчмарк: среднее время операций от α (методика — docs/reproducibility.md)
# ---------------------------------------------------------------------------

ALPHAS = [0.1, 0.25, 0.5, 0.75, 1.0, 2.0]
CAPACITY = 4096  # фиксированная ёмкость: α регулируется числом ключей
N_PROBES = 10_000
N_INSERTS = 64
REPEATS = 5


def bench(prepare, run, keys) -> float:
    """Медиана времени серии. Подготовка таблицы и прогрев вне замера."""
    times = []
    for repeat in range(REPEATS + 1):
        method = prepare()
        start = time.perf_counter()
        run(method, keys)
        elapsed = time.perf_counter() - start
        if repeat > 0:
            times.append(elapsed)
    return statistics.median(times)


def get_all(get, keys) -> None:
    """Выполнить серию успешных поисков."""
    for key in keys:
        get(key)


def put_all(put, keys) -> None:
    """Записать одно значение по каждому ключу серии."""
    for key in keys:
        put(key, 1)


def filled_table(keys: list[str]) -> HashTable:
    """Заполнить тестовую таблицу фиксированной ёмкости."""
    table = HashTable(capacity=CAPACITY, max_load_factor=float("inf"))
    for key in keys:
        table.put(key, 0)
    return table


def measure_load(
    keys: list[str], probes: list[str], new_keys: list[str]
) -> list[tuple]:
    """Сравнить поиск, обновление и вставку при одной начальной загрузке."""
    table = filled_table(keys)
    reference = dict.fromkeys(keys, 0)
    return [
        (
            operation,
            structure,
            table.load_factor,
            bench(prepare, run, batch) / len(batch) * 1e6,
        )
        for operation, structure, prepare, run, batch in (
            ("get", "HashTable", lambda: table.get, get_all, probes),
            ("get", "dict", lambda: reference.get, get_all, probes),
            ("put", "HashTable", lambda: table.put, put_all, probes),
            ("put", "dict", lambda: reference.__setitem__, put_all, probes),
            ("insert", "HashTable", lambda: filled_table(keys).put, put_all, new_keys),
            (
                "insert",
                "dict",
                lambda: dict.fromkeys(keys, 0).__setitem__,
                put_all,
                new_keys,
            ),
        )
    ]


def run_benchmarks(seed: int) -> None:
    """Построить график времени поиска, обновления и вставки от загрузки."""
    rng = random.Random(seed)
    rows = []
    for alpha in ALPHAS:
        size = int(CAPACITY * alpha)
        batch = random_keys(rng, size + N_INSERTS)
        keys, new_keys = batch[:size], batch[size:]
        probes = rng.choices(keys, k=N_PROBES)
        rows.extend(measure_load(keys, probes, new_keys))
    write_table("lab08", ("operation", "structure", "alpha", "microseconds"), rows)
    line_chart(
        "lab08",
        rows,
        y_index=3,
        x_label="Начальная загрузка α",
        y_label="Время на операцию, мкс",
        log_x=False,
    )


def main() -> None:
    """Запустить проверки и эксперимент для выбранного варианта."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--variant", type=int, required=True, help="номер варианта")
    args = ap.parse_args()
    seed = 30 + args.variant
    random.seed(seed)
    self_check(seed)
    chain_length_experiment(seed)
    run_benchmarks(seed)


def demo() -> None:
    """Проверки и короткий пример для показа на защите."""
    self_check(seed=33)
    table = HashTable()
    for i in range(6):
        table.put(str(i), i)
    print(f"До расширения: {len(table)} ключей, загрузка {table.load_factor:.2f}")
    table.put("6", 6)
    print(f"После расширения: {len(table)} ключей, загрузка {table.load_factor:.4f}")
    print(f"По ключу '0' по-прежнему доступно значение {table.get('0')}")


if __name__ == "__main__":
    if sys.argv[1:]:
        main()
    else:
        demo()
