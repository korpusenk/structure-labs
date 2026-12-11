#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ЛР 5. Бинарное дерево поиска: обходы, вставка и удаление. Запуск описан в README.md."""

from __future__ import annotations

import argparse
import random
import statistics
import sys
import time
import traceback
from collections import deque
from functools import partial
from math import log2

from experiment_output import line_chart

# ---------------------------------------------------------------------------
# 1. Бинарное дерево поиска (реализуется вручную, без сторонних библиотек)
# ---------------------------------------------------------------------------


class Node:
    """Узел BST: ключ и ссылки на левое и правое поддеревья."""

    __slots__ = ("key", "left", "right")

    def __init__(self, key: int) -> None:
        self.key = key
        self.left: Node | None = None
        self.right: Node | None = None


class BST:
    """Бинарное дерево поиска без дубликатов ключей.

    Инвариант: для каждого узла все ключи левого поддерева меньше key,
    все ключи правого — больше. Операции над ключом требуют O(h + 1).
    """

    def __init__(self) -> None:
        self.root: Node | None = None

    def _locate(self, key):
        parent, node = None, self.root
        while node is not None and node.key != key:
            parent = node
            node = node.left if key < node.key else node.right
        return parent, node

    def _replace_child(self, parent, key, child):
        if parent is None:
            self.root = child
        elif key < parent.key:
            parent.left = child
        else:
            parent.right = child

    def _depth_first(self, order):
        result = []

        def visit(node):
            if node is None:
                return
            if order == "pre":
                result.append(node.key)
            visit(node.left)
            if order == "in":
                result.append(node.key)
            visit(node.right)
            if order == "post":
                result.append(node.key)

        visit(self.root)
        return result

    def _levels(self):
        if self.root is None:
            return
        queue = deque([(self.root, 0)])
        while queue:
            node, depth = queue.popleft()
            yield node, depth
            if node.left is not None:
                queue.append((node.left, depth + 1))
            if node.right is not None:
                queue.append((node.right, depth + 1))

    def insert(self, key: int) -> None:
        """Вставка ключа; повторная вставка существующего ключа игнорируется."""
        parent, node = self._locate(key)
        if node is None:
            self._replace_child(parent, key, Node(key))

    def search(self, key: int) -> bool:
        """Возвращает True, если ключ есть в дереве."""
        return self._locate(key)[1] is not None

    def delete(self, key: int) -> None:
        """Удаление ключа. Обработать три случая:

        1) лист — просто отцепить от родителя;
        2) один ребёнок — заменить узел его ребёнком;
        3) два ребёнка — заменить ключ преемником (минимум правого
           поддерева) и удалить преемника из правого поддерева.
        Отсутствующий ключ игнорируется.
        """
        parent, node = self._locate(key)
        if node is None:
            return
        if node.left is None or node.right is None:
            self._replace_child(parent, key, node.left or node.right)
            return
        successor_parent = node
        successor = node.right
        while successor.left is not None:
            successor_parent, successor = successor, successor.left
        self._replace_child(successor_parent, successor.key, successor.right)
        node.key = successor.key

    # -- Обходы --------------------------------------------------------------

    def in_order(self) -> list[int]:
        """Симметричный обход (лево — узел — право): рекурсивно."""
        return self._depth_first("in")

    def pre_order(self) -> list[int]:
        """Прямой обход (узел — лево — право): рекурсивно."""
        return self._depth_first("pre")

    def post_order(self) -> list[int]:
        """Обратный обход (лево — право — узел): рекурсивно."""
        return self._depth_first("post")

    def level_order(self) -> list[int]:
        """Обход в ширину по уровням: итеративно через очередь (deque)."""
        return [node.key for node, _ in self._levels()]

    # -- Характеристики дерева ----------------------------------------------

    def height(self) -> int:
        """Высота дерева: число рёбер на самом длинном пути от корня.

        Пустое дерево имеет высоту -1, дерево из одного узла — 0.
        """
        return max((depth for _, depth in self._levels()), default=-1)

    def size(self) -> int:
        """Число узлов в дереве."""
        return sum(1 for _ in self._levels())


