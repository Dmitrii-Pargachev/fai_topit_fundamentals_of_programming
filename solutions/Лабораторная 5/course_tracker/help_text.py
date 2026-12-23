"""Справка для интерактивной консоли CourseTracker."""

OVERVIEW = """CourseTracker  /  Команды
help all   — все команды с пояснениями и примерами
help student add  — синтаксис одной команды

  help student     Студенты     add, list, show, search, deactivate, activate
  help lab         Работы       add, list, show, search
  help submit      Сдача        submit, submission accept/reject, history
  help report      Отчёты       report student/group/lab/missing, top
  help undo        Отмена       undo, snapshot create/restore
  help files       Файлы        import, export, save, exit
  help memory      Память       memory, memory profile

Быстрый старт на пустом курсе
  student add s01 "Дмитрий Паргачев" K3121
  lab add lab_01 "Основы Python" 100 2026-12-30 python
  submit s01 lab_01 70 "Первая попытка"
  submission accept s01 lab_01 1
  report student s01

s01 — код студента, lab_01 — код работы, 70 — балл, 1 — номер попытки.
save сохраняет курс. exit сохраняет курс и завершает программу."""

SYNTAX = """Вводите команды по одной. Вместо <...> подставьте своё значение.
<студент> и <работа> — коды, например s01 и lab_01. <номер> — номер попытки.
[ ] означают необязательную часть, | разделяет варианты. Скобки не вводите.
Текст с пробелами заключайте в двойные кавычки. Дробные баллы пишите с точкой."""

# Раздел, синтаксис команды, назначение и пример ввода.
SECTIONS = {
    "student": ("Студенты", [
        ('student add <студент> "<ФИО>" <группа>',
         "Зарегистрировать студента. Код уникален и не содержит пробелов.",
         'student add s01 "Дмитрий Паргачев" K3121'),
        ("student list [name|group|id]",
         "Список по имени (по умолчанию), группе или коду.", "student list group"),
        ("student show <студент>", "Карточка студента и его статус.", "student show s01"),
        ("student search <текст>", "Поиск по имени, группе или коду без учёта регистра.",
         "student search паргач"),
        ("student deactivate <студент>", "Запретить новые сдачи, сохранив историю.",
         "student deactivate s01"),
        ("student activate <студент>", "Снова разрешить сдачи.", "student activate s01"),
    ]),
    "lab": ("Лабораторные работы", [
        ('lab add <работа> "<название>" <максимум> <дата> <теги> ["описание"]',
         'Дата в формате ГГГГ-ММ-ДД. Теги через запятую без пробелов или "".',
         'lab add lab_01 "Основы Python" 100 2026-12-30 python,types'),
        ("lab list", "Показать все работы, сроки и максимальные баллы.", ""),
        ("lab show <работа>", "Показать одну работу по коду.", "lab show lab_01"),
        ("lab search <текст>", "Поиск по названию, описанию или тегам.", "lab search python"),
    ]),
    "submit": ("Сдача и проверка", [
        ('submit <студент> <работа> <балл> ["комментарий"]',
         "Добавить попытку. Номер для этой пары назначается автоматически.",
         'submit s01 lab_01 70 "Первая попытка"'),
        ("submission accept <студент> <работа> <номер>",
         "Принять попытку. Последнее число — её номер из history.",
         "submission accept s01 lab_01 1"),
        ('submission reject <студент> <работа> <номер> "<причина>"',
         "Отклонить попытку. Для нового балла добавьте пересдачу через submit.",
         'submission reject s01 lab_01 1 "Исправить ошибки"'),
        ("history <студент>", "submitted — на проверке, accepted — принята, rejected — отклонена.",
         "history s01"),
    ]),
    "report": ("Отчёты и рейтинг", [
        ("report student <студент>", "Прогресс, лучшие баллы и среднее без отклонённых.",
         "report student s01"),
        ("report group", "Статистика и рейтинг всего курса.", ""),
        ("report lab <работа>", "Сколько студентов сдали работу и как распределились баллы.",
         "report lab lab_01"),
        ("report missing", "Работы без принятой попытки у каждого студента.", ""),
        ("top <количество>", "Лидеры по сумме лучших принятых баллов. При равенстве выводятся все\n"
         "    студенты с результатом на границе отбора.", "top 3"),
    ]),
    "undo": ("Отмена и снимки", [
        ("undo", "Отменить последнее изменение курса. Просмотр истории не мешает отмене.", ""),
        ("snapshot create", "Запомнить курс до выхода. Заменяет предыдущий ручной снимок.", ""),
        ("snapshot restore", "Вернуть состояние из ручного снимка. Для записи на диск введите save.", ""),
    ]),
    "files": ("Импорт, экспорт и сохранение", [
        ("import students <путь.csv>", "Загрузить студентов. Повторные коды будут отклонены.",
         "import students data/students.csv"),
        ("import submissions <путь.csv>", "Для примера нужны lab_01 и студенты из data/students.csv.",
         "import submissions data/submissions.csv"),
        ("export json <путь.json>", "Выгрузить копию всего курса.", "export json exports/report.json"),
        ("export csv <путь.csv>", "Выгрузить таблицу попыток.", "export csv exports/report.csv"),
        ("save", "Сохранить курс в data/course.json и продолжить работу.", ""),
        ("exit", "Сохранить курс и выйти.", ""),
    ]),
    "memory": ("Память", [
        ("memory", "Число объектов, размер словарей, текущая и пиковая память.", ""),
        ("memory profile", "Сравнить дополнительную память списка и генератора при обходе отчёта.", ""),
    ]),
}


def show_help(words):
    """Показать обзор, раздел или одну команду по её имени."""
    topic = " ".join(words).strip().lower()
    if not topic:
        return OVERVIEW
    blocks = []
    for key, (title, entries) in SECTIONS.items():
        lines = []
        for syntax, description, example in entries:
            name = syntax.split(" <")[0].split(" [")[0]
            if topic in ("all", key, name) or name.startswith(topic + " "):
                lines.append(f"  {syntax}\n    {description}")
                if example:
                    lines[-1] += f"\n    Пример  {example}"
        if lines:
            blocks.append(title + "\n" + "\n\n".join(lines))
    if not blocks:
        return "Раздел не найден. Введите help для списка тем."
    return "\n\n".join([SYNTAX, *blocks])
