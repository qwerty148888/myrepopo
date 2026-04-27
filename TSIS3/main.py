# main.py – game loop, road rendering, spawning, collisions, difficulty scaling
import pygame, random, sys, os

# Always run from the folder where main.py lives so assets/ is found correctly
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)
from persistence import load_settings, add_score
from racer import (Player, EnemyCar, Coin, Obstacle, PowerUp,
                   LANE_CX, NUM_LANES, ROAD_L, ROAD_R, SCREEN_W, SCREEN_H, load_assets)
from ui import (MainMenuScreen, SettingsScreen, GameOverScreen,
                LeaderboardScreen, UsernameScreen, HUD)

FPS           = 60
FINISH_M      = 2000  # metres shown as "finish distance"
ROAD_COLOR    = (55,55,65); GRASS=(30,80,30); KERB=(200,60,60); LINE=(200,200,60)

DIFF = {
    "easy":   (4.0, 1.5, 0.6),
    "medium": (5.5, 2.5, 1.0),
    "hard":   (7.0, 4.0, 1.5),
}  # (road_speed, enemy_speed, spawn_multiplier)

def draw_road(surf, offset):
    """Draw scrolling road: grass, kerbs, lane lines."""
    surf.fill(GRASS)
    pygame.draw.rect(surf, ROAD_COLOR, (ROAD_L,0,ROAD_R-ROAD_L,SCREEN_H))
    pygame.draw.rect(surf, KERB, (ROAD_L-12,0,12,SCREEN_H))
    pygame.draw.rect(surf, KERB, (ROAD_R,0,12,SCREEN_H))
    for lx in [ROAD_L+(ROAD_R-ROAD_L)//NUM_LANES*i for i in range(1,NUM_LANES)]:
        y = int(offset)%(80)-40
        while y<SCREEN_H:
            pygame.draw.rect(surf,LINE,(lx-2,y,4,40)); y+=80

def safe_lane(plane, existing):
    """Pick a lane not equal to player lane AND not crowded at top."""
    opts=[i for i in range(NUM_LANES) if i!=plane and
          all(getattr(o,"lane",-1)!=i or o.y>120 for o in existing)]
    return random.choice(opts) if opts else random.randint(0,NUM_LANES-1)

def run_game(screen, clock, fonts, settings, username):
    """Main gameplay session. Returns (result, score, dist_m, coins)."""
    rspd, espd, smult = DIFF[settings.get("difficulty","medium")]
    base_rspd = rspd  # used to restore speed after oil slowdown
    oil_timer = 0     # counts down 180 frames (3s) while on oil
    player = Player(settings.get("car_color","red"))
    hud    = HUD(fonts)
    enemies, coins, obstacles, powerups = [], [], [], []
    offset = 0.0
    ct=et=ot=pt=0  # spawn timers
    CI,EI,OI,PI = int(80/smult),int(120/smult),int(150/smult),400
    last_mile = 0
    kl=kr=False   # key held flags

    while True:
        clock.tick(FPS)
        for e in pygame.event.get():
            if e.type==pygame.QUIT: pygame.quit(); sys.exit()
            if e.type==pygame.KEYDOWN:
                if e.key==pygame.K_LEFT  and not kl: player.move_left();  kl=True
                if e.key==pygame.K_RIGHT and not kr: player.move_right(); kr=True
                if e.key==pygame.K_ESCAPE: return "menu",player.score,player.distance//60,player.coins
            if e.type==pygame.KEYUP:
                if e.key==pygame.K_LEFT:  kl=False
                if e.key==pygame.K_RIGHT: kr=False

        # Scale enemy speed every 10 coins
        mile = player.coins//10
        if mile>last_mile: espd+=0.5*(mile-last_mile); last_mile=mile

        player.update(rspd)
        offset += rspd
        # Restore normal speed when oil slowdown expires
        if oil_timer > 0:
            oil_timer -= 1
            if oil_timer == 0:
                rspd = base_rspd
        aspd = rspd*(1.5 if player.nitro else 1)

        # Spawn coins (1-3 clustered)
        ct+=1
        if ct>=CI:
            ct=0; lane=random.randint(0,NUM_LANES-1)
            for i in range(random.randint(1,3)):
                c=Coin(lane); c.y-=i*50; coins.append(c)

        # Spawn enemy
        et+=1
        if et>=EI:
            et=0; lane=safe_lane(player.lane,enemies+obstacles)
            enemies.append(EnemyCar(lane,espd))

        # Spawn obstacle
        ot+=1
        if ot>=OI:
            ot=0; lane=random.randint(0,NUM_LANES-1)
            otype=random.choices(["barrier","oil","pothole","speedbump"],[.3,.3,.2,.2])[0]
            if all(getattr(o,"lane",-1)!=lane or o.y>100 for o in enemies+obstacles):
                obstacles.append(Obstacle(lane,otype))

        # Spawn power-up (one at a time)
        pt+=1
        if pt>=PI and not powerups:
            pt=0; powerups.append(PowerUp(random.randint(0,NUM_LANES-1),
                                          random.choice(["nitro","shield","repair"])))

        for lst in (enemies,coins,obstacles,powerups): [o.update(aspd) for o in lst]
        enemies   = [o for o in enemies   if not o.is_off_screen()]
        coins     = [o for o in coins     if not o.is_off_screen()]
        obstacles = [o for o in obstacles if not o.is_off_screen()]
        powerups  = [o for o in powerups  if not o.is_expired()]

        # Collect coins
        coins = [c for c in coins if not (player.rect.colliderect(c.rect) and
                 [setattr(player,"coins",player.coins+c.value),
                  setattr(player,"score",player.score+c.value*10)])]

        # Collect power-ups (only one active at a time)
        for p in powerups[:]:
            if player.rect.colliderect(p.rect):
                powerups.remove(p)
                if p.ptype=="nitro": player.nitro=True; player.nitro_timer=300
                elif p.ptype=="shield": player.shielded=True
                elif p.ptype=="repair" and obstacles: obstacles.pop(0)

        # Obstacle collisions
        for o in obstacles[:]:
            if player.rect.colliderect(o.rect):
                if o.lethal:
                    if player.shielded: player.shielded=False
                    else: player.alive=False
                else:
                    if o.obs_type == "oil":
                        # Oil spill: slow down for exactly 3 seconds then restore
                        rspd = max(2.0, base_rspd * 0.5)
                        oil_timer = 180  # 3 seconds at 60fps
                    else:
                        # Pothole/speedbump: instant tiny slowdown
                        rspd = max(2.0, rspd - 0.3)
                obstacles.remove(o)

        # Enemy collisions
        for e in enemies[:]:
            if player.rect.colliderect(e.rect):
                if player.shielded: player.shielded=False; enemies.remove(e)
                else: player.alive=False

        player.score = player.coins*10 + player.distance//60

        if not player.alive:
            dm=player.distance//60
            add_score(username,player.score,dm,player.coins)
            return "gameover",player.score,dm,player.coins

        draw_road(screen,offset)
        for lst in (enemies,coins,obstacles): [o.draw(screen) for o in lst]
        [p.draw(screen,fonts["small"]) for p in powerups]
        player.draw(screen)
        hud.draw(screen,player,FINISH_M,oil_timer)
        pygame.display.flip()

def main():
    pygame.init()
    pygame.mixer.init()
    screen = pygame.display.set_mode((SCREEN_W,SCREEN_H))
    pygame.display.set_caption("Neon Racer")
    clock  = pygame.time.Clock()
    load_assets(BASE_DIR)  # load sprites from assets/ relative to main.py

    # Load and play menu music (loops forever on all screens except gameplay)
    menu_music_path = os.path.join(BASE_DIR, "assets", "music_menu.wav")
    has_music = os.path.exists(menu_music_path)

    def music_play():
        """Start menu music only if sound is enabled in settings."""
        if has_music and settings.get("sound", True):
            if not pygame.mixer.music.get_busy():
                pygame.mixer.music.play(-1)

    def music_stop():
        """Stop music unconditionally."""
        if has_music:
            pygame.mixer.music.stop()

    fonts  = {"big":  pygame.font.SysFont("impact",54),
               "med":  pygame.font.SysFont("dejavusans",28,bold=True),
               "small":pygame.font.SysFont("dejavusans",20)}
    settings = load_settings()
    username = "Player"
    state    = "menu"
    screens  = {"menu": MainMenuScreen(fonts)}

    # Start music respecting initial settings
    if has_music:
        pygame.mixer.music.load(menu_music_path)
        pygame.mixer.music.set_volume(0.5)
    music_play()

    while True:
        if state=="menu":
            for e in pygame.event.get():
                if e.type==pygame.QUIT: pygame.quit(); sys.exit()
                r=screens["menu"].handle_event(e)
                if r=="Play":          screens["user"]=UsernameScreen(fonts); state="username"
                elif r=="Leaderboard": screens["lb"]=LeaderboardScreen(fonts); state="leaderboard"
                elif r=="Settings":    screens["set"]=SettingsScreen(fonts,settings); state="settings"
                elif r=="Quit":        pygame.quit(); sys.exit()
            screens["menu"].draw(screen)

        elif state=="username":
            for e in pygame.event.get():
                if e.type==pygame.QUIT: pygame.quit(); sys.exit()
                name=screens["user"].handle_event(e)
                if name:
                    username=name
                    music_stop()  # stop music during gameplay
                    state="game"
            screens["user"].draw(screen)

        elif state=="game":
            res,sc,dm,cn=run_game(screen,clock,fonts,settings,username)
            # Restart menu music after game ends — only if sound is enabled
            music_play()
            if res=="gameover":
                screens["go"]=GameOverScreen(fonts,sc,dm,cn,username); state="gameover"
            else:
                screens["menu"]=MainMenuScreen(fonts); state="menu"
            continue  # skip flip below

        elif state=="gameover":
            for e in pygame.event.get():
                if e.type==pygame.QUIT: pygame.quit(); sys.exit()
                r=screens["go"].handle_event(e)
                if r=="retry":   screens["user"]=UsernameScreen(fonts); state="username"
                elif r=="menu":  screens["menu"]=MainMenuScreen(fonts); state="menu"
            screens["go"].draw(screen)

        elif state=="leaderboard":
            for e in pygame.event.get():
                if e.type==pygame.QUIT: pygame.quit(); sys.exit()
                if screens["lb"].handle_event(e)=="back":
                    screens["menu"]=MainMenuScreen(fonts); state="menu"
            screens["lb"].draw(screen)

        elif state=="settings":
            for e in pygame.event.get():
                if e.type==pygame.QUIT: pygame.quit(); sys.exit()
                r=screens["set"].handle_event(e)
                if r=="back":
                    settings=screens["set"].s
                    # Apply sound setting immediately when leaving settings screen
                    if has_music:
                        if settings.get("sound", True):
                            pygame.mixer.music.set_volume(0.5)
                            music_play()
                        else:
                            music_stop()
                    screens["menu"]=MainMenuScreen(fonts); state="menu"
            screens["set"].draw(screen)

        pygame.display.flip()
        clock.tick(FPS)

if __name__=="__main__":
    main()