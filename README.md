# Структуры данных и алгоритмы

Лабораторные работы 1–8, вариант 3.

| № | Тема | Решение | Результаты | Отчёт |
|---|---|---|---|---|
| 1 | Анализ сложности | [Код](lab01.py) | [Замеры](results/lab01.txt) | [Отчёт](reports/lab01.md) |
| 2 | Рекурсия, массив, стек и дек | [Код](lab02.py) | [Замеры](results/lab02.txt) | [Отчёт](reports/lab02.md) |
| 3 | Простые сортировки и QuickSort | [Код](lab03.py) | [Замеры](results/lab03.csv) | [Отчёт](reports/lab03.md) |
| 4 | Слияние, подсчёт, поразрядная сортировка и куча | [Код](lab04.py) | [Замеры](results/lab04.csv) | [Отчёт](reports/lab04.md) |
| 5 | Бинарное дерево поиска | [Код](lab05.py) | [Замеры](results/lab05.txt) | [Отчёт](reports/lab05.md) |
| 6 | Поиск в массиве | [Код](lab06.py) | [Замеры](results/lab06.csv) | [Отчёт](reports/lab06.md) |
| 7 | Поиск подстроки | [Код](lab07.py) | [Замеры](results/lab07.csv) | [Отчёт](reports/lab07.md) |
| 8 | Хеш-таблица | [Код](lab08.py) | [Замеры](results/lab08.csv) | [Отчёт](reports/lab08.md) |

Графики доступны в отчётах.

## Запуск лабораторных 5–8

Из корня репозитория в окружении с Python 3.10+ установи зависимости.

```bash
python -m pip install -r requirements.txt
```

Команда `python demo.py` запускает быстрые проверки и примеры всех работ. Для одной работы запусти соответствующий файл без аргументов, например `python lab05.py`.

Полные эксперименты варианта 3 с seed 33 запускаются следующими командами. ЛР 7 проверяет вариант по паспорту сгенерированных текстов.

```bash
python lab05.py --variant 3 > results/lab05.txt
python lab06.py --variant 3
python scripts/generate_data.py --variant 3 --only texts --out data/texts
python lab07.py --variant 3 --data data/texts
python lab08.py --variant 3
```

Таблицы и графики записываются в `results/`. Чтобы сохранить результаты повторного запуска в другом каталоге, укажи переменную окружения `LAB_OUTPUT` и направь вывод ЛР 5 в отдельный файл.

Заготовки и генератор данных — кафедра «Программная инженерия» МТУСИ, 2026. [Материалы курса и лицензия CC BY 4.0](https://github.com/mel0d1an/data-structures-and-algorithms/blob/f2be05cc1e1a973896c29176df574b875e25b7cf/LICENSE.md)
