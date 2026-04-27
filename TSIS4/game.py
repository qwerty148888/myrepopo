# game.py — игровой экран и вспомогательные функции

import pygame
import random
import json
import os
from config import *

# ══════════════════════════════════════════
# SETTINGS
# ══════════════════════════════════════════

DEFAULTS = {"grid": True, "sound": True, "snake_color": "Green"}

def load_settings():
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE) as f:
            s = json.load(f)
        for k, v in DEFAULTS.items():
            s.setdefault(k, v)
        return s
    return DEFAULTS.copy()

def save_settings(s):
    with open(SETTINGS_FILE, "w") as f:
        json.dump(s, f, indent=2)


# ══════════════════════════════════════════
# DRAW HELPERS
# ══════════════════════════════════════════

def cell_rect(c, r):
    """Grid cell → pixel Rect."""
    return pygame.Rect(c * GRID, HUD_H + r * GRID, GRID, GRID)

def txt(surf, text, size, color, cx, cy):
    """Draw centered text."""
    font = pygame.font.SysFont("Arial", size)
    img  = font.render(str(text), True, color)
    surf.blit(img, img.get_rect(center=(cx, cy)))

def button(surf, label, rect, col=GRAY):
    """Draw a button."""
    pygame.draw.rect(surf, col, rect, border_radius=6)
    pygame.draw.rect(surf, WHITE, rect, 2, border_radius=6)
    txt(surf, label, 22, WHITE, rect.centerx, rect.centery)

