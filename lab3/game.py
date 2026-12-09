"""Правила «Сапёра», не зависящие от графического интерфейса."""

import random
from collections import deque
from dataclasses import dataclass


@dataclass
class Cell:
    mine: bool = False
    opened: bool = False
    flagged: bool = False
    nearby: int = 0


class Minefield:
    def __init__(self, rows=9, columns=9, mines=10, rng=None):
        if not all(type(value) is int for value in (rows, columns, mines)):
            raise ValueError("Размеры поля и число мин должны быть целыми.")
        if not 5 <= rows <= 30 or not 5 <= columns <= 40:
            raise ValueError("Допустимо 5–30 строк и 5–40 столбцов.")
        if not 1 <= mines < rows * columns:
            raise ValueError("Мин должно быть от 1 до числа клеток минус 1.")
        self.rows = rows
        self.columns = columns
        self.mines = mines
        self.cells = [[Cell() for _ in range(columns)] for _ in range(rows)]
        self.state = "ready"
        self.flags = 0
        self.opened_count = 0
        self.exploded = None
        self.rng = rng if rng is not None else random.Random()

    def neighbors(self, row, column):
        for r in range(max(0, row - 1), min(self.rows, row + 2)):
            for c in range(max(0, column - 1), min(self.columns, column + 2)):
                if (r, c) != (row, column):
                    yield r, c

    def _inside(self, row, column):
        return 0 <= row < self.rows and 0 <= column < self.columns

    def _place_mines(self, row, column):
        safe = {(row, column), *self.neighbors(row, column)}
        positions = [(r, c) for r in range(self.rows)
                     for c in range(self.columns) if (r, c) not in safe]
        # На плотном поле сохраняем безопасность хотя бы первой клетки.
        if len(positions) < self.mines:
            positions = [
                (r, c) for r in range(self.rows)
                for c in range(self.columns) if (r, c) != (row, column)
            ]
        for r, c in self.rng.sample(positions, self.mines):
            self.cells[r][c].mine = True
        for r in range(self.rows):
            for c in range(self.columns):
                self.cells[r][c].nearby = sum(
                    self.cells[nr][nc].mine for nr, nc in self.neighbors(r, c)
                )
        self.state = "playing"

    def toggle_flag(self, row, column):
        if not self._inside(row, column) or self.state in ("won", "lost"):
            return False
        cell = self.cells[row][column]
        if cell.opened:
            return False
        cell.flagged = not cell.flagged
        self.flags += 1 if cell.flagged else -1
        return True

    def open(self, row, column):
        if not self._inside(row, column) or self.state in ("won", "lost"):
            return False
        cell = self.cells[row][column]
        if cell.opened or cell.flagged:
            return False
        if self.state == "ready":
            self._place_mines(row, column)
        if cell.mine:
            cell.opened = True
            self.exploded = row, column
            self.state = "lost"
            return True

        # Очередь позволяет открыть большую пустую область без рекурсии.
        queue = deque([(row, column)])
        visited = {(row, column)}
        while queue:
            r, c = queue.popleft()
            current = self.cells[r][c]
            if current.opened or current.flagged or current.mine:
                continue
            current.opened = True
            self.opened_count += 1
            if current.nearby == 0:
                for position in self.neighbors(r, c):
                    if position not in visited:
                        visited.add(position)
                        queue.append(position)
        if self.opened_count == self.rows * self.columns - self.mines:
            self.state = "won"
        return True
