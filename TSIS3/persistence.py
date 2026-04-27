# persistence.py – save/load leaderboard.json and settings.json
import json, os

LEADERBOARD_FILE = "leaderboard.json"
SETTINGS_FILE    = "settings.json"
DEFAULT_SETTINGS = {"sound": True, "car_color": "red", "difficulty": "medium"}

def load_leaderboard():
    if not os.path.exists(LEADERBOARD_FILE): return []
    try:
        data = json.load(open(LEADERBOARD_FILE, encoding="utf-8"))
        return data if isinstance(data, list) else []
    except: return []

def save_leaderboard(entries):
    json.dump(entries, open(LEADERBOARD_FILE, "w", encoding="utf-8"), indent=2)

def add_score(name, score, distance, coins):
    entries = load_leaderboard() + [{"name": name, "score": score, "distance": distance, "coins": coins}]
    entries = sorted(entries, key=lambda e: e["score"], reverse=True)[:10]
    save_leaderboard(entries)
    return entries

def load_settings():
    s = dict(DEFAULT_SETTINGS)
    if os.path.exists(SETTINGS_FILE):
        try: s.update(json.load(open(SETTINGS_FILE, encoding="utf-8")))
        except: pass
    return s

def save_settings(s):
    json.dump(s, open(SETTINGS_FILE, "w", encoding="utf-8"), indent=2)