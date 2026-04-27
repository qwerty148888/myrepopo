# db.py — все функции для работы с базой данных Neon

import psycopg2

# ─────────────────────────────────────────
# NEON URL
# ─────────────────────────────────────────
DB_URL = "postgresql://neondb_owner:npg_U6RnPcYTFl2p@ep-nameless-frost-amno1hru-pooler.c-5.us-east-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"

def db_init():
    """Create tables if they don't exist."""
    conn = psycopg2.connect(DB_URL)
    cur  = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS players (
            id       SERIAL PRIMARY KEY,
            username VARCHAR(50) UNIQUE NOT NULL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS game_sessions (
            id            SERIAL PRIMARY KEY,
            player_id     INTEGER REFERENCES players(id),
            score         INTEGER   NOT NULL,
            level_reached INTEGER   NOT NULL,
            played_at     TIMESTAMP DEFAULT NOW()
        )
    """)
    conn.commit()
    cur.close()
    conn.close()

def db_save(username, score, level):
    """Save game result. Create player if new."""
    conn = psycopg2.connect(DB_URL)
    cur  = conn.cursor()
    cur.execute("INSERT INTO players (username) VALUES (%s) ON CONFLICT (username) DO NOTHING", (username,))
    cur.execute("SELECT id FROM players WHERE username = %s", (username,))
    pid = cur.fetchone()[0]
    cur.execute("INSERT INTO game_sessions (player_id, score, level_reached) VALUES (%s,%s,%s)", (pid, score, level))
    conn.commit()
    cur.close()
    conn.close()

def db_leaderboard():
    """Top 10 scores."""
    conn = psycopg2.connect(DB_URL)
    cur  = conn.cursor()
    cur.execute("""
        SELECT p.username, s.score, s.level_reached, s.played_at
        FROM game_sessions s
        JOIN players p ON p.id = s.player_id
        ORDER BY s.score DESC LIMIT 10
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

def db_best(username):
    """Personal best score for username."""
    conn = psycopg2.connect(DB_URL)
    cur  = conn.cursor()
    cur.execute("""
        SELECT MAX(s.score) FROM game_sessions s
        JOIN players p ON p.id = s.player_id
        WHERE p.username = %s
    """, (username,))
    val = cur.fetchone()[0]
    cur.close()
    conn.close()
    return val or 0