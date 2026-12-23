import csv
import logging
import shlex
import tracemalloc
from datetime import date
from functools import wraps
from pathlib import Path

from . import reports, storage
from .exceptions import CourseError, ValidationError
from .help_text import show_help
from .models import Laboratory, Student
from .services import Session


def logged(function):
    @wraps(function)
    def wrapper(session, args):
        try:
            result = function(session, args)
        except Exception:
            logging.exception("Ошибка команды %s", args[0])
            raise
        logging.info("Выполнена команда %s", args[0])
        return result
    return wrapper


def display(lines):
    return "\n".join(lines) or "Нет записей."


def student_line(s):
    status = "активен" if s.active else "неактивен"
    return f"{s.student_id} {s.full_name}, {s.group}, с {s.registered}, {status}"


def lab_line(lab):
    return (f"{lab.laboratory_id} {lab.title}, максимум {lab.max_score:g}, "
            f"срок {lab.deadline}, теги {', '.join(sorted(lab.tags))}. {lab.description}")


def change(session, args):
    course = session.course
    match args:
        case ["student", "add", sid, name, group]:
            course.register(Student(sid, name, group))
            return f"Студент {sid} добавлен."
        case ["student", ("activate" | "deactivate") as action, sid]:
            course.student(sid).active = action == "activate"
            return student_line(course.student(sid))
        case ["lab", "add", lid, title, maximum, deadline, tags, *desc] if len(desc) <= 1:
            course.add_lab(Laboratory(lid, title, float(maximum), date.fromisoformat(deadline),
                                      set(tags.split(",")), " ".join(desc)))
            return f"Лабораторная работа {lid} добавлена."
        case ["submit", sid, lid, points, *comment] if len(comment) <= 1:
            item = course.submit(sid, lid, float(points), " ".join(comment))
            return f"Сохранена попытка № {item.attempt}."
        case ["submission", "accept", sid, lid, n]:
            course.review(sid, lid, int(n), True)
            return "Попытка принята."
        case ["submission", "reject", sid, lid, n, reason]:
            course.review(sid, lid, int(n), False, reason)
            return "Попытка отклонена."
        case ["import", ("students" | "submissions") as kind, path]:
            count, errors = storage.import_csv(course, kind, path)
            return display([f"Принято: {count}, отклонено: {len(errors)}", *errors])
        case ["snapshot", "restore"]:
            session.restore()
            return "Снимок восстановлен."
        case _:
            raise ValidationError("Неизвестная команда или аргументы. Введите help.")


@logged
def execute(session, args):
    course = session.course
    match args:
        case ["help", *topic]:
            return show_help(topic)
        case ["student", "list", *order] if len(order) <= 1:
            return display(student_line(s) for s in course.find_students(order=order[0] if order else "name"))
        case ["student", "show", sid]:
            return student_line(course.student(sid))
        case ["student", "search", query]:
            return display(student_line(s) for s in course.find_students(query))
        case ["lab", "list"]:
            return display(map(lab_line, course.find_labs()))
        case ["lab", "show", lid]:
            return lab_line(course.lab(lid))
        case ["lab", "search", query]:
            return display(map(lab_line, course.find_labs(query)))
        case ["history", sid]:
            return display(f"{a.created:%Y-%m-%d %H:%M:%S} {a.laboratory_id} №{a.attempt} "
                           f"{a.score:g} {a.status} {a.comment}" for a in course.history(sid))
        case ["report", "student", sid]:
            return display(reports.report(course, sid=sid))
        case ["report", "lab", lid]:
            return display(reports.report(course, lid=lid))
        case ["report", "group"]:
            return display(reports.report(course))
        case ["report", "missing"]:
            return display(reports.missing_report(course))
        case ["top", n]:
            return display(reports.top(course, int(n)))
        case ["memory"] | ["memory", "profile"]:
            return display(reports.memory(course, len(args) == 2))
        case ["snapshot", "create"]:
            session.capture()
            return "Снимок создан."
        case ["undo"]:
            session.undo()
            return "Изменение отменено."
        case ["exit"] | ["save"]:
            storage.save(course)
            return "Данные сохранены."
        case ["export", ("csv" | "json") as kind, path]:
            if Path(path).resolve() in (storage.STATE.resolve(), Path("course.log").resolve()):
                raise ValidationError("Выберите отдельный файл для экспорта.")
            writer = storage.save if kind == "json" else storage.export_csv
            writer(course, path)
            return "Данные экспортированы."
        case _:
            with session.transaction():
                return change(session, args)


def main():
    tracemalloc.start()
    try:
        logging.basicConfig(filename="course.log", encoding="utf-8", level=logging.INFO,
                            format="%(asctime)s %(levelname)s %(message)s")
        session = Session(storage.load())
    except (OSError, CourseError) as error:
        print(f"Ошибка запуска: {error}")
        return 1
    print("CourseTracker 1.0\nВведите help для списка команд.")
    while True:
        try:
            interrupted = False
            line = input("course-tracker> ")
        except (EOFError, KeyboardInterrupt):
            interrupted = True
            line = "exit"
        try:
            args = shlex.split(line)
            if args:
                print(execute(session, args))
                if args == ["exit"]:
                    print("Работа завершена.")
                    return 0
        except (CourseError, ValueError, OSError, csv.Error, OverflowError) as error:
            print(f"Ошибка: {error}")
            if interrupted:
                return 1
