-- Upsert contact (insert or update)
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
$$;

-- Procedure: add phone to contact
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
$$;

-- Procedure: move contact to group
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
$$;

-- Function: search contacts by name, email, phone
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
$$;

-- Function: paginated contacts with sorting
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
$$;

-- Procedure: delete contact by name or phone
CREATE OR REPLACE PROCEDURE delete_contact(p_value TEXT)
LANGUAGE plpgsql AS $$
BEGIN
    DELETE FROM contacts
    WHERE name = p_value
       OR id IN (SELECT contact_id FROM phones WHERE phone = p_value);
END;
$$;
