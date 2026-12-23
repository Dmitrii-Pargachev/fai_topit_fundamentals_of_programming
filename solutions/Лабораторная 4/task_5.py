"""Задание 5. Расширяемый журнал учебного курса."""

import statistics
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable, Iterator
from datetime import datetime, timedelta

from task_4 import Course, Student, Submission


class CourseEvent(ABC):
    """Абстрактное событие курса: общий интерфейс для всех видов событий."""

    def __init__(self, created_at: datetime | None = None) -> None:
        """Запоминает время создания (по умолчанию — текущее)."""
        self._created_at = created_at if created_at is not None else datetime.now()

    @property
    def created_at(self) -> datetime:
        """Время создания события."""
        return self._created_at

    @property
    @abstractmethod
    def student_id(self) -> str:
        """Идентификатор студента, к которому относится событие."""

    @abstractmethod
    def describe(self) -> str:
        """Короткое текстовое описание события."""


class SubmissionEvent(CourseEvent):
    """Сдача лабораторной работы (хранит объект Submission из задания 4)."""

    def __init__(self, submission: Submission, created_at: datetime | None = None) -> None:
        """Создаёт событие сдачи."""
        super().__init__(created_at)
        self._submission = submission

    @property
    def student_id(self) -> str:
        """Идентификатор студента."""
        return self._submission.student_id

    @property
    def submission(self) -> Submission:
        """Сданная работа (неизменяемый объект)."""
        return self._submission

    @property
    def score(self) -> float:
        """Результат работы."""
        return self._submission.score

    def describe(self) -> str:
        """Описание сдачи."""
        s = self._submission
        return (f"{s.student_id} сдал {s.laboratory_id}, попытка {s.attempt}, "
                f"балл {s.score:.1f}")


class AttendanceEvent(CourseEvent):
    """Посещение (или пропуск) занятия."""

    def __init__(self, student_id: str, lesson: str, present: bool = True,
                 created_at: datetime | None = None) -> None:
        """Создаёт событие посещаемости."""
        super().__init__(created_at)
        self._student_id = student_id
        self._lesson = lesson
        self._present = present

    @property
    def student_id(self) -> str:
        """Идентификатор студента."""
        return self._student_id

    @property
    def present(self) -> bool:
        """Присутствовал ли студент."""
        return self._present

    def describe(self) -> str:
        """Описание посещения."""
        status = "присутствовал" if self._present else "отсутствовал"
        return f"{self._student_id} {status} на занятии «{self._lesson}»"


class CommentEvent(CourseEvent):
    """Текстовая обратная связь преподавателя."""

    def __init__(self, student_id: str, author: str, text: str,
                 created_at: datetime | None = None) -> None:
        """Создаёт событие-комментарий."""
        super().__init__(created_at)
        self._student_id = student_id
        self._author = author
        self._text = text

    @property
    def student_id(self) -> str:
        """Идентификатор студента."""
        return self._student_id

    def describe(self) -> str:
        """Описание комментария."""
        return f"{self._author} -> {self._student_id}: «{self._text}»"


class DeadlineEvent(CourseEvent):
    """Установленный срок сдачи (добавлен позже, render_timeline не менялся)."""

    def __init__(self, student_id: str, laboratory_id: str, due: datetime,
                 created_at: datetime | None = None) -> None:
        """Создаёт событие о сроке сдачи."""
        super().__init__(created_at)
        self._student_id = student_id
        self._laboratory_id = laboratory_id
        self._due = due

    @property
    def student_id(self) -> str:
        """Идентификатор студента."""
        return self._student_id

    @property
    def due(self) -> datetime:
        """Срок сдачи."""
        return self._due

    def describe(self) -> str:
        """Описание срока."""
        return (f"{self._student_id}: срок сдачи {self._laboratory_id} "
                f"до {self._due:%d.%m.%Y %H:%M}")