def input_box(surf, prompt):
    """Keyboard text input. Returns the typed string."""
    font  = pygame.font.SysFont("Arial", 26)
    clock = pygame.time.Clock()
    text  = ""
    while True:
        surf.fill(BGCOL)
        txt(surf, prompt, 28, WHITE, W//2, H//2 - 50)
        box = pygame.Rect(W//2 - 150, H//2 - 22, 300, 44)
        pygame.draw.rect(surf, GRAY, box, border_radius=6)
        pygame.draw.rect(surf, WHITE, box, 2, border_radius=6)
        surf.blit(font.render(text + "|", True, WHITE), (box.x + 10, box.y + 8))
        txt(surf, "Press Enter to confirm", 18, LTGRAY, W//2, H//2 + 40)
        pygame.display.flip()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN and text.strip():
                    return text.strip()
                elif event.key == pygame.K_BACKSPACE:
                    text = text[:-1]
                elif event.unicode.isprintable() and len(text) < 20:
                    text += event.unicode
        clock.tick(30)


# ══════════════════════════════════════════
# MAIN GAME
# ══════════════════════════════════════════

def run_game(surf, username, settings, personal_best):
    """
    Run one game session.
    Returns: ("gameover"|"menu"|"quit", score, level)
    """
    clock     = pygame.time.Clock()
    snake_col = SNAKE_COLORS.get(settings["snake_color"], GREEN)

    # Snake state
    snake     = [(COLS//2, ROWS//2)]
    direction = (1, 0)
    next_dir  = (1, 0)

    # Score / level
    score       = 0
    level       = 1
    foods_eaten = 0

    # Field objects
    foods    = {}   # {cell: (color, points, spawn_time)}
    poisons  = {}   # {cell: spawn_time}
    pu_field = {}   # {cell: (type, spawn_time)} — max 1
    active_pu     = None   # (type, end_time)
    shield_active = False
    obstacles     = set()

    def occupied():
        return set(snake) | set(foods) | set(poisons) | set(pu_field) | obstacles

    def rand_free():
        while True:
            c = (random.randint(0, COLS-1), random.randint(0, ROWS-1))
            if c not in occupied():
                return c

    def spawn_food():
        if len(foods) < 3:
            ftype = random.choices(FOOD_TYPES, weights=FOOD_WEIGHTS)[0]
            foods[rand_free()] = (ftype[0], ftype[1], pygame.time.get_ticks())

    def spawn_poison():
        if not poisons and random.random() < 0.25:
            poisons[rand_free()] = pygame.time.get_ticks()

    def spawn_powerup():
        if not pu_field and random.random() < 0.15:
            ptype = random.choice(["speed", "slow", "shield"])
            pu_field[rand_free()] = (ptype, pygame.time.get_ticks())

    def spawn_obstacles():
        obstacles.clear()
        if level < 3:
            return
        count = (level - 2) * 3
        head  = snake[0]
        safe  = {(head[0]+dc, head[1]+dr) for dc in range(-2,3) for dr in range(-2,3)}
        for _ in range(count):
            while True:
                c = (random.randint(0, COLS-1), random.randint(0, ROWS-1))
                if c not in occupied() and c not in safe:
                    obstacles.add(c); break

    def current_speed():
        base = LEVEL_SPEEDS.get(level, 18)
        if active_pu:
            if active_pu[0] == "speed": return min(base + 5, 25)
            if active_pu[0] == "slow":  return max(base - 3, 3)
        return base

    spawn_food(); spawn_food()
    move_timer = 0

    while True:
        dt  = clock.tick(FPS)
        now = pygame.time.get_ticks()

        # Events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit", score, level
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:        return "menu", score, level
                if event.key == pygame.K_UP    and direction != (0, 1):  next_dir = (0,-1)
                if event.key == pygame.K_DOWN  and direction != (0,-1):  next_dir = (0, 1)
                if event.key == pygame.K_LEFT  and direction != (1, 0):  next_dir = (-1,0)
                if event.key == pygame.K_RIGHT and direction != (-1,0):  next_dir = (1, 0)

        # Expire food, poison, power-ups
        for c in [c for c,(col,pts,t) in foods.items()   if now-t > FOOD_TTL]: del foods[c]
        for c in [c for c,t           in poisons.items() if now-t > FOOD_TTL]: del poisons[c]
        for c in [c for c,(pt,t)      in pu_field.items()if now-t > PU_TTL]:   del pu_field[c]
        if active_pu and now > active_pu[1]:
            active_pu = None; shield_active = False

        # Random spawns
        spawn_food()
        if random.random() < 0.004: spawn_poison()
        if random.random() < 0.003: spawn_powerup()

        # Move snake
        move_timer += dt
        if move_timer >= 1000 // current_speed():
            move_timer = 0
            direction  = next_dir
            head = (snake[0][0] + direction[0], snake[0][1] + direction[1])

            # Border collision
            if not (0 <= head[0] < COLS and 0 <= head[1] < ROWS):
                if shield_active:
                    head = (head[0] % COLS, head[1] % ROWS)
                    shield_active = False; active_pu = None
                else:
                    return "gameover", score, level

            # Self collision
            if head in snake[1:]:
                if shield_active:
                    shield_active = False; active_pu = None
                else:
                    return "gameover", score, level

            # Obstacle collision
            if head in obstacles:
                if shield_active:
                    shield_active = False; active_pu = None
                else:
                    return "gameover", score, level

            snake.insert(0, head)

            # Eat food
            if head in foods:
                col, pts, _ = foods.pop(head)
                score += pts; foods_eaten += 1
                if foods_eaten >= FOODS_TO_LEVEL * level:
                    level = min(level + 1, 5)
                    spawn_obstacles()
            else:
                snake.pop()

            # Eat poison
            if head in poisons:
                poisons.pop(head)
                snake = snake[:-2] if len(snake) > 2 else snake[:1]
                if len(snake) <= 1:
                    return "gameover", score, level

            # Collect power-up
            if head in pu_field:
                ptype, _ = pu_field.pop(head)
                if ptype == "shield": shield_active = True
                active_pu = (ptype, now + PU_DURATION)

        # Draw
        surf.fill(BGCOL)
        pygame.draw.rect(surf, (30,30,30), (0, 0, W, HUD_H))
        txt(surf, f"Score: {score}", 20, WHITE,  80, 20)
        txt(surf, f"Level: {level}", 20, WHITE,  80, 42)
        txt(surf, f"Best: {personal_best}", 20, YELLOW, 240, 20)
        txt(surf, username, 18, LTGRAY, 240, 42)

        if settings["grid"]:
            for c in range(COLS):
                for r in range(ROWS):
                    pygame.draw.rect(surf, (35,35,35), cell_rect(c,r), 1)

        for (c,r) in obstacles:
            pygame.draw.rect(surf, GRAY, cell_rect(c,r))

        for (c,r),(color,pts,t) in foods.items():
            if (now-t) < FOOD_TTL-2000 or (now//300)%2==0:
                pygame.draw.rect(surf, color, cell_rect(c,r))
                pts_label = {10:"•", 20:"••", 30:"•••"}[pts]
                txt(surf, pts_label, 10, (0,0,0), c*GRID+GRID//2, HUD_H+r*GRID+GRID//2)

        for (c,r),t in poisons.items():
            if (now-t) < FOOD_TTL-2000 or (now//300)%2==0:
                pygame.draw.rect(surf, DKRED, cell_rect(c,r))
                txt(surf, "☠", 14, RED, c*GRID+GRID//2, HUD_H+r*GRID+GRID//2)

        for (c,r),(ptype,t) in pu_field.items():
            pygame.draw.rect(surf, PU_COLORS[ptype], cell_rect(c,r))
            label = {"speed": "S", "slow": "W", "shield": "🛡"}[ptype]
            txt(surf, label, 14, (0,0,0), c*GRID+GRID//2, HUD_H+r*GRID+GRID//2)

        for i,(c,r) in enumerate(snake):
            pygame.draw.rect(surf, DKGREEN if i==0 else snake_col, cell_rect(c,r))

        pygame.display.flip()

    return "menu", score, level


# ══════════════════════════════════════════
# SCREENS
# ══════════════════════════════════════════

def screen_menu(surf):
    clock = pygame.time.Clock()
    btns  = {
        "play":        pygame.Rect(W//2-100, 220, 200, 50),
        "leaderboard": pygame.Rect(W//2-100, 290, 200, 50),
        "settings":    pygame.Rect(W//2-100, 360, 200, 50),
        "quit":        pygame.Rect(W//2-100, 430, 200, 50),
    }
    while True:
        surf.fill(BGCOL)
        txt(surf, "SNAKE", 72, GREEN, W//2, 130)
        for key, rect in btns.items():
            button(surf, key.capitalize(), rect)
        pygame.display.flip()
        for event in pygame.event.get():
            if event.type == pygame.QUIT: return "quit"
            if event.type == pygame.MOUSEBUTTONDOWN:
                for key, rect in btns.items():
                    if rect.collidepoint(event.pos): return key
        clock.tick(30)


def screen_gameover(surf, score, level, best):
    clock     = pygame.time.Clock()
    btn_retry = pygame.Rect(W//2-110, 420, 200, 50)
    btn_menu  = pygame.Rect(W//2+10,  420, 200, 50)
    while True:
        surf.fill(BGCOL)
        txt(surf, "GAME OVER",       54, RED,    W//2, 160)
        txt(surf, f"Score: {score}", 30, WHITE,  W//2, 250)
        txt(surf, f"Level: {level}", 30, WHITE,  W//2, 295)
        txt(surf, f"Best:  {best}",  26, YELLOW, W//2, 345)
        button(surf, "Retry",     btn_retry, GREEN)
        button(surf, "Main Menu", btn_menu)
        pygame.display.flip()
        for event in pygame.event.get():
            if event.type == pygame.QUIT: return "quit"
            if event.type == pygame.MOUSEBUTTONDOWN:
                if btn_retry.collidepoint(event.pos): return "retry"
                if btn_menu.collidepoint(event.pos):  return "menu"
        clock.tick(30)


def screen_leaderboard(surf, rows):
    clock = pygame.time.Clock()
    btn   = pygame.Rect(W//2-80, H-70, 160, 44)
    while True:
        surf.fill(BGCOL)
        txt(surf, "LEADERBOARD", 42, YELLOW, W//2, 50)
        txt(surf, "Rank  Username         Score  Lvl", 17, LTGRAY, W//2, 95)
        pygame.draw.line(surf, LTGRAY, (30,112), (W-30,112), 1)
        for i, (uname, sc, lvl, ts) in enumerate(rows):
            date  = ts.strftime("%m/%d") if ts else ""
            line  = f"#{i+1:<4} {uname:<16} {sc:<7} {lvl}   {date}"
            txt(surf, line, 18, YELLOW if i==0 else WHITE, W//2, 138 + i*42)
        button(surf, "Back", btn)
        pygame.display.flip()
        for event in pygame.event.get():
            if event.type == pygame.QUIT: return
            if event.type == pygame.MOUSEBUTTONDOWN:
                if btn.collidepoint(event.pos): return
        clock.tick(30)


def screen_settings(surf, settings):
    clock      = pygame.time.Clock()
    color_keys = list(SNAKE_COLORS.keys())
    btn_save   = pygame.Rect(W//2-80, H-80, 160, 44)
    while True:
        surf.fill(BGCOL)
        txt(surf, "SETTINGS", 42, WHITE, W//2, 60)

        btn_grid  = pygame.Rect(W//2-80, 150, 160, 44)
        btn_sound = pygame.Rect(W//2-80, 220, 160, 44)
        button(surf, f"Grid: {'ON' if settings['grid'] else 'OFF'}",   btn_grid,  GREEN if settings["grid"]  else GRAY)
        button(surf, f"Sound: {'ON' if settings['sound'] else 'OFF'}", btn_sound, GREEN if settings["sound"] else GRAY)

        txt(surf, "Snake Color:", 22, WHITE, W//2, 295)
        col_btns = {}
        for i, name in enumerate(color_keys):
            r = pygame.Rect(W//2-170 + i*90, 315, 80, 36)
            col_btns[name] = r
            pygame.draw.rect(surf, SNAKE_COLORS[name], r, border_radius=5)
            pygame.draw.rect(surf, WHITE if settings["snake_color"]==name else GRAY, r, 3, border_radius=5)
            txt(surf, name, 16, WHITE, r.centerx, r.centery)

        button(surf, "Save & Back", btn_save, GREEN)
        pygame.display.flip()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                save_settings(settings); return
            if event.type == pygame.MOUSEBUTTONDOWN:
                if btn_grid.collidepoint(event.pos):  settings["grid"]  = not settings["grid"]
                if btn_sound.collidepoint(event.pos): settings["sound"] = not settings["sound"]
                for name, r in col_btns.items():
                    if r.collidepoint(event.pos): settings["snake_color"] = name
                if btn_save.collidepoint(event.pos):
                    save_settings(settings); return
        clock.tick(30)