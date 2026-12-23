from dataclasses import dataclass, field
from datetime import date, datetime
from math import isfinite

from .exceptions import ValidationError


def check_id(value):
    if not isinstance(value, str) or not value or any(c.isspace() for c in value):
        raise ValidationError("Идентификатор должен быть непустым и без пробелов.")


def number(value):
    return type(value) in (float, int) and isfinite(value)


@dataclass
class Student:
    student_id: str
    full_name: str
    group: str
    registered: date = field(default_factory=date.today)
    active: bool = True

    def __post_init__(self):
        check_id(self.student_id)
        self.full_name = self.full_name.strip()
        self.group = self.group.strip()
        if not self.full_name or not self.group:
            raise ValidationError("Укажите имя и группу.")
        if type(self.registered) is not date or type(self.active) is not bool:
            raise ValidationError("Неверная дата или признак активности.")


@dataclass
class Laboratory:
    laboratory_id: str
    title: str
    max_score: float
    deadline: date
    tags: set[str] = field(default_factory=set)
    description: str = ""

    def __post_init__(self):
        check_id(self.laboratory_id)
        self.title = self.title.strip()
        if not self.title or not number(self.max_score) or self.max_score <= 0:
            raise ValidationError("Нужны название и положительный максимум.")
        if type(self.deadline) is not date or not isinstance(self.description, str):
            raise ValidationError("Проверьте срок и описание.")
        if not isinstance(self.tags, (list, set, tuple)):
            raise ValidationError("Укажите коллекцию тегов.")
        self.tags = {tag.strip().casefold() for tag in self.tags if tag.strip()}


@dataclass
class Submission:
    student_id: str
    laboratory_id: str
    attempt: int
    score: float
    comment: str = ""
    status: str = "submitted"
    created: datetime = field(default_factory=datetime.now)

    def __post_init__(self):
        check_id(self.student_id)
        check_id(self.laboratory_id)
        if type(self.attempt) is not int or self.attempt < 1:
            raise ValidationError("Номер попытки должен быть положительным целым.")
        if not number(self.score) or self.score < 0:
            raise ValidationError("Нужен конечный неотрицательный балл.")
        if self.status not in ("submitted", "accepted", "rejected"):
            raise ValidationError("Неизвестный статус.")
        if not isinstance(self.created, datetime) or not isinstance(self.comment, str):
            raise ValidationError("Проверьте время и комментарий.")
