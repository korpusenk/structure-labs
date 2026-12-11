"""Таблицы измерений и графики для отчётов."""

import csv
import os
from pathlib import Path


def output_dir() -> Path:
    """Найти или создать каталог для результатов."""
    path = Path(os.environ.get("LAB_OUTPUT", "results"))
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_table(name, columns, rows):
    """Записать результаты эксперимента в CSV."""
    path = output_dir() / f"{name}.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(columns)
        writer.writerows(rows)
    print(f"Таблица: {path}")


def line_chart(name, rows, y_index, x_label, y_label, *, log_x=True, log_y=True):
    """Построить по панели на каждую группу рядов и сохранить рисунок."""
    import matplotlib.pyplot as plt

    groups = {}
    for row in rows:
        group, label, x = row[:3]
        groups.setdefault(group, {}).setdefault(label, []).append((x, row[y_index]))

    columns = 2 if len(groups) in (2, 4) else min(3, len(groups))
    nrows = (len(groups) + columns - 1) // columns
    figure, axes = plt.subplots(
        nrows, columns, squeeze=False, figsize=(4.5 * columns, 3.4 * nrows)
    )
    for ax, (group, series) in zip(axes.flat, groups.items()):
        for label, points in series.items():
            x, y = zip(*sorted(points))
            ax.plot(x, y, marker="o", label=label)
        if log_x:
            ax.set_xscale("log")
        if log_y:
            ax.set_yscale("log")
        ax.set(title=group, xlabel=x_label, ylabel=y_label)
        ax.grid(True, alpha=0.25)
        ax.legend(fontsize="small")
    for ax in list(axes.flat)[len(groups) :]:
        ax.set_visible(False)
    figure.tight_layout()
    figure.savefig(output_dir() / f"{name}.png", dpi=120)
    plt.close(figure)
