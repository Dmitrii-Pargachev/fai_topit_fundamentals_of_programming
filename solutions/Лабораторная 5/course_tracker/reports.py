import sys
import tracemalloc

from .storage import report_rows


def score(value):
    return "—" if value is None else f"{value:.2f}"


def report(course, sid=None, lid=None):
    stats = course.summary(sid, lid)
    if sid:
        yield course.student(sid).full_name
        missing = course.missing(sid)
        yield f"Выполнено работ: {len(course.labs) - len(missing)}/{len(course.labs)}"
        for key, lab in course.labs.items():
            yield (f"{key} — лучший результат: {score(course.best(sid, key))}/{lab.max_score:g}, "
                   f"принято: {score(course.best(sid, key, True))}")
    elif lid:
        yield course.lab(lid).title
        done = sum(course.best(s.student_id, lid, True) is not None for s in course)
        yield f"Сдали: {done}/{len(course)}"
    else:
        yield f"Студентов: {len(course)}, работ: {len(course.labs)}"
        yield from top(course, max(len(course), 1))
    yield f"Попыток: {stats['count']}"
    yield f"Лучший результат: {score(stats['best'])}"
    yield f"Средний результат: {score(stats['average'])}"
    yield "Распределение в процентах от максимума:"
    for label, count in zip(("[0,25)", "[25,50)", "[50,75)", "[75,100]"), stats["bins"]):
        yield f"{label}% — {count}"


def top(course, limit):
    previous = None
    for i, (points, sid) in enumerate(course.ranking(limit), start=1):
        if points != previous:
            rank = i
        yield f"{rank}. {sid} {course.student(sid).full_name} — {points:.2f}"
        previous = points


def missing_report(course):
    for student in course:
        missing = course.missing(student.student_id)
        yield f"{student.student_id} {student.full_name} — {', '.join(missing) or 'всё сдано'}"


def profile(course, materialize):
    tracemalloc.reset_peak()
    start = tracemalloc.get_traced_memory()[0]
    rows = report_rows(course)
    if materialize:
        rows = list(rows)
    count = sum(1 for _ in rows)
    return count, tracemalloc.get_traced_memory()[1] - start


def memory(course, detailed=False):
    if not tracemalloc.is_tracing():
        tracemalloc.start()
    current, peak = tracemalloc.get_traced_memory()
    counts = (len(course), len(course.labs), sum(map(len, course.attempts.values())))
    for name, count, collection in zip(("Студенты", "Работы", "Попытки"), counts,
                                       (course.students, course.labs, course.attempts)):
        yield f"{name}: {count}, внешний словарь: {sys.getsizeof(collection)} Б"
    yield f"Текущая память: {current} Б, пиковая память: {peak} Б"
    if detailed:
        for name, mode in (("Список", True), ("Генератор", False)):
            n, size = profile(course, mode)
            yield f"{name}: {n} строк, прирост пика {size} Б"
