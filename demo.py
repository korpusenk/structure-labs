"""Быстрая проверка всех лабораторных без установки дополнительных пакетов."""

import importlib


def main() -> None:
    for number in range(1, 9):
        print(f"\n=== Лабораторная {number} ===", flush=True)
        lab = importlib.import_module(f"lab{number:02d}")
        lab.demo()
    print("\nВсе 8 лабораторных прошли быструю проверку.")


if __name__ == "__main__":
    main()
