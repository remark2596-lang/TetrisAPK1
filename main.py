import pygame
import random
import sys
import os
import json
import math

# --- Инициализация ---
pygame.init()
info = pygame.display.Info()
WIDTH, HEIGHT = info.current_w, info.current_h

COLS, ROWS = 10, 20
TOP_BAR = 30
MARGIN_X = 2
MARGIN_Y = 2

BLACK = (10, 10, 15)
BG_DARK = (15, 15, 25)
BG_LIGHT = (30, 30, 50)
GRID_COLOR = (45, 45, 65)
WHITE = (240, 240, 240)
GRAY = (130, 130, 150)
ACCENT = (80, 200, 255)
ACCENT2 = (240, 200, 60)

COLORS = [
    (0, 240, 240), (240, 240, 0), (160, 0, 240),
    (0, 240, 0), (240, 0, 0), (0, 0, 240), (240, 160, 0),
]
SHAPES = [
    [[1, 1, 1, 1]], [[1, 1], [1, 1]], [[0, 1, 0], [1, 1, 1]],
    [[0, 1, 1], [1, 1, 0]], [[1, 1, 0], [0, 1, 1]], [[1, 0, 0], [1, 1, 1]],
    [[0, 0, 1], [1, 1, 1]],
]

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HIGHSCORE_FILE = os.path.join(BASE_DIR, "highscore.json")
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")

screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
pygame.display.set_caption("Tetris Neon")
clock = pygame.time.Clock()

DEFAULT_SETTINGS = {"show_buttons": True, "sound": True, "rows": 20}

def load_settings():
    s = DEFAULT_SETTINGS.copy()
    try:
        with open(SETTINGS_FILE, "r") as f: s.update(json.load(f))
    except Exception: pass
    return s

def save_settings(s):
    try:
        with open(SETTINGS_FILE, "w") as f: json.dump(s, f)
    except Exception: pass

settings = load_settings()
ROWS = int(settings.get("rows", 20))

try:
    pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
    SOUND_OK = True
except Exception:
    SOUND_OK = False

def tone(freq, ms, vol=0.25):
    if not SOUND_OK or not settings.get("sound", True): return
    try:
        n = int(22050 * ms / 1000)
        buf = bytearray()
        for i in range(n):
            v = int(32767 * vol * math.sin(2 * math.pi * freq * i / 22050))
            buf += int(v).to_bytes(2, "little", signed=True)
        snd = pygame.mixer.Sound(buffer=bytes(buf))
        snd.play()
    except Exception: pass

class Bag:
    def __init__(self):
        self.queue = []
        self.refill()
    def refill(self):
        b = list(range(len(SHAPES)))
        random.shuffle(b)
        self.queue.extend(b)
    def next(self):
        if len(self.queue) < 2: self.refill()
        return self.queue.pop(0)
    def peek(self): return self.queue[0]

