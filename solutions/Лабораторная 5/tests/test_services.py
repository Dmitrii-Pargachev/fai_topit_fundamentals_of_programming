from datetime import date

import pytest

from course_tracker.exceptions import DuplicateError, NotFoundError, ValidationError
from course_tracker.models import Laboratory, Student
from course_tracker.services import Course, Session


def example():
    course = Course()
    course.register(Student("s", "Анна Смирнова", "G"))
    course.add_lab(Laboratory("a", "Типы", 60, date.today(), {"Python"}, "Строки"))
    course.add_lab(Laboratory("b", "Функции", 100, date.today()))
    return course


def test_duplicate():
    course = example()
    with pytest.raises(DuplicateError):
        course.register(Student("s", "Другое имя", "G"))
    with pytest.raises(DuplicateError):
        course.add_lab(course.lab("a"))


def test_score_limit_and_missing_ids():
    course = example()
    with pytest.raises(ValidationError):
        course.submit("s", "a", 61)
    with pytest.raises(NotFoundError):
        course.submit("x", "a", 10)
    with pytest.raises(NotFoundError):
        course.submit("s", "x", 10)
    assert course.submit("s", "a", 60).attempt == 1


def test_attempts_and_best():
    course = example()
    course.submit("s", "a", 55)
    assert course.submit("s", "a", 39).attempt == 2
    assert course.best("s", "a") == 55
    course.review("s", "a", 1, False, "Ошибка")
    assert course.best("s", "a") == 39


def test_average():
    course = example()
    course.submit("s", "a", 30.5)
    course.submit("s", "b", 81)
    assert course.summary(sid="s")["average"] == pytest.approx(55.75)


def test_missing_and_zero():
    course = example()
    course.submit("s", "a", 0)
    assert course.missing("s") == ["a", "b"]
    course.review("s", "a", 1, True)
    assert course.missing("s") == ["b"]


def test_tied_leaders():
    course = example()
    course.register(Student("t", "Пётр", "G"))
    course.submit("s", "a", 0.1, status="accepted")
    course.submit("s", "b", 0.2, status="accepted")
    course.submit("t", "a", 0.3, status="accepted")
    assert course.ranking(1) == [(0.3, "s"), (0.3, "t")]


def test_search_and_iteration():
    course = example()
    assert course.find_students("сМИР")[0].student_id == "s"
    assert next(course.find_labs("стРОК")).laboratory_id == "a"
    assert next(course.find_labs("PYTHON")).laboratory_id == "a"
    a, b = iter(course), iter(course)
    assert next(a) == next(b)
    assert len(course) == 1 and "s" in course


def test_snapshot_is_independent():
    session = Session(example())
    session.capture()
    session.course.lab("a").tags.clear()
    session.restore()
    assert session.course.lab("a").tags == {"python"}
    session.course.lab("a").tags.clear()
    assert session.snapshot.lab("a").tags == {"python"}


def test_rollback():
    session = Session(example())
    with pytest.raises(RuntimeError):
        with session.transaction():
            session.course.submit("s", "a", 40)
            raise RuntimeError("Искусственная ошибка")
    assert session.course.history("s") == []


def test_no_change_keeps_undo():
    session = Session(example())
    with session.transaction():
        session.course.submit("s", "a", 40)
    with session.transaction():
        pass
    session.undo()
    assert session.course.history("s") == []


def test_deactivation_preserves_history():
    course = example()
    course.submit("s", "a", 40)
    course.student("s").active = False
    with pytest.raises(ValidationError):
        course.submit("s", "a", 41)
    assert len(course.history("s")) == 1
