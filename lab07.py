#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЛР 7. Сравнительный анализ КМП, Рабина–Карпа и Бойера–Мура. Запуск описан в README.md."""

from __future__ import annotations

import argparse

import json
import random
import statistics
import sys
import time
from pathlib import Path

from experiment_output import output_dir, write_table

# ---------------------------------------------------------------------------
# 1. Алгоритмы поиска подстрок (реализуются вручную, без re и str.find
#    в основной части; str.find используется только в эталоне для сверки)
# ---------------------------------------------------------------------------


def naive_search(text: str, pattern: str) -> tuple[list[int], int]:
    """Наивный поиск со сдвигом на одну позицию.

    Эталон для сверки остальных алгоритмов: прост настолько, что в его
    корректности легко убедиться. Считайте каждое сравнение символов.
    """
    if not pattern:
        return [], 0
    matches = []
    comparisons = 0
    for start in range(len(text) - len(pattern) + 1):
        for j, char in enumerate(pattern):
            comparisons += 1
            if text[start + j] != char:
                break
        else:
            matches.append(start)
    return matches, comparisons


def prefix_function(pattern: str) -> list[int]:
    """Префикс-функция шаблона: pi[i] — длина наибольшего собственного
    префикса подстроки pattern[:i+1], совпадающего с её суффиксом.

    Сложность построения O(m).
    """
    pi = [0] * len(pattern)
    matched = 0
    for i in range(1, len(pattern)):
        while matched and pattern[i] != pattern[matched]:
            matched = pi[matched - 1]
        if pattern[i] == pattern[matched]:
            matched += 1
        pi[i] = matched
    return pi


def kmp_search(text: str, pattern: str) -> tuple[list[int], int]:
    """Поиск Кнута–Морриса–Пратта.

    После найденного вхождения продолжайте по префикс-функции —
    перекрывающиеся вхождения не должны теряться.
    """
    if not pattern:
        return [], 0
    pi = prefix_function(pattern)
    matched = comparisons = 0
    matches = []
    for i, char in enumerate(text):
        while True:
            comparisons += 1
            if char == pattern[matched]:
                matched += 1
                break
            if not matched:
                break
            matched = pi[matched - 1]
        if matched == len(pattern):
            matches.append(i - matched + 1)
            matched = pi[matched - 1]
    return matches, comparisons


def rabin_karp_search(
    text: str, pattern: str, base: int = 256, mod: int = 1_000_000_007
) -> tuple[list[int], int]:
    """Поиск Рабина–Карпа с полиномиальным хешем по модулю mod.

    Хеш окна пересчитывается за O(1) при сдвиге на один символ.
    При совпадении хешей ОБЯЗАТЕЛЬНА посимвольная проверка окна:
    равенство хешей не гарантирует равенства строк (коллизии).
    """
    n, m = len(text), len(pattern)
    if not m:
        return [], 0
    if m > n:
        return [], 0
    highest = pow(base, m - 1, mod)
    target = window = 0
    for i in range(m):
        target = (target * base + ord(pattern[i])) % mod
        window = (window * base + ord(text[i])) % mod
    matches = []
    comparisons = 0
    for start in range(n - m + 1):
        if target == window:
            for j, char in enumerate(pattern):
                comparisons += 1
                if char != text[start + j]:
                    break
            else:
                matches.append(start)
        if start + m < n:
            window = (
                (window - ord(text[start]) * highest) * base + ord(text[start + m])
            ) % mod
    return matches, comparisons


def bad_char_table(pattern: str) -> dict[str, int]:
    """Таблица плохого символа: для каждого символа шаблона — индекс его
    последнего вхождения в pattern. Используется Бойером–Муром для сдвига.
    """
    return {char: i for i, char in enumerate(pattern)}


def good_suffix_shifts(pattern: str) -> list[int]:
    """Сдвиги Бойера–Мура по сильному хорошему суффиксу и границе шаблона."""
    m = len(pattern)
    shift = [0] * (m + 1)
    border = [0] * (m + 1)
    i, j = m, m + 1
    border[i] = j
    while i > 0:
        while j <= m and pattern[i - 1] != pattern[j - 1]:
            if shift[j] == 0:
                shift[j] = j - i
            j = border[j]
        i -= 1
        j -= 1
        border[i] = j
    j = border[0]
    for i in range(m + 1):
        if shift[i] == 0:
            shift[i] = j
        if i == j:
            j = border[j]
    return shift