def make_piece(index):
    return {
        "shape": [row[:] for row in SHAPES[index]],
        "color": COLORS[index],
        "x": COLS // 2 - len(SHAPES[index][0]) // 2,
        "y": 0,
        "draw_x": float(COLS // 2 - len(SHAPES[index][0]) // 2),
        "draw_y": 0.0
    }

def load_highscore():
    try:
        with open(HIGHSCORE_FILE, "r") as f: return json.load(f).get("high", 0)
    except Exception: return 0

def save_highscore(v):
    try:
        with open(HIGHSCORE_FILE, "w") as f: json.dump({"high": v}, f)
    except Exception: pass

def rotate(shape): return [list(r) for r in zip(*shape[::-1])]

def collides(board, piece, dx=0, dy=0, shape=None):
    s = shape if shape is not None else piece["shape"]
    for y, row in enumerate(s):
        for x, c in enumerate(row):
            if c:
                px = piece["x"] + x + dx
                py = piece["y"] + y + dy
                if px < 0 or px >= COLS or py >= ROWS: return True
                if py >= 0 and board[py][px]: return True
    return False

def ghost_y(board, piece):
    dy = 0
    while not collides(board, piece, dy=dy + 1): dy += 1
    return piece["y"] + dy

def merge(board, piece):
    for y, row in enumerate(piece["shape"]):
        for x, c in enumerate(row):
            if c and piece["y"] + y >= 0:
                board[piece["y"] + y][piece["x"] + x] = piece["color"]

def clear_lines(board):
    nb = [r for r in board if not all(r)]
    cleared = ROWS - len(nb)
    for _ in range(cleared): nb.insert(0, [None] * COLS)
    return nb, cleared

CELL = 20
PLAY_W = 200
PLAY_H = 400
PLAY_X = 0
PLAY_Y = 0

def make_layout():
    global CELL, PLAY_W, PLAY_H, PLAY_X, PLAY_Y
    cell_w = (WIDTH - MARGIN_X * 2) // COLS
    cell_h = (HEIGHT - TOP_BAR - MARGIN_Y * 2) // ROWS
    CELL = max(10, min(cell_w, cell_h))
    PLAY_W = COLS * CELL
    PLAY_H = ROWS * CELL
    PLAY_X = (WIDTH - PLAY_W) // 2
    PLAY_Y = TOP_BAR + (HEIGHT - TOP_BAR - PLAY_H) // 2

make_layout()

font_title = pygame.font.SysFont("Arial", max(40, WIDTH // 8), bold=True)
font_btn = pygame.font.SysFont("Arial", max(20, WIDTH // 22), bold=True)
font_small = pygame.font.SysFont("Arial", max(13, WIDTH // 40))

def draw_gradient_bg():
    for y in range(HEIGHT):
        color = (
            int(BG_DARK[0] + (BG_LIGHT[0] - BG_DARK[0]) * (y / HEIGHT)),
            int(BG_DARK[1] + (BG_LIGHT[1] - BG_DARK[1]) * (y / HEIGHT)),
            int(BG_DARK[2] + (BG_LIGHT[2] - BG_DARK[2]) * (y / HEIGHT))
        )
        pygame.draw.line(screen, color, (0, y), (WIDTH, y))

def draw_glass_panel(rect, color=(255, 255, 255), alpha=30, border_alpha=100):
    s = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
    s.fill((*color, alpha))
    screen.blit(s, rect.topleft)
    pygame.draw.rect(screen, (*color, border_alpha), rect, 2, border_radius=10)

def draw_neon_block(x, y, color, alpha=255, size=CELL):
    rect = pygame.Rect(x, y, size, size)
    if alpha < 255:
        s = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.rect(s, (*color, alpha), s.get_rect(), border_radius=4)
        screen.blit(s, rect)
        return
    pygame.draw.rect(screen, color, rect, border_radius=4)
    lighter = (min(color[0]+70, 255), min(color[1]+70, 255), min(color[2]+70, 255))
    pygame.draw.rect(screen, lighter, rect.inflate(-4, -4), border_radius=2)
    pygame.draw.line(screen, (255,255,255,180), (rect.x+2, rect.y+2), (rect.x+rect.w-4, rect.y+2), 2)

def draw_button_rect(rect, label, hover=False, color=ACCENT):
    draw_glass_panel(rect, color=color, alpha=60 if hover else 20, border_alpha=255 if hover else 100)
    txt = font_btn.render(label, True, WHITE)
    screen.blit(txt, txt.get_rect(center=rect.center))

def draw_mini_piece(shape, color, cx, cy, mini=12, alpha=255):
    w, h = len(shape[0]) * mini, len(shape) * mini
    ox, oy = cx - w // 2, cy - h // 2
    for y, row in enumerate(shape):
        for x, c in enumerate(row):
            if c: draw_neon_block(ox + x * mini, oy + y * mini, color, alpha, mini)

def menu_loop():
    high = load_highscore()
    t = 0
    particles = [{"x": random.randint(0, WIDTH), "y": random.randint(0, HEIGHT), 
                  "s": random.uniform(1, 4), "sp": random.uniform(0.5, 2)} for _ in range(30)]
    
    while True:
        t += 1
        draw_gradient_bg()
        
        for p in particles:
            p["y"] -= p["sp"]
            if p["y"] < -10: p["y"] = HEIGHT + 10; p["x"] = random.randint(0, WIDTH)
            pygame.draw.circle(screen, (*ACCENT, 50), (int(p["x"]), int(p["y"])), int(p["s"]))

        for i in range(6):
            idx = (i + t // 120) % len(SHAPES)
            x = (i * 180 + t // 3) % (WIDTH + 100) - 50
            y = (t * 1.5 + i * 250) % (HEIGHT + 100) - 50
            draw_mini_piece(SHAPES[idx], COLORS[idx], x, y, mini=max(10, WIDTH // 40), alpha=40)

        title_shadow = font_title.render("TETRIS", True, ACCENT)
        title = font_title.render("TETRIS", True, WHITE)
        screen.blit(title_shadow, title_shadow.get_rect(center=(WIDTH // 2 + 3, HEIGHT // 5 + 3)))
        screen.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 5)))

        bw, bh = min(WIDTH - 80, 340), max(55, HEIGHT // 12)
        bx = (WIDTH - bw) // 2
        gap = bh + 16
        by0 = HEIGHT // 2 - bh

        btn_play   = pygame.Rect(bx, by0,             bw, bh)
        btn_sett   = pygame.Rect(bx, by0 + gap,       bw, bh)
        btn_high   = pygame.Rect(bx, by0 + gap * 2,   bw, bh)
        btn_exit   = pygame.Rect(bx, by0 + gap * 3,   bw, bh)

        mouse = pygame.mouse.get_pos()
        for rect, label in [(btn_play, "ИГРАТЬ"), (btn_sett, "НАСТРОЙКИ"), (btn_high, f"РЕКОРД: {high}"), (btn_exit, "ВЫХОД")]:
            draw_button_rect(rect, label, rect.collidepoint(mouse))

        pygame.display.flip()

        for e in pygame.event.get():
            if e.type == pygame.QUIT: return "quit"
            if e.type in (pygame.MOUSEBUTTONDOWN, pygame.FINGERDOWN):
                pos = (int(e.x * WIDTH), int(e.y * HEIGHT)) if e.type == pygame.FINGERDOWN else e.pos
                if btn_play.collidepoint(pos): tone(660, 60); return "play"
                if btn_sett.collidepoint(pos): tone(520, 60); settings_loop()
                if btn_exit.collidepoint(pos): return "quit"
        clock.tick(60)

def settings_loop():
    global ROWS
    while True:
        draw_gradient_bg()
        title = font_title.render("НАСТРОЙКИ", True, WHITE)
        screen.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 6)))

        bw, bh = min(WIDTH - 80, 360), max(55, HEIGHT // 13)
        bx = (WIDTH - bw) // 2
        gap = bh + 14
        by0 = HEIGHT // 3

        b_buttons = pygame.Rect(bx, by0,             bw, bh)
        b_sound   = pygame.Rect(bx, by0 + gap,       bw, bh)
        b_rows    = pygame.Rect(bx, by0 + gap * 2,   bw, bh)
        b_back    = pygame.Rect(bx, by0 + gap * 3,   bw, bh)

        mouse = pygame.mouse.get_pos()
        draw_button_rect(b_buttons, f"Кнопки: {'ВКЛ' if settings['show_buttons'] else 'ВЫКЛ'}", b_buttons.collidepoint(mouse))
        draw_button_rect(b_sound, f"Звук: {'ВКЛ' if settings['sound'] else 'ВЫКЛ'}", b_sound.collidepoint(mouse))
        draw_button_rect(b_rows, f"Высота поля: {settings['rows']}", b_rows.collidepoint(mouse))
        draw_button_rect(b_back, "Назад", b_back.collidepoint(mouse), color=(100, 100, 130))
        pygame.display.flip()

        for e in pygame.event.get():
            if e.type == pygame.QUIT: return
            if e.type in (pygame.MOUSEBUTTONDOWN, pygame.FINGERDOWN):
                pos = (int(e.x * WIDTH), int(e.y * HEIGHT)) if e.type == pygame.FINGERDOWN else e.pos
                if b_buttons.collidepoint(pos):
                    settings["show_buttons"] = not settings["show_buttons"]; save_settings(settings); tone(600, 50)
                elif b_sound.collidepoint(pos):
                    settings["sound"] = not settings["sound"]; save_settings(settings)
                    if settings["sound"]: tone(700, 50)
                elif b_rows.collidepoint(pos):
                    options = [16, 18, 20, 22, 24]
                    i = options.index(settings["rows"]) if settings["rows"] in options else 2
                    settings["rows"] = options[(i + 1) % len(options)]
                    save_settings(settings); tone(650, 50)
                    ROWS = settings["rows"]; make_layout()
                elif b_back.collidepoint(pos): tone(500, 60); return
        clock.tick(60)

def draw_cell(x, y, color, alpha=255):
    draw_neon_block(PLAY_X + x * CELL, PLAY_Y + y * CELL, color, alpha, CELL)

def draw_board(board):
    frame = pygame.Rect(PLAY_X - 1, PLAY_Y - 1, PLAY_W + 2, PLAY_H + 2)
    draw_glass_panel(frame, color=(0,0,0), alpha=90, border_alpha=150)
    
    for y in range(ROWS):
        for x in range(COLS):
            if board[y][x]: draw_cell(x, y, board[y][x])
            else:
                rect = pygame.Rect(PLAY_X + x * CELL, PLAY_Y + y * CELL, CELL, CELL)
                pygame.draw.rect(screen, GRID_COLOR, rect, 1)

def draw_piece(piece, dt):
    tx, ty = float(piece["x"]), float(piece["y"])
    smooth_factor = 1.0 - math.pow(0.0001, dt / 1000.0)
    piece["draw_x"] += (tx - piece["draw_x"]) * smooth_factor
    piece["draw_y"] += (ty - piece["draw_y"]) * smooth_factor
    if abs(tx - piece["draw_x"]) < 0.01: piece["draw_x"] = tx
    if abs(ty - piece["draw_y"]) < 0.01: piece["draw_y"] = ty

    px, py = PLAY_X + piece["draw_x"] * CELL, PLAY_Y + piece["draw_y"] * CELL
    for y, row in enumerate(piece["shape"]):
        for x, c in enumerate(row):
            if c and piece["y"] + y >= 0:
                draw_neon_block(int(px + x * CELL), int(py + y * CELL), piece["color"], 255, CELL)

def draw_ghost(board, piece):
    gy = ghost_y(board, piece)
    if gy == piece["y"]: return
    for y, row in enumerate(piece["shape"]):
        for x, c in enumerate(row):
            if c and 0 <= gy + y < ROWS: draw_cell(piece["x"] + x, gy + y, piece["color"], alpha=60)

def draw_top_bar(score, high, level):
    draw_glass_panel(pygame.Rect(0, 0, WIDTH, TOP_BAR), color=(0,0,0), alpha=120, border_alpha=0)
    y = TOP_BAR // 2
    f1 = pygame.font.SysFont("Arial", max(14, CELL // 2 + 2), bold=True)
    f2 = pygame.font.SysFont("Arial", max(12, CELL // 2), bold=True)
    s1 = f1.render(f"{score}", True, WHITE)
    s2 = f2.render(f"РЕКОРД {high}", True, ACCENT2)
    s3 = f2.render(f"УР {level}", True, ACCENT)
    screen.blit(s1, (15, y - s1.get_height() // 2))
    screen.blit(s2, (WIDTH // 2 - s2.get_width() // 2, y - s2.get_height() // 2))
    screen.blit(s3, (WIDTH - s3.get_width() - 15, y - s3.get_height() // 2))

def draw_next_preview(np):
    if not np: return
    mini = max(8, CELL // 2)
    total_w, total_h = len(np["shape"][0]) * mini, len(np["shape"]) * mini
    bx, by = PLAY_X + PLAY_W - total_w - 10, PLAY_Y + 10
    draw_glass_panel(pygame.Rect(bx - 5, by - 5, total_w + 10, total_h + 10), color=(0,0,0), alpha=100, border_alpha=100)
    for sy, row in enumerate(np["shape"]):
        for sx, c in enumerate(row):
            if c: draw_neon_block(bx + sx * mini, by + sy * mini, np["color"], 255, mini)

BTN_H, BTN_W, BTN_Y = 0, 0, 0
buttons = {}
btn_labels = {"left": "◀", "rotate": "⟳", "right": "▶", "down": "▼", "drop": "⤓"}
PAUSE_BTN = pygame.Rect(5, 5, TOP_BAR - 10, TOP_BAR - 10)

def rebuild_buttons():
    global BTN_H, BTN_W, BTN_Y, buttons
    BTN_H = max(40, min(60, CELL * 2))
    BTN_W = max(45, min(75, CELL * 2))
    BTN_GAP = max(8, CELL // 3)
    BTN_Y = HEIGHT - BTN_H - 15
    total_btns_w = 5 * BTN_W + 4 * BTN_GAP
    start_x = PLAY_X + (PLAY_W - total_btns_w) // 2
    buttons = {
        "left":   pygame.Rect(start_x + 0 * (BTN_W + BTN_GAP), BTN_Y, BTN_W, BTN_H),
        "rotate": pygame.Rect(start_x + 1 * (BTN_W + BTN_GAP), BTN_Y, BTN_W, BTN_H),
        "right":  pygame.Rect(start_x + 2 * (BTN_W + BTN_GAP), BTN_Y, BTN_W, BTN_H),
        "down":   pygame.Rect(start_x + 3 * (BTN_W + BTN_GAP), BTN_Y, BTN_W, BTN_H),
        "drop":   pygame.Rect(start_x + 4 * (BTN_W + BTN_GAP), BTN_Y, BTN_W, BTN_H),
    }
rebuild_buttons()

def draw_buttons(pressed):
    if not settings.get("show_buttons", True): return
    f = pygame.font.SysFont("Arial", max(14, CELL // 2 + 4), bold=True)
    for name, rect in buttons.items():
        is_pressed = name in pressed
        draw_glass_panel(rect, color=ACCENT if is_pressed else WHITE, alpha=80 if is_pressed else 20, border_alpha=200 if is_pressed else 80)
        txt = f.render(btn_labels[name], True, WHITE)
        screen.blit(txt, txt.get_rect(center=rect.center))

def draw_pause_icon(paused):
    draw_glass_panel(PAUSE_BTN, color=(0,0,0), alpha=80, border_alpha=80)
    f = pygame.font.SysFont("Arial", max(12, TOP_BAR - 14), bold=True)
    txt = f.render("▶" if paused else "II", True, WHITE)
    screen.blit(txt, txt.get_rect(center=PAUSE_BTN.center))

def draw_pause_overlay():
    ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    ov.fill((0, 0, 0, 190)); screen.blit(ov, (0, 0))
    f1 = pygame.font.SysFont("Arial", max(28, WIDTH // 12), bold=True)
    f2 = pygame.font.SysFont("Arial", max(18, WIDTH // 22), bold=True)
    t1 = f1.render("ПАУЗА", True, WHITE)
    t2 = f2.render("тап — продолжить", True, ACCENT)
    t3 = f2.render("кнопка меню — выход", True, GRAY)
    screen.blit(t1, t1.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 40)))
    screen.blit(t2, t2.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 10)))
    screen.blit(t3, t3.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 50)))

    bw, bh = min(WIDTH - 80, 260), 60
    bx, by = (WIDTH - bw) // 2, HEIGHT // 2 + 90
    rect = pygame.Rect(bx, by, bw, bh)
    draw_button_rect(rect, "В МЕНЮ", False, color=(200, 60, 60))
    return rect

def game_over_screen(score, high):
    draw_gradient_bg()
    f1 = pygame.font.SysFont("Arial", max(30, WIDTH // 10), bold=True)
    f2 = pygame.font.SysFont("Arial", max(20, WIDTH // 20), bold=True)
    t1 = f1.render("GAME OVER", True, (255, 60, 60))
    t2 = f2.render(f"Счёт: {score}", True, WHITE)
    t3 = f2.render(f"Рекорд: {high}", True, ACCENT2)
    screen.blit(t1, t1.get_rect(center=(WIDTH // 2, HEIGHT // 3)))
    screen.blit(t2, t2.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 20)))
    screen.blit(t3, t3.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 20)))

    bw, bh = min(WIDTH - 80, 300), 60
    bx = (WIDTH - bw) // 2
    r_again = pygame.Rect(bx, HEIGHT // 2 + 90, bw, bh)
    r_menu  = pygame.Rect(bx, HEIGHT // 2 + 90 + bh + 15, bw, bh)

    while True:
        mouse = pygame.mouse.get_pos()
        draw_button_rect(r_again, "ЗАНОВО", r_again.collidepoint(mouse), color=(60, 200, 90))
        draw_button_rect(r_menu, "В МЕНЮ", r_menu.collidepoint(mouse), color=(200, 60, 60))
        pygame.display.flip()
        for e in pygame.event.get():
            if e.type == pygame.QUIT: return "quit"
            if e.type in (pygame.MOUSEBUTTONDOWN, pygame.FINGERDOWN):
                pos = (int(e.x * WIDTH), int(e.y * HEIGHT)) if e.type == pygame.FINGERDOWN else e.pos
                if r_again.collidepoint(pos): return "again"
                if r_menu.collidepoint(pos): return "menu"

def play_game():
    high = load_highscore()
    bag = Bag()
    board = [[None] * COLS for _ in range(ROWS)]
    current = make_piece(bag.next())
    next_piece = make_piece(bag.peek())
    score, level, fall_time, fall_speed, paused = 0, 1, 0, 500, False

    swipe_start, swipe_moved = None, False
    MOVE_INTERVAL, MOVE_SPEED, SOFT_INTERVAL = 180, 100, 60
    ROTATE_COOLDOWN, SWIPE_STEP_PX = 200, max(20, CELL // 2)
    last_move_time, last_soft_time, last_rotate_time = 0, 0, 0
    move_dir, soft_hold, last_press = 0, False, {}

    def spawn_next():
        nonlocal current, score, level, fall_speed, board, high, next_piece
        current = make_piece(bag.next())
        next_piece = make_piece(bag.peek())
        if collides(board, current):
            if score > high: high = score; save_highscore(high)
            tone(220, 400, 0.35); return "dead"

    def lock_piece():
        nonlocal board, score, level, fall_speed, high
        merge(board, current)
        board, cleared = clear_lines(board)
        if cleared:
            score += cleared * 100 * level
            level = score // 1000 + 1
            fall_speed = max(100, 500 - (level - 1) * 40)
            if score > high: high = score; save_highscore(high)
            tone(880 + cleared * 80, 60)
        else: tone(300, 30, 0.15)
        if spawn_next() == "dead": return "dead"

    def move(dx):
        nonlocal last_move_time
        current["x"] += dx
        if collides(board, current): current["x"] -= dx
        else: tone(400, 15, 0.08); last_move_time = pygame.time.get_ticks()

    def do_rotate():
        nonlocal last_rotate_time
        rotated = rotate(current["shape"]); old = current["shape"]; current["shape"] = rotated
        if collides(board, current):
            for dx in (-1, 1, -2, 2):
                if not collides(board, current, dx=dx):
                    current["x"] += dx; tone(520, 20, 0.1)
                    last_rotate_time = pygame.time.get_ticks(); return
            current["shape"] = old
        else: tone(520, 20, 0.1); last_rotate_time = pygame.time.get_ticks()

    def soft_drop():
        nonlocal last_soft_time
        current["y"] += 1
        if collides(board, current): current["y"] -= 1; return lock_piece()
        last_soft_time = pygame.time.get_ticks()

    def hard_drop():
        current["y"] = ghost_y(board, current); tone(180, 80, 0.2); return lock_piece()

    running = True
    pause_menu_rect = None
    
    while running:
        dt = clock.tick(60)
        if not paused: fall_time += dt

        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                if score > high: save_highscore(score)
                return "quit"
            elif e.type in (pygame.MOUSEBUTTONDOWN, pygame.FINGERDOWN):
                pos = (int(e.x * WIDTH), int(e.y * HEIGHT)) if e.type == pygame.FINGERDOWN else e.pos
                if PAUSE_BTN.collidepoint(pos):
                    paused = not paused; tone(600, 50); swipe_start = None; continue
                if paused:
                    if pause_menu_rect and pause_menu_rect.collidepoint(pos):
                        if score > high: save_highscore(score)
                        return "menu"
                    paused = False; continue

                pressed_btn = None
                if settings.get("show_buttons", True):
                    for name, rect in buttons.items():
                        if rect.collidepoint(pos): pressed_btn = name; break

                if pressed_btn:
                    last_press[pressed_btn] = pygame.time.get_ticks()
                    if pressed_btn == "left": move_dir = -1; move(-1); last_move_time = pygame.time.get_ticks() + MOVE_INTERVAL
                    elif pressed_btn == "right": move_dir = 1; move(1); last_move_time = pygame.time.get_ticks() + MOVE_INTERVAL
                    elif pressed_btn == "rotate": do_rotate()
                    elif pressed_btn == "down": soft_hold = True; soft_drop()
                    elif pressed_btn == "drop": hard_drop()
                    swipe_start = None; continue

                swipe_start = pos; swipe_moved = False

            elif e.type == pygame.MOUSEMOTION and swipe_start:
                x, y = e.pos; dx = x - swipe_start[0]
                if abs(dx) >= SWIPE_STEP_PX:
                    move(1 if dx > 0 else -1); swipe_start = (x, swipe_start[1]); swipe_moved = True
                dy = y - swipe_start[1]
                if dy > SWIPE_STEP_PX:
                    soft_drop(); swipe_start = (swipe_start[0], y); swipe_moved = True

            elif e.type in (pygame.MOUSEBUTTONUP, pygame.FINGERUP):
                if swipe_start and not swipe_moved and not paused:
                    now = pygame.time.get_ticks()
                    if now - last_rotate_time > ROTATE_COOLDOWN: do_rotate(); last_rotate_time = now
                swipe_start = None; last_press.clear(); move_dir = 0; soft_hold = False

        now = pygame.time.get_ticks()
        if not paused:
            if move_dir != 0 and now >= last_move_time:
                move(move_dir); last_move_time = now + MOVE_SPEED
            if soft_hold and now - last_soft_time >= SOFT_INTERVAL:
                soft_drop()

        if not paused and fall_time > fall_speed:
            fall_time = 0; current["y"] += 1
            if collides(board, current):
                current["y"] -= 1
                if lock_piece() == "dead":
                    result = game_over_screen(score, high)
                    if result == "again": return "again"
                    return "menu"

        draw_gradient_bg()
        draw_board(board)
        if not paused: draw_ghost(board, current)
        draw_piece(current, dt)
        draw_top_bar(score, high, level)
        draw_next_preview(next_piece)
        draw_buttons(last_press)
        draw_pause_icon(paused)
        if paused: pause_menu_rect = draw_pause_overlay()
        pygame.display.flip()

    return "quit"

def main():
    while True:
        action = menu_loop()
        if action == "quit": break
        if action == "play":
            result = play_game()
            if result == "quit": break
            if result == "again":
                while True:
                    r = play_game()
                    if r == "again": continue
                    if r == "quit": pygame.quit(); sys.exit()
                    break
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()