# ---------------------------------------------------------------------------
# 2. Верификация: инвариант BST и сверка с эталоном (docs/ai-verification.md)
# ---------------------------------------------------------------------------


class SelfCheckError(Exception):
    """Нарушен контракт или инвариант реализации."""


def expect(condition: bool, message: str) -> None:
    """Явная проверка вместо assert: assert-ы исчезают при запуске python -O."""
    if not condition:
        raise SelfCheckError(message)


def build(keys) -> BST:
    """Дерево, полученное последовательной вставкой keys в пустое BST."""
    tree = BST()
    for k in keys:
        tree.insert(k)
    return tree


def expect_search(tree: BST, key: int, present: bool, where: str) -> None:
    """search(key) обязан вернуть именно True или False."""
    got = tree.search(key)
    expect(
        got is present, f"{where}: search({key}) вернул {got!r}, ожидалось {present}"
    )


TRAVERSALS = ("in_order", "pre_order", "post_order", "level_order")

# Деревья с известными обходами: идеальное дерево 4-2-6-1-3-5-7 (вставка по уровням)
# и пример лекции 5, где у узлов 10 и 14 по одному ребёнку.
KNOWN_TREES = {
    (4, 2, 6, 1, 3, 5, 7): {
        "in_order": [1, 2, 3, 4, 5, 6, 7],
        "pre_order": [4, 2, 1, 3, 6, 5, 7],
        "post_order": [1, 3, 2, 5, 7, 6, 4],
        "level_order": [4, 2, 6, 1, 3, 5, 7],
        "height": 2,
        "size": 7,
    },
    (8, 3, 10, 1, 6, 14, 4, 7, 13): {
        "in_order": [1, 3, 4, 6, 7, 8, 10, 13, 14],
        "pre_order": [8, 3, 1, 6, 4, 7, 10, 14, 13],
        "post_order": [1, 4, 7, 6, 3, 13, 14, 10, 8],
        "level_order": [8, 3, 10, 1, 6, 14, 4, 7, 13],
        "height": 3,
        "size": 9,
    },
}

# Включены случаи, когда у преемника есть правый ребёнок.
TWO_CHILDREN_CASES = [
    ((8, 3, 10, 1, 6, 14, 4, 7, 13), 3, [8, 4, 1, 6, 7, 10, 14, 13]),
    ((8, 3, 10, 1, 6, 14, 4, 7, 13), 6, [8, 3, 1, 7, 4, 10, 14, 13]),
    ((8, 3, 10, 1, 6, 14, 4, 7, 13), 8, [10, 3, 1, 6, 4, 7, 14, 13]),
    ((50, 30, 70, 60, 80, 65), 50, [60, 30, 70, 65, 80]),
    ((50, 30, 70, 60, 80, 65), 70, [50, 30, 80, 60, 65]),
]


def check_insert_search() -> None:
    """Поиск в пустом дереве, вставка, поиск есть/нет, повторная вставка."""
    tree = BST()
    expect_search(tree, 1, False, "пустое дерево")
    tree.insert(5)
    expect_search(tree, 5, True, "дерево из одного узла 5")
    expect_search(tree, 4, False, "дерево из одного узла 5")

    keys = [5, 2, 8, 1, 3, 9, 7]
    tree = build(keys)
    for k in range(11):
        expect_search(tree, k, k in keys, f"дерево из вставок {keys}")
    got = tree.in_order()
    expect(
        got == sorted(keys),
        f"in_order() после вставок {keys}: {got}, ожидалось {sorted(keys)}",
    )
    tree.insert(5)
    tree.insert(1)
    got = tree.in_order()
    expect(
        got == sorted(keys),
        f"повторная вставка 5 и 1 изменила дерево: in_order() = {got}",
    )


def check_traversals() -> None:
    """Четыре обхода: пустое дерево и деревья с известным ответом."""
    empty = BST()
    for name in TRAVERSALS:
        got = getattr(empty, name)()
        expect(not got, f"{name}() пустого дерева: {got}, ожидалось []")
    for keys, answer in KNOWN_TREES.items():
        tree = build(keys)
        for name in TRAVERSALS:
            got = getattr(tree, name)()
            expect(
                got == answer[name],
                f"{name}() дерева из вставок {list(keys)}: {got}, ожидалось {answer[name]}",
            )


