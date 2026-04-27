import pygame
import sys
from datetime import datetime

pygame.init()

WIDTH, HEIGHT = 800, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Mini Paint")

clock = pygame.time.Clock()

# canvas (чтобы можно было сохранять)
canvas = pygame.Surface((WIDTH, HEIGHT))
canvas.fill((255, 255, 255))

# настройки
color = (0, 0, 0)
brush_size = 5
tool = "pencil"

drawing = False
start_pos = None

font = pygame.font.SysFont(None, 30)
text_mode = False
text_input = ""
text_pos = (0, 0)

# ------------------ DRAW ------------------

def draw_line(surface, start, end):
    pygame.draw.line(surface, color, start, end, brush_size)

def draw_rect(surface, start, end):
    rect = pygame.Rect(start, (end[0]-start[0], end[1]-start[1]))
    pygame.draw.rect(surface, color, rect, brush_size)

def draw_circle(surface, start, end):
    radius = int(((start[0]-end[0])**2 + (start[1]-end[1])**2)**0.5)
    pygame.draw.circle(surface, color, start, radius, brush_size)

def draw_square(surface, start, end):
    size = max(abs(end[0]-start[0]), abs(end[1]-start[1]))
    rect = pygame.Rect(start, (size, size))
    pygame.draw.rect(surface, color, rect, brush_size)

def draw_triangle(surface, start, end):
    pygame.draw.polygon(surface, color, [start, end, (start[0], end[1])], brush_size)

def draw_rhombus(surface, start, end):
    midx = (start[0] + end[0]) // 2
    midy = (start[1] + end[1]) // 2
    pygame.draw.polygon(surface, color, [
        (midx, start[1]),
        (end[0], midy),
        (midx, end[1]),
        (start[0], midy)
    ], brush_size)

# ------------------ FLOOD FILL ------------------

def flood_fill(surface, x, y, new_color):
    target_color = surface.get_at((x, y))
    if target_color == new_color:
        return

    stack = [(x, y)]

    while stack:
        px, py = stack.pop()
        if surface.get_at((px, py)) == target_color:
            surface.set_at((px, py), new_color)
            if px > 0: stack.append((px-1, py))
            if px < WIDTH-1: stack.append((px+1, py))
            if py > 0: stack.append((px, py-1))
            if py < HEIGHT-1: stack.append((px, py+1))

# ------------------ MAIN LOOP ------------------

last_pos = None

while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

        if event.type == pygame.KEYDOWN:

            # цвет
            if event.key == pygame.K_r: color = (255,0,0)
            if event.key == pygame.K_g: color = (0,255,0)
            if event.key == pygame.K_b: color = (0,0,255)
            if event.key == pygame.K_k: color = (0,0,0)

            # размер кисти
            if event.key == pygame.K_1: brush_size = 2
            if event.key == pygame.K_2: brush_size = 5
            if event.key == pygame.K_3: brush_size = 10

            # инструменты
            if event.key == pygame.K_p: tool = "pencil"
            if event.key == pygame.K_l: tool = "line"
            if event.key == pygame.K_c: tool = "circle"
            if event.key == pygame.K_t: tool = "rect"
            if event.key == pygame.K_s: tool = "square"
            if event.key == pygame.K_e: tool = "eraser"
            if event.key == pygame.K_f: tool = "fill"
            if event.key == pygame.K_x: tool = "text"
            if event.key == pygame.K_y: tool = "triangle"
            if event.key == pygame.K_h: tool = "rhombus"

            # сохранить
            if event.key == pygame.K_s and pygame.key.get_mods() & pygame.KMOD_CTRL:
                filename = f"paint_{datetime.now().strftime('%H%M%S')}.png"
                pygame.image.save(canvas, filename)
                print("saved:", filename)

            # текст
            if text_mode:
                if event.key == pygame.K_RETURN:
                    img = font.render(text_input, True, color)
                    canvas.blit(img, text_pos)
                    text_mode = False
                    text_input = ""
                elif event.key == pygame.K_ESCAPE:
                    text_mode = False
                    text_input = ""
                else:
                    text_input += event.unicode

        if event.type == pygame.MOUSEBUTTONDOWN:
            drawing = True
            start_pos = event.pos
            last_pos = event.pos

            if tool == "fill":
                flood_fill(canvas, event.pos[0], event.pos[1], color)

            if tool == "text":
                text_mode = True
                text_pos = event.pos

        if event.type == pygame.MOUSEBUTTONUP:
            drawing = False

            if tool == "line":
                draw_line(canvas, start_pos, event.pos)
            if tool == "rect":
                draw_rect(canvas, start_pos, event.pos)
            if tool == "circle":
                draw_circle(canvas, start_pos, event.pos)
            if tool == "square":
                draw_square(canvas, start_pos, event.pos)
            if tool == "triangle":
                draw_triangle(canvas, start_pos, event.pos)
            if tool == "rhombus":
                draw_rhombus(canvas, start_pos, event.pos)

        if event.type == pygame.MOUSEMOTION and drawing:
            if tool == "pencil":
                draw_line(canvas, last_pos, event.pos)
                last_pos = event.pos

            if tool == "eraser":
                pygame.draw.circle(canvas, (255,255,255), event.pos, brush_size)

    screen.blit(canvas, (0,0))

    # preview линии
    if drawing and tool == "line":
        pygame.draw.line(screen, color, start_pos, pygame.mouse.get_pos(), brush_size)

    # текст preview
    if text_mode:
        txt = font.render(text_input, True, color)
        screen.blit(txt, text_pos)

    pygame.display.flip()
    clock.tick(60)