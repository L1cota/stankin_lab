"""Графический интерфейс игры «Сапёр». Запуск: python main.py."""

import logging
import time
import tkinter as tk
from tkinter import messagebox, ttk

from game import Minefield


LEVELS = {"Лёгкий": (9, 9, 10), "Средний": (16, 16, 40),
          "Сложный": (16, 30, 99)}
NUMBER_COLORS = {1: "#1859ae", 2: "#237d43", 3: "#c43131",
                 4: "#683b9b", 5: "#8b4b2d", 6: "#147a85",
                 7: "#202020", 8: "#636363"}


class MinesweeperApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Сапёр — лабораторная работа № 3")
        self.root.report_callback_exception = self.report_error
        self.level = tk.StringVar(value="Лёгкий")
        self.counter = tk.StringVar()
        self.clock = tk.StringVar(value="Время: 0 с")
        self.status = tk.StringVar()
        self.started_at = None
        self.elapsed = 0
        self.timer_id = None
        self.board_bounds = (0, 0, 1)
        self.create_menu()
        self.create_widgets()
        width = min(800, root.winfo_screenwidth() - 60)
        height = min(700, root.winfo_screenheight() - 100)
        root.geometry(f"{width}x{height}")
        root.minsize(min(460, width), min(380, height))
        root.bind("<F2>", lambda event: self.new_game())
        root.bind("<F1>", lambda event: self.show_rules())
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.new_game()

    def create_menu(self):
        menu = tk.Menu(self.root)
        game_menu = tk.Menu(menu, tearoff=False)
        game_menu.add_command(label="Новая игра", accelerator="F2",
                              command=self.new_game)
        game_menu.add_separator()
        for name in LEVELS:
            game_menu.add_radiobutton(label=name, variable=self.level,
                                      value=name, command=self.new_game)
        game_menu.add_command(label="Своё поле…", command=self.custom_game)
        game_menu.add_separator()
        game_menu.add_command(label="Выход", command=self.close)
        menu.add_cascade(label="Игра", menu=game_menu)
        window_menu = tk.Menu(menu, tearoff=False)
        window_menu.add_command(label="Размер окна…", command=self.window_size)
        window_menu.add_command(label="По размеру экрана",
                                command=self.fit_screen)
        menu.add_cascade(label="Окно", menu=window_menu)
        help_menu = tk.Menu(menu, tearoff=False)
        help_menu.add_command(label="Правила", accelerator="F1",
                              command=self.show_rules)
        help_menu.add_command(label="О программе", command=self.show_about)
        menu.add_cascade(label="Справка", menu=help_menu)
        self.root.config(menu=menu)

    def create_widgets(self):
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)
        toolbar = ttk.Frame(self.root, padding=10)
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.columnconfigure(1, weight=1)
        ttk.Label(toolbar, textvariable=self.counter).grid(row=0, column=0)
        ttk.Button(toolbar, text="Новая игра", command=self.new_game).grid(
            row=0, column=1
        )
        ttk.Label(toolbar, textvariable=self.clock).grid(row=0, column=2)
        self.canvas = tk.Canvas(self.root, background="#e8ebee",
                                highlightthickness=0)
        self.canvas.grid(row=1, column=0, sticky="nsew", padx=10)
        self.canvas.bind("<Configure>", lambda event: self.draw())
        self.canvas.bind("<Button-1>", self.left_click)
        self.canvas.bind("<Button-3>", self.right_click)
        self.canvas.bind("<Shift-Button-1>", self.right_click)
        ttk.Label(self.root, textvariable=self.status, padding=10,
                  anchor="center").grid(row=2, column=0, sticky="ew")

    def new_game(self, settings=None):
        if settings is None:
            settings = getattr(self, "settings", LEVELS["Лёгкий"])
            if self.level.get() in LEVELS:
                settings = LEVELS[self.level.get()]
        field = Minefield(*settings)
        self.stop_timer()
        self.field = field
        self.settings = settings
        self.started_at = None
        self.elapsed = 0
        self.clock.set("Время: 0 с")
        self.status.set("ЛКМ — открыть, ПКМ или Shift+ЛКМ — флаг")
        self.refresh()

    def stop_timer(self):
        if self.timer_id is not None:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None

    def tick(self):
        self.timer_id = None
        if self.started_at is not None:
            self.elapsed = int(time.monotonic() - self.started_at)
            self.clock.set(f"Время: {self.elapsed} с")
        if self.field.state == "playing":
            self.timer_id = self.root.after(200, self.tick)

    def position(self, event):
        x, y, size = self.board_bounds
        if event.x < x or event.y < y:
            return None
        column, row = int((event.x - x) // size), int((event.y - y) // size)
        if row >= self.field.rows or column >= self.field.columns:
            return None
        return row, column

    def left_click(self, event):
        position = self.position(event)
        if position is None:
            return
        was_ready = self.field.state == "ready"
        if not self.field.open(*position):
            return
        if was_ready:
            self.started_at = time.monotonic()
            self.tick()
        if self.field.state in ("won", "lost"):
            self.stop_timer()
            self.tick()
            text = "Победа! Все безопасные клетки открыты." if (
                self.field.state == "won"
            ) else "Вы попали на мину. Новая игра — F2."
            self.status.set(text)
        self.refresh()

    def right_click(self, event):
        position = self.position(event)
        if position is not None:
            self.field.toggle_flag(*position)
            self.refresh()
        return "break"

    def refresh(self):
        remaining = self.field.mines - self.field.flags
        self.counter.set(f"Мины − флаги: {remaining}")
        self.draw()

    def draw(self):
        if not hasattr(self, "field"):
            return
        width = max(1, self.canvas.winfo_width())
        height = max(1, self.canvas.winfo_height())
        size = max(1, min((width - 8) / self.field.columns,
                          (height - 8) / self.field.rows, 48))
        x0 = (width - size * self.field.columns) / 2
        y0 = (height - size * self.field.rows) / 2
        self.board_bounds = x0, y0, size
        self.canvas.delete("all")
        finished = self.field.state in ("won", "lost")
        font_size = max(7, int(size * 0.43))
        for r, line in enumerate(self.field.cells):
            for c, cell in enumerate(line):
                x, y = x0 + c * size, y0 + r * size
                fill = "#f4f4f4" if cell.opened else "#bcc8d2"
                text, color = "", "#202020"
                if finished and cell.mine:
                    text = "*"
                    exploded = (r, c) == self.field.exploded
                    fill = "#efaaaa" if exploded else "#ddc9c9"
                    if self.field.state == "won":
                        fill = "#add5b5"
                elif finished and cell.flagged and not cell.mine:
                    text, color = "X", "#b12626"
                elif cell.flagged:
                    text, color = "F", "#b12626"
                elif cell.opened and cell.nearby:
                    text = str(cell.nearby)
                    color = NUMBER_COLORS[cell.nearby]
                self.canvas.create_rectangle(x, y, x + size, y + size,
                                             fill=fill, outline="#8d9ba5")
                if text:
                    self.canvas.create_text(
                        x + size / 2, y + size / 2, text=text, fill=color,
                        font=("Segoe UI", font_size, "bold")
                    )

    def number_dialog(self, title, labels, values, apply):
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.resizable(False, False)
        dialog.transient(self.root)
        content = ttk.Frame(dialog, padding=16)
        content.grid()
        entries = []
        for row, (label, value) in enumerate(zip(labels, values)):
            ttk.Label(content, text=label).grid(
                row=row, column=0, sticky="w", pady=5
            )
            entry = ttk.Entry(content, width=12)
            entry.insert(0, str(value))
            entry.grid(row=row, column=1, padx=(14, 0), pady=5)
            entries.append(entry)

        def submit():
            try:
                numbers = [int(entry.get()) for entry in entries]
                apply(numbers)
            except ValueError as error:
                messagebox.showerror("Проверьте значения", str(error),
                                     parent=dialog)
                return
            dialog.destroy()

        buttons = ttk.Frame(content)
        buttons.grid(row=len(labels), column=0, columnspan=2, pady=(12, 0))
        ttk.Button(buttons, text="Применить", command=submit).pack(
            side="left", padx=4
        )
        ttk.Button(buttons, text="Отмена", command=dialog.destroy).pack(
            side="left"
        )
        dialog.bind("<Return>", lambda event: submit())
        dialog.bind("<Escape>", lambda event: dialog.destroy())
        dialog.grab_set()
        entries[0].focus_set()

    def custom_game(self):
        def apply(numbers):
            self.new_game(numbers)
            self.level.set("Своё поле")

        self.number_dialog("Своё поле",
                           ["Строки (5–30)", "Столбцы (5–40)", "Мины"],
                           self.settings, apply)

    def window_size(self):
        def apply(numbers):
            width, height = numbers
            max_width = self.root.winfo_screenwidth()
            max_height = max(380, self.root.winfo_screenheight() - 100)
            valid_width = 460 <= width <= max_width
            valid_height = 380 <= height <= max_height
            if not valid_width or not valid_height:
                raise ValueError(
                    f"Ширина: 460–{max_width}, высота: 380–{max_height}."
                )
            self.root.geometry(f"{width}x{height}")

        self.number_dialog(
            "Размер окна", ["Ширина, пикс.", "Высота, пикс."],
            [self.root.winfo_width(), self.root.winfo_height()], apply
        )

    def fit_screen(self):
        width = self.root.winfo_screenwidth() - 60
        height = self.root.winfo_screenheight() - 100
        self.root.geometry(f"{width}x{height}+20+20")

    def show_rules(self):
        messagebox.showinfo(
            "Правила игры",
            "Откройте все клетки без мин. Число показывает количество мин "
            "в восьми соседних клетках.\n\n"
            "ЛКМ — открыть клетку. ПКМ или Shift+ЛКМ — поставить "
            "или снять флаг. "
            "Флаг мешает открыть клетку.\n\n"
            "Первый ход безопасен. Пустая область открывается автоматически. "
            "Попадание на мину завершает игру. "
            "Флаги для победы необязательны.\n\n"
            "F2 — новая игра, F1 — правила. Размер окна можно менять мышью "
            "или через меню «Окно». Счётчик мин может быть отрицательным, "
            "если флагов больше, чем мин.", parent=self.root
        )

    def show_about(self):
        messagebox.showinfo("О программе", "Сапёр\nЛабораторная работа № 3\n"
                            "Вариант 2\nPython и Tkinter", parent=self.root)

    def report_error(self, error_type, error, traceback):
        logging.error("Ошибка обработчика",
                      exc_info=(error_type, error, traceback))
        messagebox.showerror("Ошибка", "Не удалось выполнить действие. "
                             "Попробуйте начать новую игру.", parent=self.root)

    def close(self):
        self.stop_timer()
        self.root.destroy()


def main():
    try:
        root = tk.Tk()
    except tk.TclError as error:
        print(f"Не удалось открыть окно Tkinter: {error}")
        return 1
    MinesweeperApp(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
