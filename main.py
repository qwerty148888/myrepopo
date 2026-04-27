import psycopg2
import psycopg2.extras
import csv
import json

# ─────────────────────────────────────────
# 🔌 ВСТАВЬ СЮДА СВОЙ NEON URL
# ─────────────────────────────────────────
DB_URL = "postgresql://neondb_owner:npg_U6RnPcYTFl2p@ep-nameless-frost-amno1hru-pooler.c-5.us-east-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
# ─────────────────────────────────────────

def get_conn():
    return psycopg2.connect(DB_URL)

def parse_date(s):
    if not s:
        return None
    from datetime import datetime
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(s.strip(), fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    print(f"  ⚠ Неверная дата '{s}' — ожидается YYYY-MM-DD. Пропускаю.")
    return None


# ══════════════════════════════════════════
#  ИНИЦИАЛИЗАЦИЯ БД
# ══════════════════════════════════════════

def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS groups (
            id   SERIAL PRIMARY KEY,
            name VARCHAR(50) UNIQUE NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS contacts (
            id         SERIAL PRIMARY KEY,
            name       VARCHAR(100) UNIQUE NOT NULL,
            email      VARCHAR(100),
            birthday   DATE,
            group_id   INTEGER REFERENCES groups(id) ON DELETE SET NULL,
            created_at TIMESTAMPTZ DEFAULT NOW()
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS phones (
            id         SERIAL PRIMARY KEY,
            contact_id INTEGER NOT NULL REFERENCES contacts(id) ON DELETE CASCADE,
            phone      VARCHAR(20) NOT NULL,
            type       VARCHAR(10) DEFAULT 'mobile' CHECK (type IN ('home', 'work', 'mobile')),
            UNIQUE (contact_id, phone)
        )
    """)

    cur.execute("""
        CREATE OR REPLACE FUNCTION upsert_contact(
            p_name       TEXT,
            p_email      TEXT DEFAULT NULL,
            p_birthday   DATE DEFAULT NULL,
            p_group_name TEXT DEFAULT NULL
        ) RETURNS INTEGER LANGUAGE plpgsql AS $$
        DECLARE v_gid INTEGER; v_id INTEGER;
        BEGIN
            IF p_group_name IS NOT NULL THEN
                INSERT INTO groups (name) VALUES (p_group_name) ON CONFLICT (name) DO NOTHING;
                SELECT id INTO v_gid FROM groups WHERE name = p_group_name;
            END IF;
            INSERT INTO contacts (name, email, birthday, group_id)
            VALUES (p_name, p_email, p_birthday, v_gid)
            ON CONFLICT (name) DO UPDATE SET
                email    = EXCLUDED.email,
                birthday = EXCLUDED.birthday,
                group_id = COALESCE(EXCLUDED.group_id, contacts.group_id)
            RETURNING id INTO v_id;
            RETURN v_id;
        END;
        $$
    """)

    cur.execute("""
        CREATE OR REPLACE PROCEDURE add_phone(
            p_contact_name VARCHAR,
            p_phone        VARCHAR,
            p_type         VARCHAR DEFAULT 'mobile'
        ) LANGUAGE plpgsql AS $$
        DECLARE v_id INTEGER;
        BEGIN
            SELECT id INTO v_id FROM contacts WHERE name = p_contact_name;
            IF v_id IS NULL THEN
                RAISE EXCEPTION 'Contact "%" not found', p_contact_name;
            END IF;
            INSERT INTO phones (contact_id, phone, type)
            VALUES (v_id, p_phone, p_type)
            ON CONFLICT DO NOTHING;
        END;
        $$
    """)

    cur.execute("""
        CREATE OR REPLACE PROCEDURE move_to_group(
            p_contact_name VARCHAR,
            p_group_name   VARCHAR
        ) LANGUAGE plpgsql AS $$
        DECLARE v_gid INTEGER;
        BEGIN
            INSERT INTO groups (name) VALUES (p_group_name) ON CONFLICT (name) DO NOTHING;
            SELECT id INTO v_gid FROM groups WHERE name = p_group_name;
            UPDATE contacts SET group_id = v_gid WHERE name = p_contact_name;
        END;
        $$
    """)

    cur.execute("""
        CREATE OR REPLACE FUNCTION search_contacts(p_query TEXT)
        RETURNS TABLE (
            name TEXT, email TEXT, birthday DATE, group_name TEXT, phones TEXT
        ) LANGUAGE sql STABLE AS $$
            SELECT c.name, c.email, c.birthday, g.name,
                   STRING_AGG(p.phone || ' (' || p.type || ')', ', ')
            FROM contacts c
            LEFT JOIN groups g ON g.id = c.group_id
            LEFT JOIN phones p ON p.contact_id = c.id
            WHERE c.name  ILIKE '%' || p_query || '%'
               OR c.email ILIKE '%' || p_query || '%'
               OR p.phone ILIKE '%' || p_query || '%'
            GROUP BY c.name, c.email, c.birthday, g.name
            ORDER BY c.name;
        $$
    """)

    cur.execute("""
        CREATE OR REPLACE FUNCTION paginated_contacts(
            p_limit  INTEGER DEFAULT 5,
            p_offset INTEGER DEFAULT 0,
            p_sort   TEXT    DEFAULT 'name'
        ) RETURNS TABLE (
            name TEXT, email TEXT, birthday DATE, group_name TEXT, phones TEXT
        ) LANGUAGE plpgsql STABLE AS $$
        BEGIN
            IF p_sort NOT IN ('name','birthday','created_at') THEN
                p_sort := 'name';
            END IF;
            RETURN QUERY EXECUTE format(
                'SELECT c.name::TEXT, c.email::TEXT, c.birthday,
                        g.name::TEXT,
                        STRING_AGG(p.phone || '' ('' || p.type || '')'', '', '')
                 FROM contacts c
                 LEFT JOIN groups g ON g.id = c.group_id
                 LEFT JOIN phones p ON p.contact_id = c.id
                 GROUP BY c.name, c.email, c.birthday, g.name, c.%I
                 ORDER BY c.%I
                 LIMIT %s OFFSET %s',
                p_sort, p_sort, p_limit, p_offset
            );
        END;
        $$
    """)

    cur.execute("""
        CREATE OR REPLACE PROCEDURE delete_contact(p_value TEXT)
        LANGUAGE plpgsql AS $$
        BEGIN
            DELETE FROM contacts
            WHERE name = p_value
               OR id IN (SELECT contact_id FROM phones WHERE phone = p_value);
        END;
        $$
    """)

    conn.commit()
    cur.close()
    conn.close()
    print("✅ База данных готова.")


# ══════════════════════════════════════════
#  ВСПОМОГАТЕЛЬНАЯ ПЕЧАТЬ
# ══════════════════════════════════════════

def print_rows(rows):
    if not rows:
        print("  (нет результатов)")
        return
    cols = ["name", "email", "birthday", "group", "phones"]
    print("-" * 80)
    for row in rows:
        line = "  ".join(f"{cols[i]}: {row[i] or '—'}" for i in range(len(row)))
        print(" ", line)
    print("-" * 80)


# ══════════════════════════════════════════
#  CRUD
# ══════════════════════════════════════════

def add_contact():
    name     = input("Имя контакта: ")
    email    = input("Email (Enter — пропустить): ") or None
    birthday = input("День рождения YYYY-MM-DD (Enter — пропустить): ") or None
    group    = input("Группа (Enter — пропустить): ") or None
    phone    = input("Телефон (Enter — пропустить): ") or None
    ptype    = None
    if phone:
        ptype = input("Тип (mobile/home/work, Enter=mobile): ") or "mobile"

    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT upsert_contact(%s,%s,%s,%s)", (name, email, birthday, group))
    if phone:
        cur.execute("CALL add_phone(%s,%s,%s)", (name, phone, ptype))
    conn.commit()
    cur.close()
    conn.close()
    print("✅ Сохранено.")


def delete_contact():
    value = input("Имя или телефон: ")
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("CALL delete_contact(%s)", (value,))
    conn.commit()
    cur.close()
    conn.close()
    print("✅ Удалено.")


def update_contact():
    name = input("Имя контакта: ")
    print("Что изменить? 1) Имя  2) Email  3) День рождения  4) Группа  5) Телефон")
    choice = input("Выбор: ").strip()
    conn = get_conn()
    cur = conn.cursor()
    if choice == "1":
        value = input("Новое имя: ")
        cur.execute("UPDATE contacts SET name = %s WHERE name = %s", (value, name))
    elif choice == "2":
        value = input("Новый email: ")
        cur.execute("UPDATE contacts SET email = %s WHERE name = %s", (value, name))
    elif choice == "3":
        value = parse_date(input("Новый день рождения YYYY-MM-DD: "))
        if not value:
            cur.close(); conn.close(); return
        cur.execute("UPDATE contacts SET birthday = %s WHERE name = %s", (value, name))
    elif choice == "4":
        value = input("Новая группа: ")
        cur.execute("INSERT INTO groups (name) VALUES (%s) ON CONFLICT (name) DO NOTHING", (value,))
        cur.execute("UPDATE contacts SET group_id = (SELECT id FROM groups WHERE name = %s) WHERE name = %s", (value, name))
    elif choice == "5":
        old_phone = input("Старый номер: ")
        new_phone = input("Новый номер: ")
        cur.execute("UPDATE phones SET phone = %s WHERE phone = %s AND contact_id = (SELECT id FROM contacts WHERE name = %s)", (new_phone, old_phone, name))
    else:
        print("❌ Неверный выбор.")
        cur.close(); conn.close(); return
    conn.commit()
    cur.close()
    conn.close()
    print("✅ Обновлено.")


# ══════════════════════════════════════════
#  ПОИСК И ФИЛЬТРЫ
# ══════════════════════════════════════════

def search():
    q = input("Поиск (имя / телефон / email): ")
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM search_contacts(%s)", (q,))
    print_rows(cur.fetchall())
    cur.close()
    conn.close()


def search_by_email():
    q = input("Email (часть адреса): ")
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT c.name, c.email, c.birthday, g.name,
               STRING_AGG(p.phone || ' (' || p.type || ')', ', ')
        FROM contacts c
        LEFT JOIN groups g ON g.id = c.group_id
        LEFT JOIN phones p ON p.contact_id = c.id
        WHERE c.email ILIKE %s
        GROUP BY c.name, c.email, c.birthday, g.name
    """, (f"%{q}%",))
    print_rows(cur.fetchall())
    cur.close()
    conn.close()


def filter_by_group():
    group = input("Название группы: ")
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT c.name, c.email, c.birthday, g.name,
               STRING_AGG(p.phone || ' (' || p.type || ')', ', ')
        FROM contacts c
        LEFT JOIN groups g ON g.id = c.group_id
        LEFT JOIN phones p ON p.contact_id = c.id
        WHERE g.name ILIKE %s
        GROUP BY c.name, c.email, c.birthday, g.name
        ORDER BY c.name
    """, (group,))
    print_rows(cur.fetchall())
    cur.close()
    conn.close()


def sort_results():
    print("Сортировка: 1) По имени  2) По дню рождения  3) По дате добавления")
    choice = input("Выбор (Enter=1): ") or "1"
    order = {"1": "c.name", "2": "c.birthday NULLS LAST", "3": "c.created_at"}.get(choice, "c.name")
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(f"""
        SELECT c.name, c.email, c.birthday, g.name,
               STRING_AGG(p.phone || ' (' || p.type || ')', ', ')
        FROM contacts c
        LEFT JOIN groups g ON g.id = c.group_id
        LEFT JOIN phones p ON p.contact_id = c.id
        GROUP BY c.name, c.email, c.birthday, g.name, c.created_at
        ORDER BY {order}
    """)
    print_rows(cur.fetchall())
    cur.close()
    conn.close()


# ══════════════════════════════════════════
#  ТЕЛЕФОНЫ И ГРУППЫ
# ══════════════════════════════════════════

def add_phone():
    name  = input("Имя контакта: ")
    phone = input("Телефон: ")
    ptype = input("Тип (mobile/home/work, Enter=mobile): ") or "mobile"
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("CALL add_phone(%s,%s,%s)", (name, phone, ptype))
    conn.commit()
    cur.close()
    conn.close()
    print("✅ Телефон добавлен.")


def move_group():
    name  = input("Имя контакта: ")
    group = input("Группа: ")
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("CALL move_to_group(%s,%s)", (name, group))
    conn.commit()
    cur.close()
    conn.close()
    print("✅ Перемещено.")


# ══════════════════════════════════════════
#  ПОСТРАНИЧНАЯ НАВИГАЦИЯ
# ══════════════════════════════════════════

def browse():
    sort   = input("Сортировка (name / birthday / created_at, Enter=name): ") or "name"
    limit  = int(input("Сколько записей на странице (Enter=5): ") or 5)
    offset = int(input("С какой записи начать, offset (Enter=0): ") or 0)

    while True:
        conn = get_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM paginated_contacts(%s,%s,%s)", (limit, offset, sort))
        rows = cur.fetchall()
        cur.close()
        conn.close()

        print(f"\n--- offset={offset} limit={limit} ---")
        print_rows(rows)

        nav = input("n — следующая  p — предыдущая  q — выход: ").lower()
        if nav == "n":
            if len(rows) == limit:
                offset += limit
            else:
                print("Это последняя страница.")
        elif nav == "p":
            offset = max(0, offset - limit)
        elif nav == "q":
            break


# ══════════════════════════════════════════
#  BULK INSERT С ВАЛИДАЦИЕЙ
# ══════════════════════════════════════════

def bulk_insert(contacts: list, on_duplicate="ask"):
    ok, errors = 0, []
    for i, c in enumerate(contacts):
        if not c.get("name"):
            errors.append(f"[{i}] Нет name: {c}")
            continue
        try:
            conn = get_conn()
            cur = conn.cursor()
            cur.execute("SELECT id FROM contacts WHERE name = %s", (c["name"],))
            existing = cur.fetchone()
            if existing:
                action = on_duplicate
                if action == "ask":
                    ans = input(f"  Дубликат '{c['name']}' — [s]kip / [o]verwrite? ").lower()
                    action = "overwrite" if ans == "o" else "skip"
                if action == "skip":
                    print(f"  Пропущен: {c['name']}")
                    cur.close()
                    conn.close()
                    continue
            cur.execute("SELECT upsert_contact(%s,%s,%s,%s)", (
                c["name"], c.get("email"), c.get("birthday"), c.get("group_name")
            ))
            for ph in c.get("phones", []):
                ptype = ph.get("type", "mobile") if isinstance(ph, dict) else "mobile"
                phone = ph.get("phone") if isinstance(ph, dict) else ph
                cur.execute("CALL add_phone(%s,%s,%s)", (c["name"], phone, ptype))
            conn.commit()
            cur.close()
            conn.close()
            ok += 1
        except Exception as e:
            errors.append(f"[{i}] {c.get('name')}: {e}")
    print(f"✅ Вставлено: {ok}  ❌ Ошибок: {len(errors)}")
    for e in errors:
        print(f"   ⚠ {e}")


def bulk_insert_manual():
    print("Вводи контакты один за одним. Пустое имя — завершить.")
    contacts = []
    while True:
        name = input("Имя (Enter — завершить): ").strip()
        if not name:
            break
        email    = input("Email (Enter — пропустить): ") or None
        birthday = input("День рождения YYYY-MM-DD (Enter — пропустить): ") or None
        group    = input("Группа (Enter — пропустить): ") or None
        phone    = input("Телефон (Enter — пропустить): ") or None
        ptype    = None
        if phone:
            ptype = input("Тип (mobile/home/work, Enter=mobile): ") or "mobile"
        phones = [{"phone": phone, "type": ptype}] if phone else []
        contacts.append({
            "name": name, "email": email, "birthday": birthday,
            "group_name": group, "phones": phones
        })
    if contacts:
        bulk_insert(contacts)
    else:
        print("Ничего не введено.")


# ══════════════════════════════════════════
#  CSV ИМПОРТ
# ══════════════════════════════════════════

def import_csv():
    path = input("Путь к CSV файлу: ")
    mode = input("При дубликате — [a]sk / [s]kip / [o]verwrite (Enter=ask): ").lower() or "ask"
    on_dup = {"s": "skip", "o": "overwrite"}.get(mode, "ask")
    contacts = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            phones = []
            if row.get("phone"):
                phones = [{"phone": row["phone"], "type": row.get("type", "mobile")}]
            contacts.append({
                "name":       row.get("name", ""),
                "email":      row.get("email"),
                "birthday":   row.get("birthday"),
                "group_name": row.get("group_name"),
                "phones":     phones,
            })
    bulk_insert(contacts, on_duplicate=on_dup)


# ══════════════════════════════════════════
#  JSON ЭКСПОРТ И ИМПОРТ
# ══════════════════════════════════════════

def export_json():
    path = input("Имя файла (Enter = contacts.json): ") or "contacts.json"
    conn = get_conn()
    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    cur.execute("""
        SELECT c.name, c.email, c.birthday::TEXT, g.name AS group_name,
               COALESCE(
                   JSON_AGG(JSON_BUILD_OBJECT('phone', p.phone, 'type', p.type))
                   FILTER (WHERE p.id IS NOT NULL), '[]'
               ) AS phones
        FROM contacts c
        LEFT JOIN groups g ON g.id = c.group_id
        LEFT JOIN phones p ON p.contact_id = c.id
        GROUP BY c.name, c.email, c.birthday, g.name
        ORDER BY c.name
    """)
    data = [dict(r) for r in cur.fetchall()]
    cur.close()
    conn.close()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)
    print(f"✅ Экспортировано {len(data)} контактов -> {path}")


def import_json():
    path = input("Путь к JSON файлу: ")
    mode = input("При дубликате — [a]sk / [s]kip / [o]verwrite (Enter=ask): ").lower() or "ask"
    on_dup = {"s": "skip", "o": "overwrite"}.get(mode, "ask")
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    contacts = [{
        "name":       item.get("name", ""),
        "email":      item.get("email"),
        "birthday":   item.get("birthday"),
        "group_name": item.get("group_name"),
        "phones":     item.get("phones", []),
    } for item in data]
    bulk_insert(contacts, on_duplicate=on_dup)


# ══════════════════════════════════════════
#  МЕНЮ
# ══════════════════════════════════════════

MENU = """
1  Добавить контакт
2  Удалить контакт
3  Обновить контакт
4  Поиск (все поля)
5  Поиск по email
6  Фильтр по группе
7  Сортировка и список
8  Список (постранично)
9  Добавить телефон
10 Переместить в группу
11 Массовая вставка вручную
12 Импорт CSV
13 Импорт JSON
14 Экспорт JSON
0  Выход
"""

ACTIONS = {
    "1":  add_contact,
    "2":  delete_contact,
    "3":  update_contact,
    "4":  search,
    "5":  search_by_email,
    "6":  filter_by_group,
    "7":  sort_results,
    "8":  browse,
    "9":  add_phone,
    "10": move_group,
    "11": bulk_insert_manual,
    "12": import_csv,
    "13": import_json,
    "14": export_json,
}

# ══════════════════════════════════════════
#  ЗАПУСК
# ══════════════════════════════════════════

print("Подключение к Neon и инициализация БД...")
try:
    init_db()
except Exception as e:
    print(f"Ошибка подключения: {e}")
    print("Проверь DB_URL в начале файла.")
    exit()

while True:
    print(MENU)
    choice = input("> ").strip()
    if choice == "0":
        print("Выход.")
        break
    action = ACTIONS.get(choice)
    if action:
        try:
            action()
        except Exception as e:
            print(f"Ошибка: {e}")
    else:
        print("Неверный выбор.")