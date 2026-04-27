import pygame
import sys
from datetime import datetime
import tools

pygame.init()

WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Paint")

clock = pygame.time.Clock()

canvas = pygame.Surface((WIDTH, HEIGHT))
canvas.fill((255, 255, 255))

# Color palette
PALETTE = [
    (0,   0,   0),
    (255, 255, 255),
    (255, 0,   0),
    (0,   200, 0),
    (0,   0,   255),
    (255, 165, 0),
    (255, 255, 0),
    (160, 32,  240),
    (0,   200, 200),
    (139, 69,  19),
    (255, 105, 180),
    (128, 128, 128),
]

color = (0, 0, 0)
size = 5
tool = "pencil"

drawing = False
start_pos = None
last_pos = None
temp_surface = None

font = pygame.font.SysFont(None, 30)
small_font = pygame.font.SysFont(None, 18)
text_mode = False
text_input = ""
text_pos = (0, 0)

TOOLBAR_H = 50


def draw_toolbar():
    pygame.draw.rect(screen, (220, 220, 220), (0, 0, WIDTH, TOOLBAR_H))
    pygame.draw.line(screen, (150, 150, 150), (0, TOOLBAR_H), (WIDTH, TOOLBAR_H), 2)

    # Color palette swatches
    sw = 26
    for i, c in enumerate(PALETTE):
        x = 10 + i * (sw + 3)
        y = 12
        pygame.draw.rect(screen, c, (x, y, sw, sw))
        if c == color:
            pygame.draw.rect(screen, (0, 0, 0), (x-2, y-2, sw+4, sw+4), 3)
        else:
            pygame.draw.rect(screen, (80, 80, 80), (x, y, sw, sw), 1)

    # Current tool and size label
    label = font.render(f"{tool}  size:{size}px [1/2/3]", True, (30, 30, 30))
    screen.blit(label, (WIDTH - 280, 15))


while True:
    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        # ── KEYBOARD ──────────────────────────────
        if event.type == pygame.KEYDOWN:

            # SIZE
            if event.key == pygame.K_1: size = 2
            if event.key == pygame.K_2: size = 5
            if event.key == pygame.K_3: size = 10

            # TOOLS
            if event.key == pygame.K_p: tool = "pencil"
            if event.key == pygame.K_l: tool = "line"
            if event.key == pygame.K_t: tool = "rect"
            if event.key == pygame.K_c: tool = "circle"
            if event.key == pygame.K_o: tool = "ellipse"
            if event.key == pygame.K_q: tool = "square"
            if event.key == pygame.K_y: tool = "triangle"
            if event.key == pygame.K_h: tool = "rhombus"
            if event.key == pygame.K_e: tool = "eraser"
            if event.key == pygame.K_f: tool = "fill"
            if event.key == pygame.K_i: tool = "text"

            # SAVE Ctrl+S
            if event.key == pygame.K_s and pygame.key.get_mods() & pygame.KMOD_CTRL:
                name = f"paint_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                pygame.image.save(canvas, name)
                print("Saved:", name)

            # TEXT INPUT
            if text_mode:
                if event.key == pygame.K_RETURN:
                    img = font.render(text_input, True, color)
                    canvas.blit(img, text_pos)
                    text_mode = False
                    text_input = ""
                elif event.key == pygame.K_ESCAPE:
                    text_mode = False
                    text_input = ""
                elif event.key == pygame.K_BACKSPACE:
                    # Fix: handle backspace separately
                    text_input = text_input[:-1]
                elif event.unicode and event.unicode.isprintable():
                    # Fix: only add printable characters
                    text_input += event.unicode

        # ── MOUSE DOWN ────────────────────────────
        if event.type == pygame.MOUSEBUTTONDOWN:
            mx, my = event.pos

            # Click on toolbar — pick color from palette
            if my < TOOLBAR_H:
                sw = 26
                for i, c in enumerate(PALETTE):
                    x = 10 + i * (sw + 3)
                    if x <= mx <= x + sw and 12 <= my <= 12 + sw:
                        color = c
                continue

            # Click on canvas
            canvas_pos = (mx, my - TOOLBAR_H)
            drawing = True
            start_pos = canvas_pos
            last_pos = canvas_pos
            temp_surface = canvas.copy()

            if tool == "fill":
                tools.flood_fill(canvas, canvas_pos[0], canvas_pos[1], color)

            if tool == "text":
                text_mode = True
                text_pos = canvas_pos

        # ── MOUSE UP ──────────────────────────────
        if event.type == pygame.MOUSEBUTTONUP:
            drawing = False

        # ── MOUSE MOVE ────────────────────────────
        if event.type == pygame.MOUSEMOTION and drawing:
            mx, my = event.pos
            canvas_pos = (mx, my - TOOLBAR_H)

            if tool == "pencil":
                tools.draw_line(canvas, color, last_pos, canvas_pos, size)
                last_pos = canvas_pos

            elif tool == "eraser":
                pygame.draw.circle(canvas, (255, 255, 255), canvas_pos, size)
                last_pos = canvas_pos

            else:
                # Restore background then draw preview
                canvas = temp_surface.copy()

                if tool == "line":
                    tools.draw_line(canvas, color, start_pos, canvas_pos, size)
                elif tool == "rect":
                    tools.draw_rect(canvas, color, start_pos, canvas_pos, size)
                elif tool == "circle":
                    tools.draw_circle(canvas, color, start_pos, canvas_pos, size)
                elif tool == "ellipse":
                    tools.draw_ellipse(canvas, color, start_pos, canvas_pos, size)
                elif tool == "square":
                    tools.draw_square(canvas, color, start_pos, canvas_pos, size)
                elif tool == "triangle":
                    tools.draw_triangle(canvas, color, start_pos, canvas_pos, size)
                elif tool == "rhombus":
                    tools.draw_rhombus(canvas, color, start_pos, canvas_pos, size)

    # ── DRAW ──────────────────────────────────────
    screen.fill((255, 255, 255))
    screen.blit(canvas, (0, TOOLBAR_H))
    draw_toolbar()

    # Text preview
    if text_mode:
        preview = font.render(text_input + "|", True, color)
        screen.blit(preview, (text_pos[0], text_pos[1] + TOOLBAR_H))

    # Tool hint at bottom
    hints = {
        "pencil":   "P=Pencil",
        "line":     "L=Line",
        "rect":     "T=Rect",
        "circle":   "C=Circle",
        "ellipse":  "O=Ellipse",
        "square":   "Q=Square",
        "triangle": "Y=Triangle",
        "rhombus":  "H=Rhombus",
        "eraser":   "E=Eraser",
        "fill":     "F=Fill",
        "text":     "I=Text  Enter=confirm  Esc=cancel",
    }
    hint = small_font.render(
        "Tools: P L T C O Q Y H E F I  |  Size: 1 2 3  |  Save: Ctrl+S  |  Active: " + hints.get(tool, tool),
        True, (100, 100, 100)
    )
    screen.blit(hint, (5, HEIGHT - 18))

    pygame.display.flip()
    clock.tick(60)