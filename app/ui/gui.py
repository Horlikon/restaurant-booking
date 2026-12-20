"""Графический интерфейс администратора зала (tkinter)."""
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import ttk

from ..exceptions import BookingError
from ..models import Status
from ..repositories import GuestRepository, TableRepository
from ..services import GuestService, ReportService, ReservationService, TableService


class BookingApp:
    def __init__(self, conn):
        self.conn = conn
        self.guests = GuestService(conn)
        self.tables = TableService(conn)
        self.res = ReservationService(conn)
        self.reports = ReportService(conn)
        self.root = tk.Tk()
        self.root.title("Бронирование столиков — ресторан")
        self.root.geometry("980x560")
        style = ttk.Style(self.root)
        style.configure("Treeview", rowheight=24, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        self.day = tk.StringVar(value=(datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d"))
        self.msg = tk.StringVar()
        self._build()
        self.refresh()

    # ---------- построение интерфейса ----------
    def _build(self):
        top = ttk.Frame(self.root, padding=6)
        top.pack(fill="x")
        ttk.Label(top, text="Дата (ГГГГ-ММ-ДД):").pack(side="left")
        ttk.Entry(top, textvariable=self.day, width=12).pack(side="left", padx=4)
        ttk.Button(top, text="Показать", command=self.refresh).pack(side="left")
        self.nb = ttk.Notebook(self.root)
        self.nb.pack(fill="both", expand=True, padx=6)
        self._build_schedule()
        self._build_form()
        self._build_tables()
        self._build_report()
        self.status_lbl = tk.Label(self.root, textvariable=self.msg, anchor="w", fg="#1a5d1a")
        self.status_lbl.pack(fill="x", padx=8, pady=4)

    def _build_schedule(self):
        f = ttk.Frame(self.nb, padding=6)
        self.nb.add(f, text="Бронирования на день")
        cols = ("code", "time", "table", "guest", "phone", "n", "status", "comment")
        heads = ("Код", "Время", "Стол", "Гость", "Телефон", "Гостей", "Статус", "Комментарий")
        widths = (130, 100, 50, 150, 120, 60, 120, 160)
        self.tree = ttk.Treeview(f, columns=cols, show="headings", height=14)
        for c, h, w in zip(cols, heads, widths):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor="center" if c in ("table", "n") else "w")
        self.tree.pack(fill="both", expand=True)
        bar = ttk.Frame(f)
        bar.pack(fill="x", pady=4)
        for text, st in (("Подтвердить", Status.CONFIRMED), ("Гости пришли", Status.SEATED),
                         ("Завершить", Status.COMPLETED), ("Отменить", Status.CANCELLED)):
            ttk.Button(bar, text=text, command=lambda s=st: self.change_status(s)).pack(side="left", padx=2)

    def _build_form(self):
        f = ttk.Frame(self.nb, padding=10)
        self.nb.add(f, text="Новая бронь")
        self.form = {}
        fields = (("ФИО гостя", "name", ""), ("Телефон", "phone", "+7"), ("Время (ЧЧ:ММ)", "time", "19:00"),
                  ("Количество гостей", "n", "2"), ("Длительность, мин", "dur", "120"),
                  ("Номер стола (пусто — автоподбор)", "table", ""), ("Комментарий", "comment", ""))
        for row, (label, key, default) in enumerate(fields):
            ttk.Label(f, text=label).grid(row=row, column=0, sticky="w", pady=3)
            var = tk.StringVar(value=default)
            ttk.Entry(f, textvariable=var, width=40).grid(row=row, column=1, sticky="w", pady=3)
            self.form[key] = var
        ttk.Button(f, text="Свободные столы", command=self.show_free).grid(row=8, column=0, pady=8, sticky="w")
        ttk.Button(f, text="Создать бронь", command=self.create).grid(row=8, column=1, pady=8, sticky="w")
        self.free_lbl = ttk.Label(f, text="", foreground="#1f4e79")
        self.free_lbl.grid(row=9, column=0, columnspan=2, sticky="w")

    def _build_tables(self):
        f = ttk.Frame(self.nb, padding=6)
        self.nb.add(f, text="Столы")
        self.tt = ttk.Treeview(f, columns=("num", "cap", "hall"), show="headings", height=10)
        for c, h in zip(("num", "cap", "hall"), ("Номер стола", "Мест", "Зал")):
            self.tt.heading(c, text=h)
            self.tt.column(c, width=160, anchor="center")
        self.tt.pack(fill="both", expand=True)

    def _build_report(self):
        f = ttk.Frame(self.nb, padding=10)
        self.nb.add(f, text="Отчёт")
        self.report_txt = tk.Text(f, height=18, width=100, font=("Consolas", 10))
        self.report_txt.pack(fill="both", expand=True)

    # ---------- действия ----------
    def _ok(self, text):
        self.status_lbl.configure(fg="#1a5d1a")
        self.msg.set(text)

    def _err(self, text):
        self.status_lbl.configure(fg="#b00020")
        self.msg.set("Ошибка: " + text)

    def refresh(self):
        day = self.day.get()
        gr, tr = GuestRepository(self.conn), TableRepository(self.conn)
        halls = {h.id: h.name for h in self.tables.halls.all()}
        self.tree.delete(*self.tree.get_children())
        for r in self.res.day_schedule(day):
            g, t = gr.get(r.guest_id), tr.get(r.table_id)
            self.tree.insert("", "end", iid=str(r.id), values=(
                r.code, f"{r.start_at:%H:%M}–{r.end_at:%H:%M}", t.number, g.full_name, g.phone,
                r.party_size, r.status.value, r.comment or ""))
        self.tt.delete(*self.tt.get_children())
        for t in self.tables.list():
            self.tt.insert("", "end", values=(t.number, t.capacity, halls.get(t.hall_id, "")))
        self.report_txt.delete("1.0", "end")
        lines = [f"Отчёт за {day}", "", "Брони по статусам:"]
        lines += [f"  {k:<18}{v:>4}" for k, v in self.reports.status_summary(day).items()]
        lines += ["", "Загрузка столов (часы работы 12:00–23:00):"]
        lines += [f"  Стол № {n:<3} занято {m:>4} мин  {p:>5}%" for n, m, p in self.reports.table_load(day)]
        self.report_txt.insert("1.0", "\n".join(lines))

    def _start(self):
        return datetime.strptime(f"{self.day.get()} {self.form['time'].get()}", "%Y-%m-%d %H:%M")

    def show_free(self):
        try:
            free = self.res.find_free_tables(self._start(), int(self.form["dur"].get()), int(self.form["n"].get()))
            self.free_lbl.configure(text="Свободные столы: " + (", ".join(
                f"№ {t.number} ({t.capacity} мест)" for t in free) or "нет"))
        except (BookingError, ValueError) as e:
            self._err(str(e))

    def create(self):
        try:
            g = self.guests.find_or_register(self.form["name"].get(), self.form["phone"].get())
            table_id = None
            if self.form["table"].get().strip():
                t = self.tables.repo.get_by_number(int(self.form["table"].get()))
                if t is None:
                    raise BookingError("стол с таким номером не найден")
                table_id = t.id
            r = self.res.create(g.id, table_id, self._start(), int(self.form["n"].get()),
                                int(self.form["dur"].get()), self.form["comment"].get() or None)
            self._ok(f"Бронь {r.code} создана")
            self.refresh()
        except (BookingError, ValueError) as e:
            self._err(str(e))

    def change_status(self, status):
        sel = self.tree.selection()
        if not sel:
            self._err("выберите бронь в списке")
            return
        try:
            r = self.res.change_status(int(sel[0]), status)
            self._ok(f"Статус брони {r.code}: {r.status.value}")
            self.refresh()
        except BookingError as e:
            self._err(str(e))

    def run(self):
        self.root.mainloop()