class CourseJournal:
    """Журнал событий курса: хранит события в порядке добавления."""

    def __init__(self, events: Iterable[CourseEvent] = ()) -> None:
        """Создаёт журнал, при желании сразу с набором событий."""
        self._events: list[CourseEvent] = []
        for event in events:
            self.add(event)

    def add(self, event: CourseEvent) -> None:
        """Добавляет событие в конец журнала."""
        if not isinstance(event, CourseEvent):
            raise TypeError(f"Ожидался CourseEvent, получено {type(event).__name__}")
        self._events.append(event)

    def __len__(self) -> int:
        """Количество событий."""
        return len(self._events)

    def __iter__(self) -> Iterator[CourseEvent]:
        """Обход событий в порядке добавления."""
        return iter(tuple(self._events))

    def __getitem__(self, index: int | slice) -> "CourseEvent | CourseJournal":
        """Индекс даёт событие, срез — новый журнал (список изнутри не отдаётся)."""
        if isinstance(index, slice):
            return CourseJournal(self._events[index])
        return self._events[index]

    def events_for_student(self, student_id: str) -> Iterator[CourseEvent]:
        """Лениво выдаёт события одного студента."""
        for event in self._events:
            if event.student_id == student_id:
                yield event

    def events_by_type(self, event_type: type[CourseEvent]) -> Iterator[CourseEvent]:
        """Лениво выдаёт события заданного типа (включая его наследников)."""
        for event in self._events:
            if isinstance(event, event_type):
                yield event

    def summary(self) -> dict:
        """Агрегированные данные; внутренний список наружу не попадает."""
        by_type: dict[str, int] = {}
        per_student: dict[str, int] = {}
        for event in self._events:
            name = type(event).__name__
            by_type[name] = by_type.get(name, 0) + 1
            per_student[event.student_id] = per_student.get(event.student_id, 0) + 1
        return {"total": len(self._events), "by_type": by_type, "per_student": per_student}

    def __str__(self) -> str:
        """Человекочитаемое представление."""
        info = self.summary()
        types = ", ".join(f"{name}: {count}" for name, count in info["by_type"].items())
        return (f"Журнал: {info['total']} событий, студентов {len(info['per_student'])} "
                f"({types or 'пусто'})")

    def __repr__(self) -> str:
        """Однозначное представление."""
        return f"CourseJournal(events={len(self._events)})"


def render_timeline(events: Iterable[CourseEvent]) -> str:
    """Формирует временную шкалу, вызывая describe() у каждого события.

    Тип события не проверяется: функция опирается только на общий интерфейс
    (created_at и describe()), поэтому новые виды событий подходят без правок.
    """
    ordered = sorted(events, key=lambda event: event.created_at)
    if not ordered:
        return "(событий нет)"
    return "\n".join(f"{event.created_at:%d.%m %H:%M} | {event.describe()}" for event in ordered)


class ScoreView:
    """Ленивое представление: только результаты событий сдачи. Обход можно повторять."""

    def __init__(self, journal: CourseJournal) -> None:
        """Запоминает журнал (копия данных не создаётся)."""
        self._journal = journal

    def __iter__(self) -> Iterator[float]:
        """Каждый вызов создаёт новый генератор оценок."""
        for event in self._journal.events_by_type(SubmissionEvent):
            yield event.score  # type: ignore[attr-defined]

    def __repr__(self) -> str:
        """Однозначное представление."""
        return f"ScoreView({self._journal!r})"


class FilteredJournalView:
    """Ленивое представление журнала: только события, для которых predicate(event) истинно."""

    def __init__(self, journal: CourseJournal,
                 predicate: Callable[[CourseEvent], bool]) -> None:
        """Запоминает журнал и предикат."""
        if not callable(predicate):
            raise TypeError("predicate должен быть вызываемым объектом")
        self._journal = journal
        self._predicate = predicate

    def __iter__(self) -> Iterator[CourseEvent]:
        """Каждый обход заново фильтрует журнал."""
        for event in self._journal:
            if self._predicate(event):
                yield event

    def __repr__(self) -> str:
        """Однозначное представление."""
        name = getattr(self._predicate, "__name__", repr(self._predicate))
        return f"FilteredJournalView({self._journal!r}, predicate={name})"


def build_demo_journal() -> CourseJournal:
    """Строит демонстрационные данные: 3 студента, 10 событий."""
    course = Course()
    for student_id, name in (("s001", "Иван Иванов"), ("s002", "Мария Петрова"),
                             ("s003", "Алексей Смирнов")):
        course.add_student(Student.from_full_name(student_id, name))
    start = datetime(2026, 11, 2, 10, 0)

    def at(minutes: int) -> datetime:
        return start + timedelta(minutes=minutes)

    journal = CourseJournal()
    journal.add(AttendanceEvent("s001", "Итераторы", True, at(0)))
    journal.add(AttendanceEvent("s002", "Итераторы", False, at(1)))
    journal.add(AttendanceEvent("s003", "Итераторы", True, at(2)))
    journal.add(SubmissionEvent(course.submit("s001", "lab_04", 55, "есть замечания"), at(30)))
    journal.add(CommentEvent("s001", "Преподаватель", "Добавьте аннотации типов", at(45)))
    journal.add(SubmissionEvent(course.submit("s001", "lab_04", 85, "исправлено"), at(90)))
    journal.add(SubmissionEvent(course.submit("s002", "lab_04", 72), at(100)))
    journal.add(CommentEvent("s002", "Преподаватель", "Хорошая работа с генераторами", at(110)))
    journal.add(SubmissionEvent(course.submit("s003", "lab_04", 91), at(120)))
    journal.add(AttendanceEvent("s003", "Классы", True, at(150)))
    return journal


