import psycopg2

# ─────────────────────────────────────────
# 🔌  NEON URL
# ─────────────────────────────────────────
DB_URL = "postgresql://neondb_owner:npg_U6RnPcYTFl2p@ep-nameless-frost-amno1hru-pooler.c-5.us-east-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
# ─────────────────────────────────────────

def get_conn():
    return psycopg2.connect(DB_URL)