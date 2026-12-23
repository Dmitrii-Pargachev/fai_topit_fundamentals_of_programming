"""Задание 3. Генераторы и ленивый конвейер обработки измерений."""

import time
import tracemalloc
from collections import deque
from collections.abc import Iterable, Iterator


def read_measurements(lines: Iterable[str]) -> Iterator[float]:
    """Преобразует непустые строки в вещественные числа."""
    for line in lines:
        text = line.strip()
        if text:
            yield float(text)


def filter_range(values: Iterable[float], minimum: float, maximum: float) -> Iterator[float]:
    """Пропускает только значения из закрытого диапазона [minimum, maximum]."""
    if minimum > maximum:
        raise ValueError(f"minimum ({minimum}) больше maximum ({maximum})")
    for value in values:
        if minimum <= value <= maximum:
            yield value


def moving_average(values: Iterable[float], window_size: int) -> Iterator[float]:
    """Выдаёт скользящее среднее для окна размера window_size.

    Окно хранится в deque(maxlen=window_size): в памяти всегда только
    последние window_size значений. Некорректный размер окна приводит
    к ValueError при первом обращении к генератору (тело генератора
    начинает выполняться только на первом next()).
    """
    if not isinstance(window_size, int) or isinstance(window_size, bool):
        raise TypeError("window_size должен быть целым числом")
    if window_size <= 0:
        raise ValueError(f"window_size должен быть положительным, получено {window_size}")
    window: deque[float] = deque(maxlen=window_size)
    for value in values:
        window.append(value)
        if len(window) == window_size:
            yield sum(window) / window_size


def take(n: int, iterable: Iterable) -> Iterator:
    """Выдаёт первые n элементов и не читает из источника лишнего."""
    if n < 0:
        raise ValueError("n не может быть отрицательным")
    iterator = iter(iterable)
    for _ in range(n):
        try:
            item = next(iterator)
        except StopIteration:
            return
        yield item


def drop(n: int, iterable: Iterable) -> Iterator:
    """Пропускает первые n элементов и выдаёт остальные."""
    if n < 0:
        raise ValueError("n не может быть отрицательным")
    iterator = iter(iterable)
    for _ in range(n):
        try:
            next(iterator)
        except StopIteration:
            return
    yield from iterator


def batch(iterable: Iterable, size: int) -> Iterator[list]:
    """Группирует элементы в пакеты по size штук (последний может быть короче).

    В памяти одновременно живёт только один пакет, а не весь источник.
    """
    if size <= 0:
        raise ValueError("size должен быть положительным")
    chunk: list = []
    for item in iterable:
        chunk.append(item)
        if len(chunk) == size:
            yield chunk
            chunk = []
    if chunk:
        yield chunk


def build_pipeline(lines: Iterable[str], minimum: float, maximum: float,
                   window_size: int) -> Iterator[float]:
    """Строки -> числа -> фильтрация диапазона -> скользящее среднее."""
    numbers = read_measurements(lines)
    in_range = filter_range(numbers, minimum, maximum)
    return moving_average(in_range, window_size)


def eager_pipeline(lines: Iterable[str], minimum: float, maximum: float,
                   window_size: int) -> list[float]:
    """Нелениво: на каждом этапе создаётся новый полный список (для сравнения)."""
    numbers = list(read_measurements(lines))
    in_range = list(filter_range(numbers, minimum, maximum))
    return list(moving_average(in_range, window_size))


def synthetic_lines(count: int) -> Iterator[str]:
    """Лениво генерирует count строк-измерений; после каждой пятой идёт пустая строка."""
    for i in range(count):
        yield str((i * 7) % 100)
        if i % 5 == 4:
            yield ""


def peak_memory(function, *args) -> tuple[object, float]:
    """Выполняет function(*args) и возвращает (результат, пик памяти в КБ)."""
    tracemalloc.start()
    result = function(*args)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return result, peak / 1024


def demo_pipeline() -> None:
    """Конвейер на тестовых данных из задания."""
    raw_lines = ["10.0", "", "12.5", "100.0", "11.5", "13.0", "9.5"]
    snapshot = list(raw_lines)

    print("Этапы по отдельности:")
    print("  числа  :", list(read_measurements(raw_lines)))
    print("  фильтр :", list(filter_range(read_measurements(raw_lines), 9.0, 15.0)))
    pipeline = build_pipeline(raw_lines, 9.0, 15.0, 2)
    print("Тип конвейера:", type(pipeline).__name__)
    first_two = [next(pipeline), next(pipeline)]
    print("Первые два значения через next():", first_two)
    rest = list(pipeline)
    print("Оставшиеся значения (list):      ", rest)
    print("Повторный обход исчерпанного:    ", list(pipeline))
    try:
        next(pipeline)
    except StopIteration:
        print("next() на исчерпанном генераторе -> StopIteration")
    new_pipeline = build_pipeline(raw_lines, 9.0, 15.0, 2)
    print("Новый конвейер, полный результат:", list(new_pipeline))
    assert first_two + rest == list(build_pipeline(raw_lines, 9.0, 15.0, 2))
    assert raw_lines == snapshot
    print("Исходный список не изменился:", raw_lines == snapshot)

    print("\nЛенивость: ничего не вычисляется до первого next()")
    def noisy_lines():
        for line in raw_lines:
            print("   прочитана строка", repr(line))
            yield line
    lazy = build_pipeline(noisy_lines(), 9.0, 15.0, 2)
    print("   конвейер создан, строки ещё не читались")
    print("   первое значение:", next(lazy))

    print("\nНекорректное окно:")
    for bad in (0, -3, 2.5):
        try:
            next(moving_average([1.0, 2.0], bad))
        except (ValueError, TypeError) as error:
            print(f"   window_size={bad!r} -> {type(error).__name__}: {error}")
    try:
        next(filter_range([1.0], 5.0, 1.0))
    except ValueError as error:
        print("   filter_range(5.0, 1.0) ->", type(error).__name__ + ":", error)


