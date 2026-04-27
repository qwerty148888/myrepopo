# ui.py – all screens: MainMenu, Settings, GameOver, Leaderboard, HUD, Username
import pygame
from persistence import load_leaderboard, save_settings

W, H = 800, 600
BG   = (18,18,28); ACCENT=(255,200,0); TXT=(230,230,240); DIM=(140,140,160)
BTN  = (50,60,90); BHOV=(80,100,160); BBD=(90,110,180)
RED  = (220,60,60); GRN=(60,200,100)

def _btn(surf, font, text, rect, hov, col=None):
    pygame.draw.rect(surf, col or (BHOV if hov else BTN), rect, border_radius=10)
    pygame.draw.rect(surf, BBD, rect, 2, border_radius=10)
    t = font.render(text, True, TXT); surf.blit(t, t.get_rect(center=rect.center))

def _title(surf, font, text, y, col=ACCENT):
    t = font.render(text, True, col); surf.blit(t, t.get_rect(centerx=W//2, top=y))

# ── Username ──────────────────────────────────────────────────────────────────
class UsernameScreen:
    def __init__(self, fonts):
        self.fonts=fonts; self.name=""; self.cur=0
    def handle_event(self, e):
        if e.type==pygame.KEYDOWN:
            if e.key==pygame.K_RETURN and self.name.strip(): return self.name.strip()
            elif e.key==pygame.K_BACKSPACE: self.name=self.name[:-1]
            elif len(self.name)<16 and e.unicode.isprintable(): self.name+=e.unicode
    def draw(self, surf):
        surf.fill(BG); _title(surf,self.fonts["big"],"NEON RACER",80)
        _title(surf,self.fonts["med"],"Enter your name:",180,TXT)
        box=pygame.Rect(W//2-160,230,320,50)
        pygame.draw.rect(surf,(30,30,50),box,border_radius=8)
        pygame.draw.rect(surf,BBD,box,2,border_radius=8)
        self.cur=(self.cur+1)%60
        t=self.fonts["med"].render(self.name+("|"if self.cur<30 else""),True,ACCENT)
        surf.blit(t,t.get_rect(center=box.center))
        h=self.fonts["small"].render("Press ENTER to start",True,DIM)
        surf.blit(h,h.get_rect(centerx=W//2,top=310))

# ── Main Menu ─────────────────────────────────────────────────────────────────
class MainMenuScreen:
    BTNS=["Play","Leaderboard","Settings","Quit"]
    def __init__(self, fonts):
        self.fonts=fonts; self.hov=-1
        self.rects=[pygame.Rect(W//2-120,220+i*68,240,52) for i in range(4)]
    def handle_event(self, e):
        if e.type==pygame.MOUSEMOTION:
            self.hov=next((i for i,r in enumerate(self.rects) if r.collidepoint(e.pos)),-1)
        if e.type==pygame.MOUSEBUTTONDOWN and e.button==1 and self.hov>=0:
            return self.BTNS[self.hov]
    def draw(self, surf):
        surf.fill(BG); _title(surf,self.fonts["big"],"NEON RACER",80)
        for i,(lbl,r) in enumerate(zip(self.BTNS,self.rects)):
            _btn(surf,self.fonts["med"],lbl,r,self.hov==i,RED if lbl=="Quit" else None)

# ── Settings ──────────────────────────────────────────────────────────────────
class SettingsScreen:
    COLORS=["red","blue","green"]; DIFFS=["easy","medium","hard"]
    def __init__(self, fonts, settings):
        self.fonts=fonts; self.s=dict(settings); self.hov=None
        cx=W//2
        self.B={"sound":pygame.Rect(cx+20,200,180,46),
                "cp":pygame.Rect(cx-130,280,50,46),"cn":pygame.Rect(cx+80,280,50,46),
                "dp":pygame.Rect(cx-130,360,50,46),"dn":pygame.Rect(cx+80,360,50,46),
                "back":pygame.Rect(cx-100,460,200,46)}
    def handle_event(self, e):
        if e.type==pygame.MOUSEMOTION:
            self.hov=next((k for k,r in self.B.items() if r.collidepoint(e.pos)),None)
        if e.type==pygame.MOUSEBUTTONDOWN and e.button==1:
            if self.hov=="sound": self.s["sound"]=not self.s["sound"]
            elif self.hov=="cp":
                i=self.COLORS.index(self.s["car_color"]); self.s["car_color"]=self.COLORS[(i-1)%3]
            elif self.hov=="cn":
                i=self.COLORS.index(self.s["car_color"]); self.s["car_color"]=self.COLORS[(i+1)%3]
            elif self.hov=="dp":
                i=self.DIFFS.index(self.s["difficulty"]); self.s["difficulty"]=self.DIFFS[(i-1)%3]
            elif self.hov=="dn":
                i=self.DIFFS.index(self.s["difficulty"]); self.s["difficulty"]=self.DIFFS[(i+1)%3]
            elif self.hov=="back": save_settings(self.s); return "back"
    def draw(self, surf):
        surf.fill(BG); _title(surf,self.fonts["big"],"SETTINGS",60)
        SC={"red":(220,50,50),"blue":(50,120,220),"green":(50,200,80)}
        for lbl,x,y in [("Sound:",W//2-200,213),("Car:",W//2-200,293),("Difficulty:",W//2-200,373)]:
            surf.blit(self.fonts["med"].render(lbl,True,TXT),(x,y))
        _btn(surf,self.fonts["med"],"ON"if self.s["sound"]else"OFF",
             self.B["sound"],self.hov=="sound",GRN if self.s["sound"] else RED)
        _btn(surf,self.fonts["med"],"<",self.B["cp"],self.hov=="cp")
        _btn(surf,self.fonts["med"],">",self.B["cn"],self.hov=="cn")
        pygame.draw.rect(surf,SC[self.s["car_color"]],pygame.Rect(W//2-75,283,150,46),border_radius=8)
        t=self.fonts["med"].render(self.s["car_color"].capitalize(),True,TXT)
        surf.blit(t,t.get_rect(center=(W//2,306)))
        _btn(surf,self.fonts["med"],"<",self.B["dp"],self.hov=="dp")
        _btn(surf,self.fonts["med"],">",self.B["dn"],self.hov=="dn")
        t=self.fonts["med"].render(self.s["difficulty"].capitalize(),True,ACCENT)
        surf.blit(t,t.get_rect(center=(W//2,383)))
        _btn(surf,self.fonts["med"],"Back & Save",self.B["back"],self.hov=="back")

# ── Game Over ─────────────────────────────────────────────────────────────────
class GameOverScreen:
    def __init__(self, fonts, score, dist, coins, username):
        self.fonts=fonts; self.data=(username,score,dist,coins); self.hov=None
        self.B={"retry":pygame.Rect(W//2-220,430,200,50),"menu":pygame.Rect(W//2+20,430,200,50)}
    def handle_event(self, e):
        if e.type==pygame.MOUSEMOTION:
            self.hov=next((k for k,r in self.B.items() if r.collidepoint(e.pos)),None)
        if e.type==pygame.MOUSEBUTTONDOWN and e.button==1: return self.hov
    def draw(self, surf):
        surf.fill(BG); _title(surf,self.fonts["big"],"GAME OVER",70,RED)
        name,score,dist,coins=self.data
        for i,(txt,col) in enumerate([(f"Player: {name}",TXT),(f"Score: {score}",ACCENT),
                                       (f"Distance: {dist} m",TXT),(f"Coins: {coins}",(255,215,0))]):
            t=self.fonts["med"].render(txt,True,col); surf.blit(t,t.get_rect(centerx=W//2,top=190+i*52))
        _btn(surf,self.fonts["med"],"Retry",self.B["retry"],self.hov=="retry",GRN)
        _btn(surf,self.fonts["med"],"Main Menu",self.B["menu"],self.hov=="menu")

# ── Leaderboard ───────────────────────────────────────────────────────────────
class LeaderboardScreen:
    def __init__(self, fonts):
        self.fonts=fonts; self.entries=load_leaderboard()
        self.hov=False; self.back=pygame.Rect(W//2-100,530,200,44)
    def handle_event(self, e):
        if e.type==pygame.MOUSEMOTION: self.hov=self.back.collidepoint(e.pos)
        if e.type==pygame.MOUSEBUTTONDOWN and e.button==1 and self.hov: return "back"
    def draw(self, surf):
        surf.fill(BG); _title(surf,self.fonts["big"],"LEADERBOARD",40)
        hy=115
        for txt,x in [("#",180),("Name",250),("Score",430),("Dist",560),("Coins",660)]:
            surf.blit(self.fonts["small"].render(txt,True,DIM),(x,hy))
        pygame.draw.line(surf,BBD,(160,hy+24),(700,hy+24),1)
        for i,e in enumerate(self.entries[:10]):
            y=hy+36+i*36; col=ACCENT if i==0 else TXT
            for txt,x in [(f"{i+1}.",180),(e.get("name","-")[:14],250),
                          (str(e.get("score",0)),430),(str(e.get("distance",0)),560),
                          (str(e.get("coins",0)),660)]:
                surf.blit(self.fonts["small"].render(txt,True,col),(x,y))
        if not self.entries:
            t=self.fonts["med"].render("No scores yet!",True,DIM); surf.blit(t,t.get_rect(centerx=W//2,top=250))
        _btn(surf,self.fonts["med"],"Back",self.back,self.hov)

# ── HUD ───────────────────────────────────────────────────────────────────────
class HUD:
    def __init__(self, fonts): self.fonts=fonts
    def draw(self, surf, player, finish_m, oil_timer=0):
        surf.blit(self.fonts["small"].render(f"Score: {player.score}",True,TXT),(10,10))
        dm=player.distance//60
        surf.blit(self.fonts["small"].render(f"Dist: {dm}m  {max(0,finish_m-dm)}m left",True,DIM),(10,36))
        t=self.fonts["med"].render(f"COIN {player.coins}",True,ACCENT)
        surf.blit(t,t.get_rect(topright=(W-12,8)))
        if player.nitro:
            surf.blit(self.fonts["small"].render(f"NITRO {round(player.nitro_timer/60,1)}s",True,(255,200,0)),(10,H-30))
        if player.shielded:
            surf.blit(self.fonts["small"].render("SHIELD active",True,(50,200,255)),(10,H-56))
        if oil_timer > 0:
            surf.blit(self.fonts["small"].render(f"OIL {round(oil_timer/60,1)}s",True,(80,140,220)),(10,H-82))