# racer.py – game entities: Player, EnemyCar, Coin, Obstacle, PowerUp
import pygame, random, math, os

SCREEN_W, SCREEN_H = 800, 600
ROAD_L, ROAD_R     = 160, 640
NUM_LANES           = 4
LANE_W              = (ROAD_R - ROAD_L) // NUM_LANES
LANE_CX             = [ROAD_L + LANE_W * i + LANE_W // 2 for i in range(NUM_LANES)]

CAR_COLORS   = {"red": (220,50,50), "blue": (50,120,220), "green": (50,200,80)}
ENEMY_COLORS = [(180,50,50),(50,50,180),(80,180,80),(180,130,50)]
ASSETS       = {}  # filled by load_assets()

def _img(path, size):
    if not os.path.exists(path): return None
    try: return pygame.transform.scale(pygame.image.load(path).convert_alpha(), size)
    except: return None

def load_assets(base_dir=""):
    """Load sprites from assets/. Missing files → shapes used as fallback."""
    b = os.path.join(base_dir, "assets") if base_dir else "assets"
    for c in ("red","blue","green"):
        ASSETS[f"player_{c}"] = _img(f"{b}/player_{c}.png", (40,70))
    ASSETS["enemy_car"]       = _img(f"{b}/enemy_car.png",  (40,65))
    for k,sz in [("coin_gold",(24,24)),("coin_orange",(24,24)),("coin_silver",(24,24)),
                 ("powerup_nitro",(32,32)),("powerup_shield",(32,32)),("powerup_repair",(32,32))]:
        ASSETS[k] = _img(f"{b}/{k}.png", sz)

# ── Player ───────────────────────────────────────────────────────────────────
class Player:
    W, H, SPD = 40, 70, 6
    def __init__(self, color="red"):
        self.lane = 1; self.x = self.tx = float(LANE_CX[1])
        self.y = SCREEN_H - 120; self.car_color = color
        self.color = CAR_COLORS.get(color, (220,50,50))
        self.shielded = self.nitro = False
        self.nitro_timer = self.coins = self.score = self.distance = 0
        self.alive = True

    def move_left(self):
        if self.lane > 0: self.lane -= 1; self.tx = LANE_CX[self.lane]
    def move_right(self):
        if self.lane < NUM_LANES-1: self.lane += 1; self.tx = LANE_CX[self.lane]

    def update(self, spd):
        # Smooth lane slide
        dx = self.tx - self.x
        self.x = self.tx if abs(dx) < self.SPD else self.x + math.copysign(self.SPD, dx)
        self.distance += int(spd * (1.5 if self.nitro else 1))
        if self.nitro:
            self.nitro_timer -= 1
            if self.nitro_timer <= 0: self.nitro = False

    @property
    def rect(self): return pygame.Rect(self.x-self.W//2, self.y-self.H//2, self.W, self.H)

    def draw(self, surf):
        r = self.rect
        img = ASSETS.get(f"player_{self.car_color}")
        if img: surf.blit(img, r.topleft)
        else:
            pygame.draw.rect(surf, self.color, r, border_radius=8)
            pygame.draw.rect(surf, (200,230,255), (r.x+6,r.y+10,r.w-12,18), border_radius=4)
        if self.shielded:
            pygame.draw.circle(surf, (50,200,255), r.center, self.W+8, 3)
        if self.nitro:
            for _ in range(3):
                pygame.draw.circle(surf,(255,random.randint(100,200),0),
                    (r.centerx+random.randint(-8,8), r.bottom+random.randint(6,14)),random.randint(6,14))

# ── Enemy Car ────────────────────────────────────────────────────────────────
class EnemyCar:
    W, H = 40, 65
    def __init__(self, lane, speed):
        self.lane = lane; self.x = float(LANE_CX[lane])
        self.y = float(-self.H); self.speed = speed
        self.color = random.choice(ENEMY_COLORS)
    def update(self, spd): self.y += spd + self.speed
    @property
    def rect(self): return pygame.Rect(self.x-self.W//2, self.y-self.H//2, self.W, self.H)
    def is_off_screen(self): return self.y > SCREEN_H + self.H
    def draw(self, surf):
        r = self.rect
        img = ASSETS.get("enemy_car")
        if img:
            t = img.copy(); t.fill((*self.color,180), special_flags=pygame.BLEND_RGBA_MULT)
            surf.blit(t, r.topleft)
        else:
            pygame.draw.rect(surf, self.color, r, border_radius=8)

# ── Coin ─────────────────────────────────────────────────────────────────────
class Coin:
    # weight 1=gold(60%,1pt) 2=orange(30%,3pt) 3=silver(10%,5pt)
    VALS = {1:1, 2:3, 3:5}
    KEYS = {1:"coin_gold", 2:"coin_orange", 3:"coin_silver"}
    COLS = {1:(255,215,0), 2:(255,140,0), 3:(220,220,255)}
    R    = 12
    def __init__(self, lane):
        self.lane = lane; self.x = float(LANE_CX[lane]); self.y = float(-self.R)
        self.weight = random.choices([1,2,3], weights=[.6,.3,.1])[0]
        self.value = self.VALS[self.weight]; self.color = self.COLS[self.weight]
        self.asset = self.KEYS[self.weight]; self.angle = 0
    def update(self, spd): self.y += spd; self.angle = (self.angle+4)%360
    @property
    def rect(self): return pygame.Rect(self.x-self.R, self.y-self.R, self.R*2, self.R*2)
    def is_off_screen(self): return self.y > SCREEN_H + self.R
    def draw(self, surf):
        img = ASSETS.get(self.asset)
        cx, cy = int(self.x), int(self.y)
        if img: surf.blit(img, img.get_rect(center=(cx,cy)))
        else:
            w = max(4, int(self.R*2*abs(math.cos(math.radians(self.angle)))))
            r = pygame.Rect(0,0,w,self.R*2); r.center=(cx,cy)
            pygame.draw.ellipse(surf, self.color, r)

# ── Obstacle ─────────────────────────────────────────────────────────────────
class Obstacle:
    # barrier=lethal, oil/pothole/speedbump=slowdown only
    PROPS = {
        "barrier":   ((60,60,60),  (220,220,220), 44, 20, True),
        "oil":       ((30,30,80),  (80,140,220),  50, 30, False),
        "pothole":   ((80,60,40),  (160,120,60),  36, 24, False),
        "speedbump": ((120,120,120),(200,200,200),50, 12, False),
    }
    def __init__(self, lane, obs_type="barrier"):
        self.lane = lane; self.obs_type = obs_type
        col, bdr, w, h, lethal = self.PROPS[obs_type]
        self.color=col; self.border=bdr; self.w=w; self.h=h; self.lethal=lethal
        self.x = float(LANE_CX[lane]); self.y = float(-h)
    def update(self, spd): self.y += spd
    @property
    def rect(self): return pygame.Rect(self.x-self.w//2, self.y-self.h//2, self.w, self.h)
    def is_off_screen(self): return self.y > SCREEN_H + self.h
    def draw(self, surf):
        r = self.rect
        pygame.draw.rect(surf, self.color, r, border_radius=4)
        pygame.draw.rect(surf, self.border, r, 2, border_radius=4)

# ── PowerUp ───────────────────────────────────────────────────────────────────
class PowerUp:
    # nitro=1.5x speed 5s | shield=absorbs 1 hit | repair=clears obstacle instantly
    NITRO_DUR = 300  # 5s @ 60fps
    TIMEOUT   = 480  # despawn after 8s
    COLS  = {"nitro":(255,200,0),"shield":(50,200,255),"repair":(50,220,120)}
    LBLS  = {"nitro":"N","shield":"S","repair":"R"}
    R     = 16
    def __init__(self, lane, ptype):
        self.lane=lane; self.ptype=ptype
        self.x=float(LANE_CX[lane]); self.y=float(-self.R)
        self.color=self.COLS[ptype]; self.label=self.LBLS[ptype]
        self.timeout=self.TIMEOUT; self.pulse=0
    def update(self, spd):
        self.y += spd; self.timeout -= 1; self.pulse = (self.pulse+6)%360
    @property
    def rect(self): return pygame.Rect(self.x-self.R, self.y-self.R, self.R*2, self.R*2)
    def is_expired(self): return self.timeout<=0 or self.y>SCREEN_H+self.R
    def draw(self, surf, font):
        cx,cy = int(self.x),int(self.y)
        pr = self.R + int(4*abs(math.sin(math.radians(self.pulse))))
        pygame.draw.circle(surf, self.color, (cx,cy), pr, 2)
        img = ASSETS.get(f"powerup_{self.ptype}")
        if img: surf.blit(img, img.get_rect(center=(cx,cy)))
        else:
            pygame.draw.circle(surf, self.color, (cx,cy), self.R)
            surf.blit(font.render(self.label,True,(20,20,20)),
                      font.render(self.label,True,(20,20,20)).get_rect(center=(cx,cy)))