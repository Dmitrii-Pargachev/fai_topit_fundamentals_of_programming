"""Задание 4. Модель предметной области: система сдачи лабораторных работ."""

from collections.abc import Iterator
from dataclasses import dataclass


@dataclass(frozen=True)
class Submission:
    """Одна попытка сдачи лабораторной работы.

    Объект неизменяем (frozen), поэтому инварианты, проверенные в
    __post_init__, невозможно нарушить позже. Сравнение (==) идёт по
    содержимому всех полей.
    """

    student_id: str
    laboratory_id: str
    attempt: int
    score: float
    comment: str = ""

    def __post_init__(self) -> None:
        """Проверяет инварианты: непустые id, attempt >= 1, 0 <= score <= 100."""
        if not isinstance(self.student_id, str) or not self.student_id.strip():
            raise ValueError("student_id не должен быть пустым")
        if not isinstance(self.laboratory_id, str) or not self.laboratory_id.strip():
            raise ValueError("laboratory_id не должен быть пустым")
        if not isinstance(self.attempt, int) or isinstance(self.attempt, bool) or self.attempt < 1:
            raise ValueError(f"attempt должен быть целым числом >= 1, получено {self.attempt!r}")
        if isinstance(self.score, bool) or not isinstance(self.score, (int, float)):
            raise TypeError(f"score должен быть числом, получено {self.score!r}")
        if not 0 <= self.score <= 100:
            raise ValueError(f"score должен быть в диапазоне 0..100, получено {self.score}")
        object.__setattr__(self, "score", float(self.score))  # int -> float

    @property
    def sort_key(self) -> tuple[int, float]:
        """Ключ сортировки: сначала номер попытки, затем результат."""
        return self.attempt, self.score


class Student:
    """Студент: идентификатор, имя и приватный список его работ."""

    def __init__(self, student_id: str, name: str) -> None:
        """Создаёт студента; id проверяется статическим методом."""
        if not Student.is_valid_student_id(student_id):
            raise ValueError(f"Некорректный идентификатор студента: {student_id!r}")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Имя студента не должно быть пустым")
        self._student_id = student_id
        self._name = name.strip()
        self._submissions: list[Submission] = []

    @classmethod
    def from_full_name(cls, student_id: str, full_name: str) -> "Student":
        """Альтернативный конструктор: нормализует пробелы в полном имени."""
        if not isinstance(full_name, str):
            raise TypeError("full_name должен быть строкой")
        return cls(student_id, " ".join(full_name.split()))

    @staticmethod
    def is_valid_student_id(student_id: str) -> bool:
        """Корректный id: непустая строка из букв, цифр, «_» и «-» без пробелов."""
        if not isinstance(student_id, str) or not student_id:
            return False
        return all(ch.isalnum() or ch in "_-" for ch in student_id)

    @property
    def student_id(self) -> str:
        """Идентификатор студента."""
        return self._student_id

    @property
    def name(self) -> str:
        """Имя студента."""
        return self._name

    @property
    def submissions(self) -> tuple[Submission, ...]:
        """Копия списка работ в виде кортежа: изнутри список не изменить."""
        return tuple(self._submissions)

    @property
    def average_score(self) -> float:
        """Средний балл по всем попыткам (0.0, если попыток нет)."""
        if not self._submissions:
            return 0.0
        return sum(item.score for item in self._submissions) / len(self._submissions)

    def add_submission(self, submission: Submission) -> None:
        """Добавляет работу; она должна принадлежать этому студенту."""
        if not isinstance(submission, Submission):
            raise TypeError("Ожидался объект Submission")
        if submission.student_id != self._student_id:
            raise ValueError(
                f"Работу студента {submission.student_id!r} нельзя добавить студенту "
                f"{self._student_id!r}")
        self._submissions.append(submission)

    def best_score(self, laboratory_id: str) -> float | None:
        """Лучший результат по лабораторной или None, если попыток не было."""
        scores = [s.score for s in self._submissions if s.laboratory_id == laboratory_id]
        return max(scores) if scores else None

    def sorted_submissions(self) -> list[Submission]:
        """Новый список работ по (попытка, результат); внутренний порядок не меняется."""
        return sorted(self._submissions, key=lambda item: item.sort_key)

    def __len__(self) -> int:
        """Количество попыток."""
        return len(self._submissions)

    def __iter__(self) -> Iterator[Submission]:
        """Обход работ студента (по снимку списка)."""
        return iter(tuple(self._submissions))

    def __str__(self) -> str:
        """Человекочитаемое представление."""
        return (f"{self._name} ({self._student_id}): попыток {len(self)}, "
                f"средний балл {self.average_score:.2f}")

    def __repr__(self) -> str:
        """Однозначное отладочное представление."""
        return (f"Student(student_id={self._student_id!r}, name={self._name!r}, "
                f"attempts={len(self._submissions)})")


