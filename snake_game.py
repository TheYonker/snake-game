"""
Snake Game (Python + tkinter, no extra installs needed)

Controls:
    Arrow keys   - move the snake
    P            - pause / resume
    Space/Enter  - restart after game over
    Esc          - quit

Rules:
    - The map is a 20 x 20 grid.
    - Eating an apple grows the snake by 1 tile and adds 1 point.
    - The snake dies when its head runs into its own body.
    - The highest score is saved to "highscore.txt" next to this file.
"""

import os
import random
import tkinter as tk

# ---------------------------------------------------------------- settings
GRID_SIZE = 20            # 20 x 20 tiles
CELL = 28                 # pixel size of one tile
HUD_HEIGHT = 48           # height of the score bar above the board
TICK_MS = 120             # milliseconds per move (lower = faster)
WALLS_KILL = True# False: snake wraps around the edges
                          # True:  hitting a wall also ends the game

BOARD_PX = GRID_SIZE * CELL
HIGHSCORE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "highscore.txt")

UP, DOWN, LEFT, RIGHT = (0, -1), (0, 1), (-1, 0), (1, 0)
OPPOSITE = {UP: DOWN, DOWN: UP, LEFT: RIGHT, RIGHT: LEFT}
KEY_TO_DIR = {"Up": UP, "Down": DOWN, "Left": LEFT, "Right": RIGHT}

COLORS = {
    "bg": "#1b1f24",
    "hud": "#111418",
    "grid_a": "#232a31",
    "grid_b": "#262e36",
    "head": "#7ee081",
    "body": "#3fb950",
    "apple": "#f85149",
    "leaf": "#3fb950",
    "text": "#e6edf3",
    "muted": "#8b949e",
    "gold": "#e3b341",
}


# ---------------------------------------------------------------- high score
def load_high_score(path=HIGHSCORE_FILE):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return max(0, int(f.read().strip() or 0))
    except (OSError, ValueError):
        return 0


def save_high_score(score, path=HIGHSCORE_FILE):
    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(str(score))
    except OSError:
        pass  # failing to save should never crash the game


# ---------------------------------------------------------------- game logic
class SnakeLogic:
    """Pure game state with no drawing, so it can be tested on its own."""

    def __init__(self, size=GRID_SIZE, walls_kill=WALLS_KILL, rng=None):
        self.size = size
        self.walls_kill = walls_kill
        self.rng = rng or random.Random()
        self.reset()

    def reset(self):
        mid = self.size // 2
        # head is first; snake starts 3 tiles long facing right
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid)]
        self.direction = RIGHT
        self.pending = []          # queued turns (max 2) so fast taps work
        self.score = 0
        self.alive = True
        self.won = False
        self.apple = self._spawn_apple()

    def _spawn_apple(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(self.size) for y in range(self.size)
                if (x, y) not in occupied]
        return self.rng.choice(free) if free else None

    def queue_turn(self, new_dir):
        """Queue a direction change. Ignores reversing into the body."""
        last = self.pending[-1] if self.pending else self.direction
        if new_dir == last or new_dir == OPPOSITE[last]:
            return
        if len(self.pending) < 2:
            self.pending.append(new_dir)

    def step(self):
        """Advance the game by one move. Returns True if an apple was eaten."""
        if not self.alive:
            return False

        if self.pending:
            self.direction = self.pending.pop(0)

        hx, hy = self.snake[0]
        dx, dy = self.direction
        nx, ny = hx + dx, hy + dy

        if not (0 <= nx < self.size and 0 <= ny < self.size):
            if self.walls_kill:
                self.alive = False
                return False
            nx %= self.size
            ny %= self.size
        new_head = (nx, ny)

        eating = new_head == self.apple
        # When not eating, the tail tile moves away this turn,
        # so the head is allowed to move into it.
        body_to_check = self.snake if eating else self.snake[:-1]
        if new_head in body_to_check:
            self.alive = False
            return False

        self.snake.insert(0, new_head)
        if eating:
            self.score += 1
            self.apple = self._spawn_apple()
            if self.apple is None:          # filled the whole board
                self.won = True
                self.alive = False
        else:
            self.snake.pop()
        return eating


