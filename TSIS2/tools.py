import pygame

def draw_line(surface, color, start, end, size):
    pygame.draw.line(surface, color, start, end, size)

def draw_rect(surface, color, start, end, size):
    # Fix: use abs so negative drag works
    x = min(start[0], end[0])
    y = min(start[1], end[1])
    w = abs(end[0] - start[0])
    h = abs(end[1] - start[1])
    pygame.draw.rect(surface, color, (x, y, w, h), size)

def draw_circle(surface, color, start, end, size):
    # Fix: always positive radius
    radius = int(((start[0]-end[0])**2 + (start[1]-end[1])**2)**0.5)
    if radius > 0:
        pygame.draw.circle(surface, color, start, radius, size)

def draw_ellipse(surface, color, start, end, size):
    # Fix: use abs so negative drag works
    x = min(start[0], end[0])
    y = min(start[1], end[1])
    w = abs(end[0] - start[0])
    h = abs(end[1] - start[1])
    if w > 0 and h > 0:
        pygame.draw.ellipse(surface, color, (x, y, w, h), size)

def draw_square(surface, color, start, end, size):
    # Fix: use abs and handle all drag directions
    side = max(abs(end[0]-start[0]), abs(end[1]-start[1]))
    x = start[0] if end[0] >= start[0] else start[0] - side
    y = start[1] if end[1] >= start[1] else start[1] - side
    pygame.draw.rect(surface, color, (x, y, side, side), size)

def draw_triangle(surface, color, start, end, size):
    # Right triangle — right angle at bottom-left
    pygame.draw.polygon(surface, color, [start, end, (start[0], end[1])], size)

def draw_rhombus(surface, color, start, end, size):
    midx = (start[0] + end[0]) // 2
    midy = (start[1] + end[1]) // 2
    pygame.draw.polygon(surface, color, [
        (midx, start[1]),
        (end[0], midy),
        (midx, end[1]),
        (start[0], midy)
    ], size)

def flood_fill(surface, x, y, new_color):
    target = surface.get_at((x, y))
    if target == new_color:
        return
    stack = [(x, y)]
    w, h = surface.get_size()
    while stack:
        px, py = stack.pop()
        if surface.get_at((px, py)) == target:
            surface.set_at((px, py), new_color)
            if px > 0:     stack.append((px-1, py))
            if px < w - 1: stack.append((px+1, py))
            if py > 0:     stack.append((px, py-1))
            if py < h - 1: stack.append((px, py+1))