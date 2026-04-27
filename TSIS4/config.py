# config.py — все константы и цвета

W, H   = 600, 660
GRID   = 20
COLS   = W // GRID
ROWS   = (H - 60) // GRID
HUD_H  = 60
FPS    = 60
SETTINGS_FILE = "settings.json"

# Colors
WHITE   = (255, 255, 255)
GREEN   = (0,   200, 0)
DKGREEN = (0,   120, 0)
RED     = (220, 0,   0)
DKRED   = (100, 0,   0)
BLUE    = (0,   100, 255)
YELLOW  = (255, 220, 0)
ORANGE  = (255, 140, 0)
PURPLE  = (160, 0,   200)
CYAN    = (0,   200, 200)
GRAY    = (80,  80,  80)
LTGRAY  = (180, 180, 180)
BGCOL   = (20,  20,  20)

# Snake color options for settings
SNAKE_COLORS = {"Green": GREEN, "Blue": BLUE, "Cyan": CYAN, "Orange": ORANGE}

# Food: (color, points), weights
FOOD_TYPES   = [(GREEN, 10), (YELLOW, 20), (ORANGE, 30)]
FOOD_WEIGHTS = [6, 3, 1]
FOOD_TTL     = 7000   # ms before food disappears

# Power-ups
PU_COLORS   = {"speed": YELLOW, "slow": CYAN, "shield": PURPLE}
PU_DURATION = 5000   # ms effect on snake
PU_TTL      = 8000   # ms before disappears from field

# Levels
LEVEL_SPEEDS   = {1: 7, 2: 9, 3: 12, 4: 15, 5: 18}
FOODS_TO_LEVEL = 4