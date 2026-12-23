"""Задание 1. Протокол итерации: iter(), next(), StopIteration."""

from task_2 import StepRange


def consume(iterable) -> list:
    """Собирает элементы iterable, вручную используя iter() и next()."""
    iterator = iter(iterable)
    result = []
    while True:
        try:
            item = next(iterator)
        except StopIteration:
            break
        result.append(item)
    return result


def my_enumerate(iterable, start=0):
    """Упрощённый аналог enumerate(): выдаёт пары (номер, элемент)."""
    index = start
    for item in iterable:
        yield index, item
        index += 1


def my_zip(first, second):
    """Упрощённый аналог zip() для двух источников.

    Завершается, когда закончился самый короткий из них.
    """
    first_iterator = iter(first)
    second_iterator = iter(second)
    while True:
        try:
            a = next(first_iterator)
        except StopIteration:
            return
        try:
            b = next(second_iterator)
        except StopIteration:
            return
        yield a, b


def demo_protocol() -> None:
    """Исследование кода из задания."""
    values = [10, 20, 30]
    iterator = iter(values)

    print(iterator is values)
    print(iter(iterator) is iterator)
    print(next(iterator))
    print(next(iterator))
    print(next(iterator))
    # print(next(iterator))  # StopIteration — строка закомментирована намеренно

    # Фиксируем исключение, которое вызвал бы четвёртый next():
    try:
        next(iterator)
    except StopIteration as error:
        print("4-й next() ->", type(error).__name__, "| args:", error.args)
    try:
        next(iterator)
    except StopIteration:
        print("после исчерпания next() снова -> StopIteration (итератор не «оживает»)")


def demo_consume() -> None:
    """Проверка consume() на разных источниках."""
    print("список :", consume([1, 2, 3]))
    print("кортеж :", consume((4, 5, 6)))
    print("строка :", consume("abc"))
    print("range  :", consume(range(3)))
    partly = iter([1, 2, 3, 4, 5])
    next(partly)
    next(partly)
    print("частично использованный итератор (съели 1 и 2):", consume(partly))
    print("он же после consume:", consume(partly))
    assert consume([1, 2, 3]) == [1, 2, 3]
    assert consume("abc") == ["a", "b", "c"]
    assert consume(range(3)) == [0, 1, 2]
    assert consume([]) == []


def demo_repeat_traversal() -> None:
    """Повторный обход списка и его итератора."""
    values = [1, 2, 3]
    print("список, обход 1:", consume(values))
    print("список, обход 2:", consume(values))
    iterator = iter(values)
    print("итератор, обход 1:", consume(iterator))
    print("итератор, обход 2:", consume(iterator))


def demo_enumerate_zip() -> None:
    """my_enumerate() и my_zip() на разных видах итерируемых объектов."""
    generator = (x * x for x in range(4))
    print("my_enumerate(список, start=1):", list(my_enumerate(["a", "b", "c"], start=1)))
    print("my_enumerate(строка)         :", list(my_enumerate("xy")))
    print("my_enumerate(генератор)      :", list(my_enumerate(generator)))
    print("my_enumerate(StepRange)      :", list(my_enumerate(StepRange(10, 0, -4))))
    print("my_zip(список, строка)       :", list(my_zip([1, 2, 3], "ab")))
    print("my_zip(строка, список)       :", list(my_zip("ab", [1, 2, 3])))
    print("my_zip(генератор, StepRange) :",
          list(my_zip((x for x in "abcdef"), StepRange(0, 9, 3))))
    print("my_zip(StepRange, StepRange) :",
          list(my_zip(StepRange(1, 4), StepRange(10, 0, -5))))
    # Сверка со встроенными функциями
    assert list(my_enumerate("abc", 5)) == list(enumerate("abc", 5))
    assert list(my_zip([1, 2, 3], "ab")) == list(zip([1, 2, 3], "ab"))
    assert list(my_zip([], [1, 2])) == []
    # my_zip не должен съедать лишний элемент у второго источника, когда первый кончился
    first, second = iter([1]), iter([10, 20, 30])
    print("zip на разной длине:", list(my_zip(first, second)),
          "| остаток второго:", consume(second))


if __name__ == "__main__":
    print("=== Протокол итерации ===")
    demo_protocol()
    print("\n=== consume() ===")
    demo_consume()
    print("\n=== Повторный обход ===")
    demo_repeat_traversal()
    print("\n=== my_enumerate() и my_zip() ===")
    demo_enumerate_zip()