class Course:
    """Курс: хранит студентов по идентификатору."""

    def __init__(self) -> None:
        """Создаёт пустой курс."""
        self._students: dict[str, Student] = {}

    def add_student(self, student: Student) -> None:
        """Регистрирует студента; повторный id запрещён."""
        if not isinstance(student, Student):
            raise TypeError("Ожидался объект Student")
        if student.student_id in self._students:
            raise ValueError(f"Студент {student.student_id!r} уже зарегистрирован")
        self._students[student.student_id] = student

    def get_student(self, student_id: str) -> Student:
        """Возвращает студента или возбуждает KeyError."""
        try:
            return self._students[student_id]
        except KeyError:
            raise KeyError(f"Студент {student_id!r} не найден") from None

    def submit(self, student_id: str, laboratory_id: str, score: float,
               comment: str = "") -> Submission:
        """Принимает работу: сама назначает следующий номер попытки по этой лабораторной."""
        student = self.get_student(student_id)
        previous = sum(1 for s in student if s.laboratory_id == laboratory_id)
        submission = Submission(student_id, laboratory_id, previous + 1, score, comment)
        student.add_submission(submission)
        return submission

    def top_students(self, limit: int = 3) -> list[Student]:
        """Лучшие студенты по среднему баллу (при равенстве — по имени)."""
        if limit < 0:
            raise ValueError("limit не может быть отрицательным")
        ranked = sorted(self._students.values(), key=lambda s: (-s.average_score, s.name))
        return ranked[:limit]

    def __contains__(self, student_id: object) -> bool:
        """Проверка `student_id in course`."""
        return student_id in self._students

    def __len__(self) -> int:
        """Число зарегистрированных студентов."""
        return len(self._students)

    def __iter__(self) -> Iterator[Student]:
        """Обход студентов в порядке регистрации."""
        return iter(self._students.values())

    def __repr__(self) -> str:
        """Однозначное представление курса."""
        return f"Course(students={len(self._students)})"


def demo_invariants() -> None:
    """Проверка инвариантов Submission и Student."""
    bad_cases = {
        "пустой student_id": lambda: Submission("", "lab_01", 1, 50),
        "пустой laboratory_id": lambda: Submission("s001", "  ", 1, 50),
        "attempt = 0": lambda: Submission("s001", "lab_01", 0, 50),
        "score = 101": lambda: Submission("s001", "lab_01", 1, 101),
        "score = -1": lambda: Submission("s001", "lab_01", 1, -1),
        "id студента с пробелом": lambda: Student("s 001", "Имя"),
    }
    for title, action in bad_cases.items():
        try:
            action()
        except (ValueError, TypeError) as error:
            print(f"{title:24} -> {type(error).__name__}: {error}")
    ok = Submission("s001", "lab_01", 1, 100)
    print("граничное допустимое значение:", ok)
    try:
        ok.score = 5  # type: ignore[misc]
    except AttributeError as error:
        print("попытка изменить Submission ->", type(error).__name__ + ":", error)


def demo_model() -> None:
    """Основной демонстрационный сценарий."""
    course = Course()
    ivan = Student("s001", "Иван Иванов")
    maria = Student.from_full_name("s002", "  Мария    Петрова ")
    alex = Student.from_full_name("s003", "Алексей Смирнов")
    for student in (ivan, maria, alex):
        course.add_student(student)
    print("Student.from_full_name нормализует пробелы:", repr(maria.name))
    print("is_valid_student_id:", Student.is_valid_student_id("s001"),
          Student.is_valid_student_id("s 1"), Student.is_valid_student_id(""))

    course.submit("s001", "lab_01", 60, "много замечаний")
    course.submit("s001", "lab_01", 85, "исправлено")
    course.submit("s001", "lab_02", 90)
    course.submit("s002", "lab_01", 70)
    course.submit("s002", "lab_02", 95.5)
    course.submit("s003", "lab_01", 40)

    print("\nstr / repr:")
    print(str(ivan))
    print(repr(ivan))
    print(repr(course))

    print("\nlen(), iter(), in:")
    print("len(ivan)       =", len(ivan))
    print("len(course)     =", len(course))
    print("'s002' in course:", "s002" in course, "| 's999' in course:", "s999" in course)
    iterator = iter(course)
    print("iter(course)    ->", type(iterator).__name__, "| next:", next(iterator).name)
    print("студенты курса  :", [student.name for student in course])
    print("работы Ивана    :", [(s.laboratory_id, s.attempt, s.score) for s in ivan])

    print("\nbest_score / average_score:")
    print("best_score(lab_01) у Ивана:", ivan.best_score("lab_01"))
    print("best_score(lab_99) у Ивана:", ivan.best_score("lab_99"))
    print("average_score у Ивана     :", round(ivan.average_score, 2))
    print("top_students(2):", [s.name for s in course.top_students(2)])
    print("top_students()  :", [(s.name, round(s.average_score, 2)) for s in course.top_students()])

    print("\nИнкапсуляция:")
    snapshot = ivan.submissions
    print("тип ivan.submissions:", type(snapshot).__name__)
    try:
        snapshot.append(None)  # type: ignore[attr-defined]
    except AttributeError as error:
        print("snapshot.append ->", type(error).__name__ + ":", error)
    assert len(ivan) == 3

    print("\nСравнение по содержимому и сортировка:")
    a = Submission("s001", "lab_01", 1, 60.0, "x")
    b = Submission("s001", "lab_01", 1, 60, "x")
    c = Submission("s001", "lab_01", 2, 60.0, "x")
    print("a == b:", a == b, "| a is b:", a is b, "| a == c:", a == c)
    before = [(s.laboratory_id, s.attempt, s.score) for s in ivan]
    ordered = ivan.sorted_submissions()
    print("исходный порядок :", before)
    print("sorted_submissions:", [(s.laboratory_id, s.attempt, s.score) for s in ordered])
    print("порядок внутри Student не изменился:",
          before == [(s.laboratory_id, s.attempt, s.score) for s in ivan])

    print("\nОшибки при работе с курсом:")
    for title, action in {
        "повторная регистрация": lambda: course.add_student(Student("s001", "Двойник")),
        "неизвестный студент": lambda: course.get_student("s999"),
        "чужая работа": lambda: ivan.add_submission(Submission("s002", "lab_01", 9, 10)),
    }.items():
        try:
            action()
        except (ValueError, KeyError) as error:
            print(f"{title:22} -> {type(error).__name__}: {error}")


if __name__ == "__main__":
    print("=== Инварианты ===")
    demo_invariants()
    print("\n=== Модель ===")
    demo_model()
