# main.py — запуск игры, главный цикл

import pygame
from config import W, H
from db     import db_init, db_save, db_best, db_leaderboard
from game   import (load_settings, input_box, run_game,
                    screen_menu, screen_gameover,
                    screen_leaderboard, screen_settings)

def main():
    pygame.init()
    surf = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Snake")

    # Init DB
    try:
        db_init()
    except Exception as e:
        print(f"DB error: {e}")

    settings = load_settings()
    username = ""

    while True:
        action = screen_menu(surf)

        if action == "quit":
            break

        elif action == "leaderboard":
            try:    rows = db_leaderboard()
            except: rows = []
            screen_leaderboard(surf, rows)

        elif action == "settings":
            screen_settings(surf, settings)

        elif action == "play":
            if not username:
                username = input_box(surf, "Enter your username:")

            try:    best = db_best(username)
            except: best = 0

            result, score, level = run_game(surf, username, settings, best)

            if result == "quit":
                try: db_save(username, score, level)
                except: pass
                break

            try:
                db_save(username, score, level)
                best = db_best(username)
            except Exception as e:
                print(f"Save error: {e}")

            if result == "gameover":
                action2 = screen_gameover(surf, score, level, best)
                if action2 == "quit":
                    break

    pygame.quit()

if __name__ == "__main__":
    main()