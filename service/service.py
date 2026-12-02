from datetime import datetime
from database import RequestRepository


class ValidationError(Exception):
    """Исключение при некорректном вводе данных пользователем."""


class RequestService:
    """Слой бизнес-логики приложения."""

    STATUSES = ("Новая", "В работе", "Выполнена")
    PRIORITIES = ("Низкий", "Средний", "Высокий", "Критический")
    ASSIGNEES = ("Не назначен", "Смирнов Д.В.", "Козлов А.И.", "Волков П.С.")

    def __init__(self, repository: RequestRepository):
        self.repo = repository

    def _validate(self, applicant: str, description: str, priority: str, assignee: str, status: str) -> tuple[str, str, str, str, str]:
        applicant_clean = applicant.strip()
        description_clean = description.strip()
        assignee_clean = assignee.strip() or "Не назначен"

        if not applicant_clean:
            raise ValidationError("Поле «ФИО заявителя» обязательно для заполнения.")
        if len(applicant_clean) < 3:
            raise ValidationError("ФИО заявителя должно содержать не менее 3 символов.")
        if not description_clean:
            raise ValidationError("Поле «Описание проблемы» обязательно для заполнения.")
        if priority not in self.PRIORITIES:
            raise ValidationError(f"Недопустимый приоритет: {priority}")
        if status not in self.STATUSES:
            raise ValidationError(f"Недопустимый статус: {status}")

        return applicant_clean, description_clean, priority, assignee_clean, status

    def create_request(self, applicant: str, description: str, priority: str, assignee: str, status: str = "Новая") -> int:
        app_c, desc_c, prio_c, ass_c, stat_c = self._validate(applicant, description, priority, assignee, status)
        created_at = datetime.now().strftime("%d.%m.%Y %H:%M")
        return self.repo.add(created_at, app_c, desc_c, prio_c, ass_c, stat_c)

    def update_request(self, req_id: int, applicant: str, description: str, priority: str, assignee: str, status: str) -> None:
        if not self.repo.get_by_id(req_id):
            raise ValidationError(f"Заявка №{req_id} не найдена в базе данных.")
        app_c, desc_c, prio_c, ass_c, stat_c = self._validate(applicant, description, priority, assignee, status)
        self.repo.update(req_id, app_c, desc_c, prio_c, ass_c, stat_c)

    def delete_request(self, req_id: int) -> None:
        if not self.repo.get_by_id(req_id):
            raise ValidationError(f"Заявка №{req_id} уже удалена или не существует.")
        self.repo.delete(req_id)

    def list_requests(self, search_text: str = "", status: str = "Все", priority: str = "Все", assignee: str = "Все") -> list[dict]:
        return self.repo.get_filtered(search_text, status, priority, assignee)

    def get_statistics(self) -> dict[str, int]:
        raw = self.repo.get_status_counts()
        stats = {status: raw.get(status, 0) for status in self.STATUSES}
        stats["Всего"] = sum(stats.values())
        return stats