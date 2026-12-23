class CourseError(Exception):
    """Ошибка, которую можно показать пользователю."""


class ValidationError(CourseError):
    pass


class DuplicateError(ValidationError):
    pass


class NotFoundError(CourseError):
    pass


class StorageError(CourseError):
    pass