def demo_journal() -> None:
    """Основной демонстрационный сценарий задания 5."""
    try:
        CourseEvent()  # type: ignore[abstract]
    except TypeError as error:
        print("CourseEvent() ->", type(error).__name__ + ":", error)

    class BrokenEvent(CourseEvent):
        """Наследник без describe(): создать его тоже нельзя."""

        @property
        def student_id(self) -> str:
            return "s000"

    try:
        BrokenEvent()  # type: ignore[abstract]
    except TypeError as error:
        print("BrokenEvent() ->", type(error).__name__ + ":", error)

    journal = build_demo_journal()
    print(journal)
    print(repr(journal))
    print("len(journal) =", len(journal))

    print("\nИндекс и срез:")
    print("journal[0]  :", journal[0].describe())
    print("journal[-1] :", journal[-1].describe())
    part = journal[3:6]
    print("journal[3:6]:", repr(part), "-> тип", type(part).__name__)
    for event in part:
        print("   ", event.describe())

    print("\nСобытия студента s001:")
    for event in journal.events_for_student("s001"):
        print("   ", type(event).__name__.ljust(16), event.describe())
    print("\nСобытия типа SubmissionEvent:")
    for event in journal.events_by_type(SubmissionEvent):
        print("   ", event.describe())
    print("Тип events_for_student(...):", type(journal.events_for_student("s001")).__name__)

    print("\nsummary():", journal.summary())
    leak = journal.summary()
    leak["by_type"].clear()
    print("после очистки копии summary() -> журнал цел:", len(journal) == 10)

    print("\nВременная шкала:")
    print(render_timeline(journal))

    print("\nScoreView:")
    scores = ScoreView(journal)
    print("repr:", repr(scores))
    print("первый обход :", list(scores))
    print("второй обход :", list(scores))
    values = list(scores)
    print(f"статистика: n={len(values)}, min={min(values)}, max={max(values)}, "
          f"среднее={statistics.mean(values):.2f}, медиана={statistics.median(values)}")
    journal.add(SubmissionEvent(Submission("s002", "lab_04", 2, 99.0),
                                datetime(2026, 11, 2, 15, 0)))
    print("после добавления события обход видит новую оценку:", list(scores))


def demo_extension() -> None:
    """DeadlineEvent и FilteredJournalView: расширение без правки существующего кода."""
    journal = build_demo_journal()
    journal.add(DeadlineEvent("s001", "lab_05", datetime(2026, 12, 20, 23, 59),
                              datetime(2026, 11, 2, 13, 0)))
    print("render_timeline() с новым типом (сам render_timeline не менялся):")
    print(render_timeline(journal[-3:]))

    def is_student_s001(event: CourseEvent) -> bool:
        """Именованный предикат: события студента s001."""
        return event.student_id == "s001"

    by_function = FilteredJournalView(journal, is_student_s001)
    by_lambda = FilteredJournalView(journal, lambda event: isinstance(event, CommentEvent))
    print("\nrepr:", repr(by_function))
    print("\nИменованная функция (s001):")
    for event in by_function:
        print("   ", event.describe())
    print("\nlambda (только комментарии):")
    for event in by_lambda:
        print("   ", event.describe())
    first, second = list(by_function), list(by_function)
    print("\nПовторный обход: ", len(first), "==", len(second), "->", first == second)
    iterator = iter(by_lambda)
    print("iter(view) is iter(view):", iter(by_lambda) is iter(by_lambda),
          "| тип итератора:", type(iterator).__name__)
    print("Журнал после добавления DeadlineEvent:", journal)


if __name__ == "__main__":
    print("=== Журнал ===")
    demo_journal()
    print("\n=== Расширение: DeadlineEvent и FilteredJournalView ===")
    demo_extension()