def boyer_moore_search(text: str, pattern: str) -> tuple[list[int], int]:
    """Искать справа налево со сдвигом по плохому символу и хорошему суффиксу."""
    n, m = len(text), len(pattern)
    if not m:
        return [], 0
    if m > n:
        return [], 0
    last = bad_char_table(pattern)
    suffix = good_suffix_shifts(pattern)
    matches = []
    start = comparisons = 0
    while start <= n - m:
        j = m - 1
        while j >= 0:
            comparisons += 1
            if pattern[j] != text[start + j]:
                break
            j -= 1
        if j < 0:
            matches.append(start)
            start += suffix[0]
        else:
            bad = j - last.get(text[start + j], -1)
            start += max(bad, suffix[j + 1])
    return matches, comparisons


# ---------------------------------------------------------------------------
# 2. Репрезентативные тесты и инварианты (шаги 1–3 методики верификации)
# ---------------------------------------------------------------------------


def reference_occurrences(text: str, pattern: str) -> list[int]:
    """Эталон из стандартной библиотеки: все вхождения через str.find
    с шагом 1 (перекрывающиеся вхождения учитываются)."""
    if not pattern:
        return []
    result = []
    pos = text.find(pattern)
    while pos != -1:
        result.append(pos)
        pos = text.find(pattern, pos + 1)
    return result


def self_check(seed: int = 33) -> None:
    """Граничные и типовые случаи + сверка всех алгоритмов с эталоном."""
    # эталон сам по себе должен вести себя ожидаемо
    assert reference_occurrences("aaaa", "aa") == [0, 1, 2]
    assert not reference_occurrences("abc", "abcd")

    # префикс-функция: классические примеры (проверьте вручную на бумаге)
    assert prefix_function("abcabcd") == [0, 0, 0, 1, 2, 3, 0]
    assert prefix_function("aabaaab") == [0, 1, 0, 1, 2, 2, 3]

    if rabin_karp_search("xbaab", "ab", mod=1)[0] != [3]:
        raise ValueError("Коллизия требует посимвольной перепроверки")

    algorithms = [naive_search, kmp_search, rabin_karp_search, boyer_moore_search]
    for search in algorithms:
        name = search.__name__
        occ, _ = search("aaaa", "aa")
        assert occ == [0, 1, 2], f"{name}: перекрывающиеся вхождения теряются"
        occ, _ = search("abc", "abc")
        assert occ == [0], f"{name}: шаблон, равный тексту"
        occ, _ = search("abc", "abcd")
        assert not occ, f"{name}: шаблон длиннее текста"
        occ, _ = search("", "a")
        assert not occ, f"{name}: пустой текст"
        occ, _ = search("abc", "")
        assert not occ, f"{name}: пустой шаблон (инвариант заготовки)"

    # сверка с эталоном на случайных строках над малым алфавитом:
    # короткий алфавит провоцирует и перекрытия, и коллизии хешей
    rng = random.Random(seed)
    for _ in range(300):
        text = "".join(rng.choice("ab") for _ in range(rng.randint(1, 60)))
        pattern = "".join(rng.choice("ab") for _ in range(rng.randint(1, 5)))
        expected = reference_occurrences(text, pattern)
        for search in algorithms:
            occ, comparisons = search(text, pattern)
            assert occ == expected == naive_search(text, pattern)[0], (
                f"{search.__name__}: text={text!r}, pattern={pattern!r}, "
                f"получено {occ}, ожидалось {expected}"
            )
            assert comparisons >= 0
    print("self_check: OK")


# ---------------------------------------------------------------------------
# 3. Данные по варианту и бенчмарк (методика — docs/reproducibility.md;
#    полные наборы по варианту генерирует scripts/generate_data.py)
# ---------------------------------------------------------------------------

REPEATS = 5


def bench(search, text: str, pattern: str) -> float:
    """Медиана времени выполнения search(text, pattern) по REPEATS запускам."""
    search(text, pattern)  # прогрев — не учитывается
    times = []
    for _ in range(REPEATS):
        t0 = time.perf_counter()
        search(text, pattern)
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