def demo_comprehensions() -> None:
    """Включения и генераторное выражение."""
    squares = [x * x for x in range(1, 21) if x % 2 == 0]
    words = ["alpha", "", "be", "gamma", "", "pi", "delta"]
    lengths = {len(word) for word in words if word}
    square_map = {n: n * n for n in range(1, 11)}
    print("квадраты чётных от 1 до 20:", squares)
    print("множество длин строк      :", lengths, "из", words)
    print("словарь число: квадрат    :", square_map)
    total = sum(x * x for x in range(1_000_000))
    print("сумма квадратов range(1_000_000) генераторным выражением:", total)
    genexp = (x * x for x in range(3))
    print("тип генераторного выражения:", type(genexp).__name__, "| list:", list(genexp),
          "| повторно:", list(genexp))

    def with_list():
        return sum([x * x for x in range(1_000_000)])

    def with_generator():
        return sum(x * x for x in range(1_000_000))

    for name, function in (("sum([... for ...]) ", with_list),
                           ("sum(... for ...)   ", with_generator)):
        started = time.perf_counter()
        _, peak = peak_memory(function)
        elapsed = time.perf_counter() - started
        print(f"{name} пик памяти: {peak:10.2f} КБ, время (с tracemalloc): {elapsed:.3f} с")


def demo_extensions() -> None:
    """take / drop / batch и их связка с конвейером."""
    print("take(3, range(10)) :", list(take(3, range(10))))
    print("drop(7, range(10)) :", list(drop(7, range(10))))
    print("batch(range(7), 3) :", list(batch(range(7), 3)))
    print("take(5, [1, 2])    :", list(take(5, [1, 2])))
    source = iter(range(10))
    print("take(3, source)    :", list(take(3, source)), "| следующий элемент источника:", next(source))
    assert list(take(0, range(5))) == []
    assert list(drop(0, range(3))) == [0, 1, 2]
    assert list(batch([], 3)) == []
    # бесконечный источник: take не пытается его «съесть»
    def endless():
        n = 0
        while True:
            yield n
            n += 1
    print("take(4, бесконечный):", list(take(4, endless())))

    lines = synthetic_lines(60)
    pipeline = build_pipeline(lines, 10.0, 90.0, 3)
    batches = batch(take(10, drop(2, pipeline)), 4)
    for number, chunk in enumerate(batches, start=1):
        print(f"пакет {number}:", [round(value, 2) for value in chunk])


def demo_memory() -> None:
    """Сравнение пиковой памяти ленивого и «списочного» конвейера."""
    count = 100_000
    # Диапазон 0..100 пропускает все значения, чтобы на каждом этапе было ~100 000 чисел.
    lazy_result, lazy_peak = peak_memory(
        lambda: sum(build_pipeline(synthetic_lines(count), 0.0, 100.0, 5)))
    eager_result, eager_peak = peak_memory(
        lambda: sum(eager_pipeline(synthetic_lines(count), 0.0, 100.0, 5)))
    numbers = list(read_measurements(synthetic_lines(count)))
    in_range = list(filter_range(numbers, 0.0, 100.0))
    averages = list(moving_average(in_range, 5))
    print(f"Размеры списков по этапам: числа={len(numbers)}, "
          f"после фильтра={len(in_range)}, скользящее среднее={len(averages)}")
    print(f"ленивый конвейер:  пик {lazy_peak:10.2f} КБ, сумма {lazy_result:.2f}")
    print(f"списки на этапах:  пик {eager_peak:10.2f} КБ, сумма {eager_result:.2f}")
    print(f"отношение пиков: {eager_peak / lazy_peak:.0f}")
    assert abs(lazy_result - eager_result) < 1e-6


if __name__ == "__main__":
    print("=== Конвейер ===")
    demo_pipeline()
    print("\n=== Включения и генераторное выражение ===")
    demo_comprehensions()
    print("\n=== take / drop / batch ===")
    demo_extensions()
    print("\n=== Память: ленивый конвейер против списков ===")
    demo_memory()
