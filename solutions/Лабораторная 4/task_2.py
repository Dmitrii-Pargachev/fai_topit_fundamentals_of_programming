"""Задание 2. Собственный итератор: StepRange и StepRangeIterator."""

import sys
import time
import tracemalloc
from collections.abc import Iterator


class StepRangeIterator:
    """Итератор по StepRange: хранит только текущее состояние обхода."""

    def __init__(self, start: int, stop: int, step: int) -> None:
        """Запоминает границы обхода и текущую позицию."""
        self._current = start
        self._stop = stop
        self._step = step

    @property
    def current(self) -> int:
        """Значение, которое будет выдано следующим вызовом next()."""
        return self._current

    def __iter__(self) -> "StepRangeIterator":
        """Итератор возвращает самого себя."""
        return self

    def __next__(self) -> int:
        """Возвращает очередное число или возбуждает StopIteration."""
        if self._step > 0:
            finished = self._current >= self._stop
        else:
            finished = self._current <= self._stop
        if finished:
            raise StopIteration
        value = self._current
        self._current += self._step
        return value


class StepRange:
    """Последовательность целых чисел с произвольным ненулевым шагом.

    Значения не хранятся: объект помнит только start, stop и step.
    """

    def __init__(self, start: int, stop: int, step: int = 1) -> None:
        """Создаёт диапазон [start, stop) с шагом step (step != 0)."""
        for name, value in (("start", start), ("stop", stop), ("step", step)):
            if not isinstance(value, int) or isinstance(value, bool):
                raise TypeError(f"{name} должен быть целым числом, получено {value!r}")
        if step == 0:
            raise ValueError("Шаг step не может быть равен нулю: обход был бы бесконечным")
        self._start = start
        self._stop = stop
        self._step = step

    @property
    def start(self) -> int:
        """Начало диапазона."""
        return self._start

    @property
    def stop(self) -> int:
        """Конец диапазона (не включается)."""
        return self._stop

    @property
    def step(self) -> int:
        """Шаг диапазона."""
        return self._step

    def __iter__(self) -> Iterator[int]:
        """Каждый вызов создаёт НОВЫЙ независимый итератор."""
        return StepRangeIterator(self._start, self._stop, self._step)

    def __len__(self) -> int:
        """Число элементов, вычисленное формулой без перебора."""
        if self._step > 0:
            span = self._stop - self._start
            return max(0, (span + self._step - 1) // self._step)
        span = self._start - self._stop
        return max(0, (span - self._step - 1) // (-self._step))

    def __contains__(self, value: object) -> bool:
        """Проверка принадлежности за O(1): две проверки границ и остаток."""
        if not isinstance(value, int) or isinstance(value, bool):
            return False
        if self._step > 0:
            in_bounds = self._start <= value < self._stop
        else:
            in_bounds = self._stop < value <= self._start
        return in_bounds and (value - self._start) % self._step == 0

    def __repr__(self) -> str:
        """Однозначное представление, из которого объект можно воссоздать."""
        return f"StepRange({self._start}, {self._stop}, {self._step})"


class SharedStateRange:
    """ПЛОХОЙ пример: __iter__ всегда возвращает один и тот же итератор.

    Нужен только для эксперимента из вопроса 2 — в реальном коде так делать нельзя.
    """

    def __init__(self, start: int, stop: int, step: int = 1) -> None:
        """Создаёт диапазон и единственный общий итератор."""
        self._shared = StepRangeIterator(start, stop, step)

    def __iter__(self) -> StepRangeIterator:
        """Возвращает ОДИН И ТОТ ЖЕ итератор при каждом вызове."""
        return self._shared


def contains_by_traversal(numbers: StepRange, target: int) -> tuple[bool, int]:
    """Проверка через явный перебор. Возвращает (найдено, число шагов)."""
    steps = 0
    for item in numbers:
        steps += 1
        if item == target:
            return True, steps
    return False, steps


def demo_basic_cases() -> None:
    """Базовые сценарии и граничные случаи из задания."""
    numbers = StepRange(2, 11, 3)
    print("list(StepRange(2, 11, 3)) =", list(numbers))
    print("повторный обход          =", list(numbers))
    print("list(StepRange(0, 5, 1))  =", list(StepRange(0, 5, 1)))
    print("list(StepRange(5, 0, -1)) =", list(StepRange(5, 0, -1)))
    print("list(StepRange(0, 0, 1))  =", list(StepRange(0, 0, 1)))
    print("list(StepRange(0, 5, -1)) =", list(StepRange(0, 5, -1)))
    assert list(StepRange(2, 11, 3)) == [2, 5, 8]
    assert list(StepRange(5, 0, -1)) == [5, 4, 3, 2, 1]
    assert list(StepRange(0, 0, 1)) == []
    assert list(StepRange(0, 5, -1)) == []
    try:
        StepRange(0, 10, 0)
    except ValueError as error:
        print("StepRange(0, 10, 0) ->", type(error).__name__ + ":", error)


def demo_independent_iterators() -> None:
    """Два итератора одного объекта не влияют друг на друга."""
    numbers = StepRange(10, 40, 10)
    first, second = iter(numbers), iter(numbers)
    print("Шаг | вызов        | значение | first.current | second.current")
    print("  0 | (старт)      |    -     | %13d | %14d" % (first.current, second.current))
    plan = [("first", first), ("second", second), ("first", first),
            ("first", first), ("second", second)]
    for number, (name, iterator) in enumerate(plan, start=1):
        try:
            value = str(next(iterator))
        except StopIteration:
            value = "Stop"
        print("%3d | next(%-6s) | %8s | %13d | %14d"
              % (number, name, value, first.current, second.current))
    print("iter(numbers) is iter(numbers):", iter(numbers) is iter(numbers))


def demo_extensions() -> None:
    """__len__, __contains__, __repr__ и сравнение числа операций."""
    numbers = StepRange(2, 11, 3)
    print("repr:", repr(numbers), "| len:", len(numbers))
    print("8 in numbers:", 8 in numbers, "| 9 in numbers:", 9 in numbers,
          "| 11 in numbers:", 11 in numbers)
    for sample in (StepRange(0, 5, 1), StepRange(5, 0, -1), StepRange(0, 0, 1),
                   StepRange(0, 5, -1), StepRange(2, 11, 3), StepRange(10, -1, -4)):
        assert len(sample) == len(list(sample)), sample
        assert all(x in sample for x in sample)
        assert (-1 not in sample) and (100 not in sample)
    big = StepRange(0, 10_000_000, 3)
    target = 9_999_999
    started = time.perf_counter()
    found_fast = target in big
    fast_time = time.perf_counter() - started
    started = time.perf_counter()
    found_slow, steps = contains_by_traversal(big, target)
    slow_time = time.perf_counter() - started
    print(f"Диапазон: {big!r}, элементов: {len(big)}, ищем {target}")
    print(f"__contains__: {found_fast}, операций: 3 (2 сравнения + остаток), "
          f"время {fast_time * 1e6:.1f} мкс")
    print(f"перебор:      {found_slow}, шагов: {steps}, время {slow_time:.3f} с")


def demo_memory() -> None:
    """Память StepRange не зависит от числа элементов."""
    for size in (10, 1_000_000, 100_000_000):
        print(f"StepRange(0, {size}, 1): sys.getsizeof = "
              f"{sys.getsizeof(StepRange(0, size, 1))} байт, len = {len(StepRange(0, size, 1))}")
    tracemalloc.start()
    materialized = list(StepRange(0, 100_000, 1))
    _, peak_list = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    tracemalloc.start()
    lazy = StepRange(0, 100_000, 1)
    _, peak_lazy = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"tracemalloc, 100 000 элементов: list -> пик {peak_list / 1024:.2f} КБ, "
          f"StepRange -> пик {peak_lazy / 1024:.2f} КБ")
    assert len(materialized) == len(lazy)


def demo_bad_design() -> None:
    """Что будет, если __iter__() возвращает один общий изменяемый итератор."""
    bad = SharedStateRange(0, 4)
    print("iter(bad) is iter(bad):", iter(bad) is iter(bad))
    print("первый обход  list(bad):", list(bad))
    print("второй обход  list(bad):", list(bad), " <- пусто, итератор уже исчерпан")
    bad = SharedStateRange(0, 3)
    pairs = [(a, b) for a in bad for b in bad]
    print("вложенные циклы for a in bad: for b in bad ->", pairs)
    good = StepRange(0, 3)
    pairs = [(a, b) for a in good for b in good]
    print("то же для StepRange (всего", len(pairs), "пар)       ->", pairs)


if __name__ == "__main__":
    print("=== Базовые случаи ===")
    demo_basic_cases()
    print("\n=== Два независимых итератора ===")
    demo_independent_iterators()
    print("\n=== __len__, __contains__, __repr__ ===")
    demo_extensions()
    print("\n=== Память ===")
    demo_memory()
    print("\n=== Плохой дизайн: общий итератор ===")
    demo_bad_design()
