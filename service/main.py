import tkinter as tk
from tkinter import ttk, messagebox
from database import RequestRepository
from service import RequestService, ValidationError


class ServiceDeskApp:
    """Графический интерфейс приложения на Tkinter."""

    def __init__(self, root: tk.Tk, service: RequestService):
        self.root = root
        self.service = service
        self.selected_id: int | None = None

        self.root.title("Учёт заявок на техническое обслуживание")
        self.root.geometry("1120x680")
        self.root.minsize(980, 600)

        self._build_ui()
        self._refresh_table()

    def _build_ui(self) -> None:
        # 1. Верхняя панель статистики
        stats_frame = ttk.LabelFrame(self.root, text="Сводка по заявкам", padding=8)
        stats_frame.pack(fill=tk.X, padx=10, pady=(10, 5))

        self.lbl_total = ttk.Label(stats_frame, text="Всего: 0", font=("Segoe UI", 10, "bold"))
        self.lbl_total.pack(side=tk.LEFT, padx=15)

        self.lbl_new = ttk.Label(stats_frame, text="Новая: 0", foreground="#0d6efd", font=("Segoe UI", 10, "bold"))
        self.lbl_new.pack(side=tk.LEFT, padx=15)

        self.lbl_progress = ttk.Label(stats_frame, text="В работе: 0", foreground="#d97706", font=("Segoe UI", 10, "bold"))
        self.lbl_progress.pack(side=tk.LEFT, padx=15)

        self.lbl_done = ttk.Label(stats_frame, text="Выполнена: 0", foreground="#198754", font=("Segoe UI", 10, "bold"))
        self.lbl_done.pack(side=tk.LEFT, padx=15)

        # 2. Панель поиска и фильтрации
        filter_frame = ttk.LabelFrame(self.root, text="Поиск и фильтрация", padding=8)
        filter_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(filter_frame, text="Поиск (№, ФИО, проблема):").pack(side=tk.LEFT, padx=(5, 5))
        self.var_search = tk.StringVar()
        self.var_search.trace_add("write", lambda *_: self._refresh_table())
        ttk.Entry(filter_frame, textvariable=self.var_search, width=26).pack(side=tk.LEFT, padx=(0, 12))

        ttk.Label(filter_frame, text="Статус:").pack(side=tk.LEFT, padx=(0, 5))
        self.var_filter_status = tk.StringVar(value="Все")
        cb_f_status = ttk.Combobox(
            filter_frame, textvariable=self.var_filter_status,
            values=("Все",) + self.service.STATUSES, state="readonly", width=13
        )
        cb_f_status.pack(side=tk.LEFT, padx=(0, 12))
        cb_f_status.bind("<<ComboboxSelected>>", lambda _: self._refresh_table())

        ttk.Label(filter_frame, text="Приоритет:").pack(side=tk.LEFT, padx=(0, 5))
        self.var_filter_priority = tk.StringVar(value="Все")
        cb_f_prio = ttk.Combobox(
            filter_frame, textvariable=self.var_filter_priority,
            values=("Все",) + self.service.PRIORITIES, state="readonly", width=14
        )
        cb_f_prio.pack(side=tk.LEFT, padx=(0, 12))
        cb_f_prio.bind("<<ComboboxSelected>>", lambda _: self._refresh_table())

        ttk.Label(filter_frame, text="Исполнитель:").pack(side=tk.LEFT, padx=(0, 5))
        self.var_filter_assignee = tk.StringVar(value="Все")
        cb_f_ass = ttk.Combobox(
            filter_frame, textvariable=self.var_filter_assignee,
            values=("Все",) + self.service.ASSIGNEES, state="readonly", width=16
        )
        cb_f_ass.pack(side=tk.LEFT, padx=(0, 12))
        cb_f_ass.bind("<<ComboboxSelected>>", lambda _: self._refresh_table())

        ttk.Button(filter_frame, text="Сбросить", command=self._reset_filters).pack(side=tk.LEFT, padx=5)

        # 3. Основная рабочая область (слева форма, справа таблица)
        main_pane = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_pane.pack(fill=tk.BOTH, expand=True, padx=10, pady=(5, 10))

        # Левая карточка: Форма заявки
        form_frame = ttk.LabelFrame(main_pane, text="Карточка заявки", padding=10)
        main_pane.add(form_frame, weight=1)

        self.lbl_mode = ttk.Label(form_frame, text="Режим: Создание новой заявки", font=("Segoe UI", 9, "bold"))
        self.lbl_mode.pack(anchor=tk.W, pady=(0, 8))

        ttk.Label(form_frame, text="ФИО заявителя *:").pack(anchor=tk.W)
        self.var_applicant = tk.StringVar()
        ttk.Entry(form_frame, textvariable=self.var_applicant, width=36).pack(fill=tk.X, pady=(2, 8))

        ttk.Label(form_frame, text="Описание проблемы *:").pack(anchor=tk.W)
        self.txt_description = tk.Text(form_frame, height=5, width=36, font=("Segoe UI", 9))
        self.txt_description.pack(fill=tk.X, pady=(2, 8))

        ttk.Label(form_frame, text="Приоритет *:").pack(anchor=tk.W)
        self.var_priority = tk.StringVar(value="Средний")
        ttk.Combobox(
            form_frame, textvariable=self.var_priority,
            values=self.service.PRIORITIES, state="readonly"
        ).pack(fill=tk.X, pady=(2, 8))

        ttk.Label(form_frame, text="Исполнитель:").pack(anchor=tk.W)
        self.var_assignee = tk.StringVar(value="Не назначен")
        ttk.Combobox(
            form_frame, textvariable=self.var_assignee,
            values=self.service.ASSIGNEES
        ).pack(fill=tk.X, pady=(2, 8))

        ttk.Label(form_frame, text="Статус:").pack(anchor=tk.W)
        self.var_status = tk.StringVar(value="Новая")
        ttk.Combobox(
            form_frame, textvariable=self.var_status,
            values=self.service.STATUSES, state="readonly"
        ).pack(fill=tk.X, pady=(2, 12))

        btn_box = ttk.Frame(form_frame)
        btn_box.pack(fill=tk.X, pady=4)
        ttk.Button(btn_box, text="Создать заявку", command=self._on_create).pack(fill=tk.X, pady=2)
        ttk.Button(btn_box, text="Сохранить изменения", command=self._on_update).pack(fill=tk.X, pady=2)
        ttk.Button(btn_box, text="Удалить заявку", command=self._on_delete).pack(fill=tk.X, pady=2)
        ttk.Button(btn_box, text="Очистить форму", command=self._clear_form).pack(fill=tk.X, pady=(8, 2))

        # Правая часть: Таблица заявок
        table_frame = ttk.LabelFrame(main_pane, text="Журнал заявок", padding=8)
        main_pane.add(table_frame, weight=3)

        columns = ("id", "created_at", "applicant", "description", "priority", "assignee", "status")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")

        headers = {
            "id": ("№", 45),
            "created_at": ("Дата", 115),
            "applicant": ("ФИО заявителя", 175),
            "description": ("Описание проблемы", 250),
            "priority": ("Приоритет", 95),
            "assignee": ("Исполнитель", 120),
            "status": ("Статус", 95),
        }
        for col, (title, width) in headers.items():
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width, anchor=tk.W if col not in ("id", "status") else tk.CENTER)

        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.tree.bind("<<TreeviewSelect>>", self._on_select_row)

    def _refresh_table(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)

        records = self.service.list_requests(
            search_text=self.var_search.get(),
            status=self.var_filter_status.get(),
            priority=self.var_filter_priority.get(),
            assignee=self.var_filter_assignee.get(),
        )
        for row in records:
            self.tree.insert(
                "", tk.END,
                values=(
                    row["id"], row["created_at"], row["applicant"],
                    row["description"], row["priority"], row["assignee"], row["status"]
                )
            )

        stats = self.service.get_statistics()
        self.lbl_total.config(text=f"Всего: {stats['Всего']}")
        self.lbl_new.config(text=f"Новая: {stats['Новая']}")
        self.lbl_progress.config(text=f"В работе: {stats['В работе']}")
        self.lbl_done.config(text=f"Выполнена: {stats['Выполнена']}")

    def _on_select_row(self, _event) -> None:
        selected = self.tree.selection()
        if not selected:
            return
        values = self.tree.item(selected[0], "values")
        self.selected_id = int(values[0])

        self.lbl_mode.config(text=f"Режим: Редактирование заявки №{self.selected_id}")
        self.var_applicant.set(values[2])
        self.txt_description.delete("1.0", tk.END)
        self.txt_description.insert("1.0", values[3])
        self.var_priority.set(values[4])
        self.var_assignee.set(values[5])
        self.var_status.set(values[6])

    def _clear_form(self) -> None:
        self.selected_id = None
        self.lbl_mode.config(text="Режим: Создание новой заявки")
        self.var_applicant.set("")
        self.txt_description.delete("1.0", tk.END)
        self.var_priority.set("Средний")
        self.var_assignee.set("Не назначен")
        self.var_status.set("Новая")
        self.tree.selection_remove(self.tree.selection())

    def _reset_filters(self) -> None:
        self.var_search.set("")
        self.var_filter_status.set("Все")
        self.var_filter_priority.set("Все")
        self.var_filter_assignee.set("Все")
        self._refresh_table()

    def _on_create(self) -> None:
        try:
            new_id = self.service.create_request(
                applicant=self.var_applicant.get(),
                description=self.txt_description.get("1.0", tk.END),
                priority=self.var_priority.get(),
                assignee=self.var_assignee.get(),
                status=self.var_status.get(),
            )
            self._clear_form()
            self._refresh_table()
            messagebox.showinfo("Успех", f"Заявка №{new_id} успешно зарегистрирована.")
        except ValidationError as exc:
            messagebox.showwarning("Ошибка ввода", str(exc))
        except Exception as exc:
            messagebox.showerror("Системная ошибка", f"Не удалось создать заявку: {exc}")

    def _on_update(self) -> None:
        if self.selected_id is None:
            messagebox.showwarning("Внимание", "Сначала выберите заявку в таблице для редактирования.")
            return
        try:
            self.service.update_request(
                req_id=self.selected_id,
                applicant=self.var_applicant.get(),
                description=self.txt_description.get("1.0", tk.END),
                priority=self.var_priority.get(),
                assignee=self.var_assignee.get(),
                status=self.var_status.get(),
            )
            updated_id = self.selected_id
            self._clear_form()
            self._refresh_table()
            messagebox.showinfo("Успех", f"Изменения по заявке №{updated_id} сохранены.")
        except ValidationError as exc:
            messagebox.showwarning("Ошибка ввода", str(exc))
        except Exception as exc:
            messagebox.showerror("Системная ошибка", f"Не удалось обновить заявку: {exc}")

    def _on_delete(self) -> None:
        if self.selected_id is None:
            messagebox.showwarning("Внимание", "Выберите заявку в таблице, которую необходимо удалить.")
            return
        confirm = messagebox.askyesno(
            "Подтверждение удаления",
            f"Вы действительно хотите безвозвратно удалить заявку №{self.selected_id}?"
        )
        if not confirm:
            return
        try:
            deleted_id = self.selected_id
            self.service.delete_request(deleted_id)
            self._clear_form()
            self._refresh_table()
            messagebox.showinfo("Удалено", f"Заявка №{deleted_id} удалена.")
        except Exception as exc:
            messagebox.showerror("Ошибка", f"Не удалось удалить заявку: {exc}")


if __name__ == "__main__":
    repository = RequestRepository("service_requests.db")
    request_service = RequestService(repository)
    root_window = tk.Tk()
    app = ServiceDeskApp(root_window, request_service)
    root_window.mainloop()