from contextlib import contextmanager
from copy import deepcopy
from statistics import mean
from dataclasses import dataclass, field


from .exceptions import DuplicateError, NotFoundError, ValidationError
from .models import Student, Laboratory, Submission


@dataclass
class Course:
    students: dict[str, Student] = field(default_factory=dict)
    labs: dict[str, Laboratory] = field(default_factory=dict)
    attempts: dict[tuple[str, str], list[Submission]] = field(default_factory=dict)

    def __len__(self):
        return len(self.students)

    def __iter__(self):
        return iter(self.students.values())

    def __contains__(self, sid):
        return sid in self.students

    def student(self, sid):
        if sid not in self:
            raise NotFoundError(f"Студент {sid} не найден.")
        return self.students[sid]

    def lab(self, lid):
        if lid not in self.labs:
            raise NotFoundError(f"Работа {lid} не найдена.")
        return self.labs[lid]

    def register(self, student):
        if student.student_id in self:
            raise DuplicateError("Студент уже зарегистрирован.")
        self.students[student.student_id] = student

    def add_lab(self, lab):
        if lab.laboratory_id in self.labs:
            raise DuplicateError("Работа уже существует.")
        self.labs[lab.laboratory_id] = lab

    def find_students(self, query="", order="name"):
        fields = {"name": "full_name", "group": "group", "id": "student_id"}
        if order not in fields:
            raise ValidationError("Сортировка по name, group или id.")
        matches = (s for s in self if query.casefold() in
                   f"{s.student_id} {s.full_name} {s.group}".casefold())
        return sorted(matches, key=lambda s: getattr(s, fields[order]).casefold())

    def find_labs(self, query=""):
        for lab in self.labs.values():
            text = " ".join([lab.title, lab.description, *lab.tags])
            if query.casefold() in text.casefold():
                yield lab

    def record(self, item):
        self.student(item.student_id)
        lab = self.lab(item.laboratory_id)
        key = (item.student_id, item.laboratory_id)
        if item.score > lab.max_score:
            raise ValidationError(f"Максимальный балл за работу {lab.max_score:g}.")
        if item.attempt != len(self.attempts.get(key, ())) + 1:
            raise ValidationError("Нарушена нумерация попыток.")
        self.attempts.setdefault(key, []).append(item)

    def submit(self, sid, lid, score, comment="", status="submitted"):
        if not self.student(sid).active:
            raise ValidationError("Студент деактивирован.")
        n = len(self.attempts.get((sid, lid), ())) + 1
        item = Submission(sid, lid, n, score, comment, status)
        self.record(item)
        return item

    def review(self, sid, lid, n, accepted, reason=""):
        items = self.attempts.get((sid, lid), ())
        if not 1 <= n <= len(items):
            raise NotFoundError("Попытка не найдена.")
        item = items[n - 1]
        item.status = "accepted" if accepted else "rejected"
        if reason:
            item.comment = f"{item.comment} | {reason}".strip(" |")

    def submissions(self):
        for items in self.attempts.values():
            yield from items

    def history(self, sid):
        self.student(sid)
        return sorted((a for a in self.submissions() if a.student_id == sid),
                      key=lambda a: a.created)

    def best(self, sid, lid, accepted_only=False):
        self.student(sid)
        self.lab(lid)
        return max((a.score for a in self.attempts.get((sid, lid), ())
                    if a.status == "accepted" or
                    (not accepted_only and a.status == "submitted")), default=None)

    def missing(self, sid):
        self.student(sid)
        return [lid for lid in self.labs if self.best(sid, lid, True) is None]

    def summary(self, sid=None, lid=None):
        if sid is not None:
            self.student(sid)
        if lid is not None:
            self.lab(lid)
        scores = []
        bins = [0] * 4
        count = 0
        for a in self.submissions():
            if sid is not None and a.student_id != sid:
                continue
            if lid is not None and a.laboratory_id != lid:
                continue
            count += 1
            if a.status != "rejected":
                scores.append(a.score)
                ratio = a.score / self.lab(a.laboratory_id).max_score
                bins[min(int(ratio * 4), 3)] += 1
        return dict(count=count, best=max(scores, default=None),
                    average=mean(scores) if scores else None, bins=bins)

    def ranking(self, limit):
        if limit < 1:
            raise ValidationError("Размер рейтинга должен быть положительным.")
        rows = []
        for s in self:
            total = sum(self.best(s.student_id, lid, True) or 0 for lid in self.labs)
            rows.append((round(total, 2), s.student_id))
        rows.sort(key=lambda row: (-row[0], row[1]))
        if len(rows) <= limit:
            return rows
        cutoff = rows[limit - 1][0]
        return [row for row in rows if row[0] >= cutoff]


class Session:
    def __init__(self, course):
        self.course = course
        self.previous = None
        self.snapshot = None

    @contextmanager
    def transaction(self):
        before = deepcopy(self.course)
        try:
            yield
        except Exception:
            self.course = before
            raise
        else:
            if self.course != before:
                self.previous = before

    def undo(self):
        if self.previous is None:
            raise NotFoundError("Нет изменений для отмены.")
        self.course, self.previous = self.previous, None

    def capture(self):
        self.snapshot = deepcopy(self.course)

    def restore(self):
        if self.snapshot is None:
            raise NotFoundError("Сначала создайте снимок.")
        self.course = deepcopy(self.snapshot)