# ---------------------------------------------------------------- window / drawing
class SnakeApp:
    def __init__(self, root):
        self.root = root
        root.title("Snake")
        root.resizable(False, False)

        self.canvas = tk.Canvas(root, width=BOARD_PX,
                                height=BOARD_PX + HUD_HEIGHT,
                                bg=COLORS["bg"], highlightthickness=0)
        self.canvas.pack()

        self.logic = SnakeLogic()
        self.high_score = load_high_score()
        self.paused = False
        self.after_id = None

        root.bind("<KeyPress>", self.on_key)
        root.protocol("WM_DELETE_WINDOW", self.quit)

        self.draw()
        self.schedule()

    # ---- input
    def on_key(self, event):
        key = event.keysym
        if key in KEY_TO_DIR and self.logic.alive and not self.paused:
            self.logic.queue_turn(KEY_TO_DIR[key])
        elif key in ("p", "P") and self.logic.alive:
            self.paused = not self.paused
            self.draw()
        elif key in ("space", "Return") and not self.logic.alive:
            self.restart()
        elif key == "Escape":
            self.quit()

    # ---- loop
    def schedule(self):
        self.after_id = self.root.after(TICK_MS, self.tick)

    def tick(self):
        if not self.paused and self.logic.alive:
            self.logic.step()
            if self.logic.score > self.high_score:
                self.high_score = self.logic.score
            if not self.logic.alive:
                save_high_score(self.high_score)
        self.draw()
        self.schedule()

    def restart(self):
        self.logic.reset()
        self.paused = False
        self.draw()

    def quit(self):
        save_high_score(self.high_score)
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
        self.root.destroy()

    # ---- drawing
    def cell_rect(self, x, y, pad=0):
        x0 = x * CELL + pad
        y0 = HUD_HEIGHT + y * CELL + pad
        return x0, y0, x0 + CELL - 2 * pad, y0 + CELL - 2 * pad

    def draw(self):
        c = self.canvas
        c.delete("all")

        # HUD bar
        c.create_rectangle(0, 0, BOARD_PX, HUD_HEIGHT,
                           fill=COLORS["hud"], width=0)
        c.create_text(14, HUD_HEIGHT // 2, anchor="w", text="SNAKE",
                      fill=COLORS["muted"], font=("Segoe UI", 14, "bold"))
        # Scoreboard + high score in the top right corner
        c.create_text(BOARD_PX - 14, HUD_HEIGHT // 2 - 9, anchor="e",
                      text=f"Score: {self.logic.score}",
                      fill=COLORS["text"], font=("Segoe UI", 12, "bold"))
        c.create_text(BOARD_PX - 14, HUD_HEIGHT // 2 + 10, anchor="e",
                      text=f"Best: {self.high_score}",
                      fill=COLORS["gold"], font=("Segoe UI", 11, "bold"))

        # checkerboard grid
        for y in range(GRID_SIZE):
            for x in range(GRID_SIZE):
                color = COLORS["grid_a"] if (x + y) % 2 == 0 else COLORS["grid_b"]
                c.create_rectangle(*self.cell_rect(x, y), fill=color, width=0)

        # apple
        if self.logic.apple is not None:
            ax, ay = self.logic.apple
            c.create_oval(*self.cell_rect(ax, ay, pad=4),
                          fill=COLORS["apple"], width=0)
            lx0, ly0, lx1, _ = self.cell_rect(ax, ay, pad=4)
            mid = (lx0 + lx1) // 2
            c.create_oval(mid, ly0 - 3, mid + 7, ly0 + 3,
                          fill=COLORS["leaf"], width=0)

        # snake (draw body first, head last so it sits on top)
        for i, (x, y) in enumerate(reversed(self.logic.snake)):
            is_head = i == len(self.logic.snake) - 1
            c.create_rectangle(*self.cell_rect(x, y, pad=2),
                               fill=COLORS["head"] if is_head else COLORS["body"],
                               width=0)

        # overlays
        cx, cy = BOARD_PX // 2, HUD_HEIGHT + BOARD_PX // 2
        if not self.logic.alive:
            title = "YOU WIN!" if self.logic.won else "GAME OVER"
            c.create_rectangle(0, HUD_HEIGHT, BOARD_PX, BOARD_PX + HUD_HEIGHT,
                               fill="black", stipple="gray50", width=0)
            c.create_text(cx, cy - 30, text=title, fill=COLORS["text"],
                          font=("Segoe UI", 28, "bold"))
            c.create_text(cx, cy + 10, text=f"Score: {self.logic.score}",
                          fill=COLORS["text"], font=("Segoe UI", 14))
            c.create_text(cx, cy + 40, text="Press Space or Enter to play again",
                          fill=COLORS["muted"], font=("Segoe UI", 11))
        elif self.paused:
            c.create_text(cx, cy, text="PAUSED", fill=COLORS["text"],
                          font=("Segoe UI", 28, "bold"))


def main():
    root = tk.Tk()
    SnakeApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