def check_height_size() -> None:
    """Высота в рёбрах (пустое дерево -1, один узел 0) и число узлов."""
    cases = [("пустое дерево", (), -1, 0), ("один узел 5", (5,), 0, 1)]
    cases += [
        (f"дерево из вставок {list(keys)}", keys, answer["height"], answer["size"])
        for keys, answer in KNOWN_TREES.items()
    ]
    cases.append(
        ("ключи 1, 2, …, 50 по возрастанию (цепочка)", tuple(range(1, 51)), 49, 50)
    )
    for where, keys, height, size in cases:
        tree = build(keys)
        got_h, got_s = tree.height(), tree.size()
        expect(got_h == height, f"{where}: height() = {got_h}, ожидалось {height}")
        expect(got_s == size, f"{where}: size() = {got_s}, ожидалось {size}")


def check_delete() -> None:
    """Пустое дерево, лист, один ребёнок, корень с двумя детьми, отсутствующий и последний ключ."""
    tree = BST()
    tree.delete(1)  # удаление из пустого дерева не должно падать
    got = tree.in_order()
    expect(not got, f"delete(1) из пустого дерева: in_order() = {got}")

    keys = [5, 2, 8, 1, 3]
    tree = build(keys)
    left = set(keys)
    steps = [
        (1, "лист 1"),
        (2, "узел 2 с одним ребёнком"),
        (5, "корень 5 с двумя детьми"),
        (4, "отсутствующий ключ 4"),
        (3, "ключ 3"),
        (8, "последний ключ 8"),
    ]
    for k, what in steps:
        tree.delete(k)
        left.discard(k)
        where = f"дерево из вставок {keys}, удаление: {what}"
        got = tree.in_order()
        expect(
            got == sorted(left),
            f"{where}: in_order() = {got}, ожидалось {sorted(left)}",
        )
        expect_search(tree, k, False, where)
        for rest in left:
            expect_search(tree, rest, True, where)
    got_h, got_s = tree.height(), tree.size()
    expect(
        got_h == -1 and got_s == 0,
        f"после удаления всех ключей: height() = {got_h}, size() = {got_s}, ожидалось -1 и 0",
    )


def check_delete_two_children() -> None:
    """Проверить форму дерева после замены удалённого ключа преемником."""
    for keys, k, by_successor in TWO_CHILDREN_CASES:
        tree = build(keys)
        tree.delete(k)
        where = f"delete({k}) в дереве из вставок {list(keys)}"
        rest = sorted(set(keys) - {k})
        got = tree.in_order()
        expect(got == rest, f"{where}: in_order() = {got}, ожидалось {rest}")
        got = tree.pre_order()
        expect(
            got == by_successor,
            f"{where}: pre_order() = {got}, ожидалось {by_successor}",
        )


def check_against_reference(seed: int = 33) -> None:
    """Сверить случайные команды insert, delete и search с set и sorted."""
    chain = build(range(32))
    expect(
        chain.height() == 31 and chain.in_order() == list(range(32)),
        "Монотонные вставки должны образовать правую цепочку",
    )
    rng = random.Random(seed)
    for run in range(1, 101):
        tree = BST()
        etalon: set[int] = set()
        for step in range(1, rng.randint(1, 80) + 1):
            k = rng.randint(-30, 30)
            choice = rng.random()
            if choice < 0.45:
                tree.insert(k)
                etalon.add(k)
                op = f"insert({k})"
            elif choice < 0.75:
                tree.delete(k)
                etalon.discard(k)
                op = f"delete({k})"
            else:
                op = f"search({k})"
                expect_search(tree, k, k in etalon, f"прогон {run}, команда №{step}")
            # Инвариант BST: in-order даёт строго возрастающую последовательность ключей
            got = tree.in_order()
            expect(
                got == sorted(etalon),
                f"прогон {run}, команда №{step} {op}: "
                f"in_order() = {got}, эталон {sorted(etalon)}",
            )
        where = f"прогон {run}, итоговое дерево"
        for k in range(-30, 31):
            expect_search(tree, k, k in etalon, where)
        n = len(etalon)
        got = tree.size()
        expect(got == n, f"{where}: size() = {got}, эталон {n}")
        for name in TRAVERSALS[1:]:
            got = getattr(tree, name)()
            expect(
                sorted(got) == sorted(etalon),
                f"{where}: {name}() содержит не те ключи: {got}",
            )
        got = tree.height()
        low, high = (-1, -1) if n == 0 else (n.bit_length() - 1, n - 1)
        expect(
            low <= got <= high,
            f"{where}: height() = {got} при {n} узлах, возможно от {low} до {high}",
        )


