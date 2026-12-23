import csv
import json
import os
from contextlib import contextmanager
from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

from .exceptions import CourseError, StorageError, ValidationError
from .models import Laboratory, Student, Submission
from .services import Course

STATE = Path("data/course.json")


@contextmanager
def atomic_file(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8",
                            newline="", delete=False) as file:
        temp = Path(file.name)
        try:
            yield file
            file.flush()
            os.fsync(file.fileno())
            file.close()
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def save(course, path=STATE):
    data = {
        "students": [asdict(s) for s in course],
        "labs": [dict(asdict(lab), tags=sorted(lab.tags)) for lab in course.labs.values()],
        "submissions": [asdict(a) for a in course.submissions()],
    }
    with atomic_file(path) as file:
        json.dump(data, file, default=str, ensure_ascii=False, indent=2, allow_nan=False)


def load(path=STATE):
    course = Course()
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        for key in ("students", "labs", "submissions"):
            if not isinstance(data[key], list):
                raise ValidationError(f"Ожидался массив {key}.")
        for row in data["students"]:
            row["registered"] = date.fromisoformat(row["registered"])
            course.register(Student(**row))
        for row in data["labs"]:
            row["deadline"] = date.fromisoformat(row["deadline"])
            course.add_lab(Laboratory(**row))
        for row in data["submissions"]:
            row["created"] = datetime.fromisoformat(row["created"])
            course.record(Submission(**row))
    except FileNotFoundError:
        return course
    except (OSError, ValueError, TypeError, KeyError, AttributeError,
            OverflowError, CourseError) as error:
        raise StorageError(f"Невозможно загрузить {path}. {error}") from error
    return course


def import_csv(course, kind, path):
    required = {"students": {"student_id", "full_name", "group"},
                "submissions": {"student_id", "laboratory_id", "score"}}
    errors = []
    count = 0
    with open(path, encoding="utf-8-sig", newline="") as file:
        fields = next(csv.reader(file, strict=True), [])
        if not required[kind].issubset(fields):
            raise ValidationError("Проверьте заголовок CSV.")
        for line_no, line in enumerate(file, 2):
            try:
                values = next(csv.reader([line], strict=True))
                row = dict(zip(fields, values))
                if len(fields) != len(values):
                    raise ValidationError("Неверное число полей.")
                if kind == "students":
                    course.register(Student(row["student_id"], row["full_name"], row["group"]))
                else:
                    course.submit(row["student_id"], row["laboratory_id"], float(row["score"]),
                                  row.get("comment", ""), row.get("status") or "submitted")
                count += 1
            except (ValueError, CourseError, csv.Error) as error:
                errors.append(f"Строка {line_no} — {error}")
    return count, errors


def report_rows(course):
    for item in course.submissions():
        yield vars(item).copy()


def export_csv(course, path):
    with atomic_file(path) as file:
        writer = csv.DictWriter(file, fieldnames=Submission.__annotations__)
        writer.writeheader()
        writer.writerows(report_rows(course))
