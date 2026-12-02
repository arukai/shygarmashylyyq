import sqlite3
from datetime import datetime, timedelta


class RequestRepository:
    """Слой доступа к данным (SQLite)."""

    def __init__(self, db_path: str = "service_requests.db"):
        self.db_path = db_path
        self._init_db()
        self._seed_initial_data()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        query = """
        CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            applicant TEXT NOT NULL,
            description TEXT NOT NULL,
            priority TEXT NOT NULL,
            assignee TEXT NOT NULL,
            status TEXT NOT NULL
        );
        """
        with self._connect() as conn:
            conn.execute(query)

    def _seed_initial_data(self) -> None:
        """Заполняет БД 15 демонстрационными заявками при первом запуске."""
        with self._connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM requests").fetchone()[0]
            if count > 0:
                return

            base_time = datetime.now() - timedelta(days=5)
            sample_data = [
                ("Иванов Алексей Петрович", "Не включается системный блок в каб. 204", "Высокий", "Смирнов Д.В.", "В работе"),
                ("Петрова Мария Сергеевна", "Установка и настройка 1С:Бухгалтерия", "Средний", "Козлов А.И.", "Выполнена"),
                ("Сидоров Николай Иванович", "Замятие бумаги в сетевом принтере HP", "Низкий", "Смирнов Д.В.", "Выполнена"),
                ("Кузнецова Елена Викторовна", "Отсутствует доступ к корпоративной почте", "Высокий", "Волков П.С.", "В работе"),
                ("Морозов Дмитрий Андреевич", "Замена термопасты и чистка ноутбука от пыли", "Низкий", "Не назначен", "Новая"),
                ("Новикова Ольга Павловна", "Синий экран смерти (BSOD) при запуске Excel", "Критический", "Козлов А.И.", "В работе"),
                ("Федоров Сергей Михайлович", "Настройка VPN-подключения для удаленной работы", "Средний", "Волков П.С.", "Выполнена"),
                ("Алексеева Татьяна Юрьевна", "Не работает микрофон и веб-камера в Zoom", "Средний", "Не назначен", "Новая"),
                ("Лебедев Артем Олегович", "Подключение второго монитора и настройка разрешения", "Низкий", "Смирнов Д.В.", "Выполнена"),
                ("Семенова Анна Дмитриевна", "Требуется обновление антивирусных баз", "Средний", "Волков П.С.", "Выполнена"),
                ("Егоров Павел Константинович", "Обрыв интернет-соединения каждые 15 минут", "Высокий", "Козлов А.И.", "В работе"),
                ("Васильева Ирина Николаевна", "Сброс пароля от учетной записи Windows", "Высокий", "Волков П.С.", "Выполнена"),
                ("Зайцев Максим Владимирович", "Установка драйверов для графического планшета", "Низкий", "Не назначен", "Новая"),
                ("Соловьева Наталья Борисовна", "Сбой базы данных складского учета на сервере", "Критический", "Козлов А.И.", "В работе"),
                ("Борисов Роман Евгеньевич", "Замена неисправной компьютерной мыши и клавиатуры", "Низкий", "Не назначен", "Новая"),
            ]

            for idx, (applicant, desc, priority, assignee, status) in enumerate(sample_data):
                dt_str = (base_time + timedelta(hours=idx * 7)).strftime("%d.%m.%Y %H:%M")
                conn.execute(
                    """
                    INSERT INTO requests (created_at, applicant, description, priority, assignee, status)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (dt_str, applicant, desc, priority, assignee, status),
                )

    def add(self, created_at: str, applicant: str, description: str, priority: str, assignee: str, status: str) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO requests (created_at, applicant, description, priority, assignee, status)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (created_at, applicant, description, priority, assignee, status),
            )
            return cur.lastrowid

    def update(self, req_id: int, applicant: str, description: str, priority: str, assignee: str, status: str) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE requests
                SET applicant = ?, description = ?, priority = ?, assignee = ?, status = ?
                WHERE id = ?
                """,
                (applicant, description, priority, assignee, status, req_id),
            )

    def delete(self, req_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM requests WHERE id = ?", (req_id,))

    def get_by_id(self, req_id: int) -> dict | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM requests WHERE id = ?", (req_id,)).fetchone()
            return dict(row) if row else None

    def get_filtered(self, search_text: str = "", status: str = "Все", priority: str = "Все", assignee: str = "Все") -> list[dict]:
        sql = "SELECT * FROM requests WHERE 1=1"
        params = []

        if search_text.strip():
            sql += " AND (LOWER(applicant) LIKE ? OR LOWER(description) LIKE ? OR CAST(id AS TEXT) = ?)"
            pattern = f"%{search_text.strip().lower()}%"
            params.extend([pattern, pattern, search_text.strip()])

        if status != "Все":
            sql += " AND status = ?"
            params.append(status)

        if priority != "Все":
            sql += " AND priority = ?"
            params.append(priority)

        if assignee != "Все":
            sql += " AND assignee = ?"
            params.append(assignee)

        sql += " ORDER BY id DESC"

        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [dict(r) for r in rows]

    def get_status_counts(self) -> dict[str, int]:
        with self._connect() as conn:
            rows = conn.execute("SELECT status, COUNT(*) as cnt FROM requests GROUP BY status").fetchall()
            return {row["status"]: row["cnt"] for row in rows}