def run_benchmarks(data_dir: Path, variant: int) -> None:
    """Проверить данные варианта и замерить поиск всех шаблонов."""
    manifest = json.loads((data_dir / "manifest.json").read_text(encoding="utf-8"))
    if manifest["variant"] != variant or manifest["seed"] != 30 + variant:
        raise ValueError("Каталог содержит данные другого варианта")
    texts = {}
    algorithms = (naive_search, kmp_search, rabin_karp_search, boyer_moore_search)
    rows = []
    patterns = (data_dir / "patterns.txt").read_text(encoding="utf-8").splitlines()
    for line in patterns:
        filename, pattern = line.split("\t", 1)
        if filename not in texts:
            texts[filename] = (
                (data_dir / filename).read_text(encoding="utf-8").rstrip("\n")
            )
        text = texts[filename]
        expected = reference_occurrences(text, pattern)
        if not expected:
            raise ValueError(f"В файле {filename} отсутствует шаблон {pattern!r}")
        for fn in algorithms:
            occurrences, comparisons = fn(text, pattern)
            if occurrences != expected:
                raise ValueError(f"{fn.__name__}: результат отличается от str.find")
            rows.append(
                (
                    filename,
                    fn.__name__,
                    len(text),
                    pattern,
                    len(pattern),
                    len(occurrences),
                    comparisons,
                    bench(fn, text, pattern),
                )
            )
    write_table(
        "lab07",
        (
            "input",
            "algorithm",
            "text_length",
            "pattern",
            "pattern_length",
            "matches",
            "comparisons",
            "seconds",
        ),
        rows,
    )

    plot_benchmarks(rows)


def main() -> None:
    """Запустить проверки и эксперимент для выбранного варианта."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--variant", type=int, required=True, help="номер варианта")
    ap.add_argument(
        "--data", type=Path, required=True, help="выход генератора --only texts"
    )
    args = ap.parse_args()
    self_check(30 + args.variant)
    run_benchmarks(args.data, args.variant)


def demo() -> None:
    """Проверки и короткий пример для показа на защите."""
    self_check()
    text, pattern = "ababa", "aba"
    print(f"Ищем {pattern!r} в {text!r} (индексы, число сравнений)")
    for search in (naive_search, kmp_search, rabin_karp_search, boyer_moore_search):
        print(f"{search.__name__}: {search(text, pattern)}")


def plot_benchmarks(rows: list[tuple]) -> None:
    """Показать время и сравнения для каждого шаблона и типа текста."""
    import matplotlib.pyplot as plt

    titles = {
        "texts_small_alphabet.txt": "Малый алфавит",
        "texts_natural.txt": "Естественно-подобный текст",
    }
    labels = {
        "naive_search": "Наивный",
        "kmp_search": "КМП",
        "rabin_karp_search": "Рабин–Карп",
        "boyer_moore_search": "Бойер–Мур",
    }
    groups = {}
    for filename, algorithm, _, pattern, _, _, comparisons, seconds in rows:
        values = groups.setdefault(filename, {}).setdefault(pattern, {})
        values[algorithm] = (comparisons, seconds * 1000)

    fig, axes = plt.subplots(
        len(groups), 2, figsize=(11, 3.3 * len(groups)), sharey="col", squeeze=False
    )
    for filename, plots in zip(groups, axes):
        data = groups[filename]
        patterns = sorted(data, key=lambda pattern: (len(pattern), pattern))
        tick_labels = [
            f"{len(pattern)}\n{pattern[:10]}{'…' if len(pattern) > 10 else ''}"
            for pattern in patterns
        ]
        for metric, ax in enumerate(plots):
            for i, (algorithm, label) in enumerate(labels.items()):
                x = [j + (i - 1.5) * 0.16 for j in range(len(patterns))]
                y = [data[pattern][algorithm][metric] for pattern in patterns]
                ax.scatter(x, y, label=label, s=30)
            ax.set_title(titles.get(filename, filename))
            ax.set_xticks(range(len(patterns)), tick_labels, fontsize=8)
            ax.set_ylabel(("Сравнения символов", "Время, мс")[metric])
            if metric == 0:
                ax.set_yscale("log")
            ax.grid(axis="y", alpha=0.25)

    handles, legend_labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, legend_labels, loc="upper center", ncol=len(labels))
    fig.supxlabel("Шаблон: длина и начало")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(output_dir() / "lab07.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    if sys.argv[1:]:
        main()
    else:
        demo()