def self_check(seed: int = 33) -> None:
    """Все проверки по разделам; при любой ошибке замеры не выполняются."""
    checks = (
        ("вставка и поиск", check_insert_search),
        ("обходы", check_traversals),
        ("высота и размер", check_height_size),
        ("удаление", check_delete),
        ("удаление узла с двумя детьми", check_delete_two_children),
        ("сверка с эталоном set/sorted", partial(check_against_reference, seed)),
    )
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
        raise SystemExit(
            f"self_check: не пройдено разделов — {failed}; "
            f"замеры выполняются только после всех проверок."
        )
    print("self_check: OK")


# ---------------------------------------------------------------------------
# 3. Бенчмарк: поиск в BST против поиска в списке (docs/reproducibility.md)
# ---------------------------------------------------------------------------

SIZES = [1_000, 3_000, 10_000, 30_000, 100_000]
REPEATS = 5
QUERIES = 1_000  # число поисков на один замер


def bench(fn) -> float:
    """Медиана времени выполнения fn() по REPEATS запускам, с прогревом."""
    fn()  # прогрев — не учитывается
    times = []
    for _ in range(REPEATS):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


def run_benchmarks(seed: int) -> None:
    """Сравнение времени QUERIES поисков в BST и в списке (оператор in)."""
    rng = random.Random(seed)
    rows = []
    print(f"{'n':>8} {'h(BST)':>7} {'t_bst, c':>10} {'t_list, c':>10}")
    for n in SIZES:
        keys = rng.sample(range(10 * n), n)  # случайные ключи без повторов
        queries = [rng.randint(0, 10 * n) for _ in range(QUERIES)]
        tree = BST()
        for k in keys:
            tree.insert(k)

        def search_bst(tree=tree, queries=queries) -> None:
            for q in queries:
                tree.search(q)

        def search_list(keys=keys, queries=queries) -> None:
            for q in queries:
                _ = q in keys  # линейный поиск для сравнения

        bst_time = bench(search_bst)
        list_time = bench(search_list)
        print(f"{n:>8} {tree.height():>7} {bst_time:>10.6f} {list_time:>10.6f}")
        rows.extend(
            [
                ("Поиск", "BST", n, bst_time),
                ("Поиск", "Список", n, list_time),
            ]
        )

    line_chart("lab05_time", rows, 3, "Число ключей n", "Время серии, с")
    line_chart(
        "lab05_bst_log_n",
        [
            (group, label, log2(n), seconds)
            for group, label, n, seconds in rows
            if label == "BST"
        ],
        3,
        "log₂ n",
        "Время серии, с",
        log_x=False,
        log_y=False,
    )


def main() -> None:
    """Запустить проверки и эксперимент для выбранного варианта."""
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--variant", type=int, required=True, help="номер варианта")
    args = ap.parse_args()
    seed = 30 + args.variant  # seed по варианту — см. docs/reproducibility.md
    random.seed(seed)
    self_check(seed)
    run_benchmarks(seed)


def demo() -> None:
    """Проверки и короткий пример для показа на защите."""
    self_check()
    keys = [5, 3, 8, 6, 9, 7]
    tree = build(keys)
    print(f"Вставили: {keys}, высота: {tree.height()}")
    print(f"Поиск 7: {tree.search(7)}")
    tree.delete(5)
    print(f"Удалили 5, обход по возрастанию: {tree.in_order()}")
    print(f"Обход по уровням: {tree.level_order()}")


if __name__ == "__main__":
    if sys.argv[1:]:
        main()
    else:
        demo()
