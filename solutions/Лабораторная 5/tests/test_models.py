from datetime import date

import pytest

from course_tracker.exceptions import ValidationError
from course_tracker.models import Student, Laboratory, Submission


def test_student():
    student = Student("s001", "Анна Смирнова", "P3120")
    assert student.student_id == "s001"
    assert student.full_name == "Анна Смирнова"
    assert student.active


def test_empty_student_fields():
    with pytest.raises(ValidationError):
        Student("", "Анна", "G")
    with pytest.raises(ValidationError):
        Student("s 1", "Анна", "G")
    with pytest.raises(ValidationError):
        Student("s1", "   ", "G")


def test_lab():
    lab = Laboratory("a", "Типы", 60, date.today(), {" Python ", "python", ""})
    assert lab.tags == {"python"}
    assert lab.max_score == 60


def test_bad_maximum():
    with pytest.raises(ValidationError):
        Laboratory("a", "Типы", 0, date.today())


def test_bad_submission():
    with pytest.raises(ValidationError):
        Submission("s", "a", 0, 10)
    with pytest.raises(ValidationError):
        Submission("s", "a", 1, -1)
    with pytest.raises(ValidationError):
        Submission("s", "a", 1, float("nan"))
    with pytest.raises(ValidationError):
        Submission("s", "a", 1, 0, status="invalid")
