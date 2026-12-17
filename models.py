"""All SQL queries live here, so the routes in app.py never touch SQL directly."""
import json

from database import get_db


# ---------------------------------------------------------------- templates

def _template(row):
    if row is None:
        return None
    item = dict(row)
    item["defaults"] = json.loads(item["defaults"] or "{}")
    return item


def list_templates(language=None, search=None):
    sql = "SELECT * FROM templates WHERE 1 = 1"
    args = []
    if language:
        sql += " AND language = ?"
        args.append(language)
    if search:
        like = f"%{search}%"
        sql += " AND (name LIKE ? OR description LIKE ? OR category LIKE ?)"
        args += [like, like, like]
    sql += " ORDER BY is_builtin DESC, category, name"
    return [_template(r) for r in get_db().execute(sql, args).fetchall()]


def get_template(template_id):
    row = get_db().execute("SELECT * FROM templates WHERE id = ?", (template_id,)).fetchone()
    return _template(row)


def create_template(name, language, category, description, body, defaults):
    db = get_db()
    cur = db.execute(
        """INSERT INTO templates (name, language, category, description, body, defaults)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (name, language, category, description, body, json.dumps(defaults)),
    )
    db.commit()
    return cur.lastrowid


def delete_template(template_id):
    """Only custom templates can be deleted. Saved snippets keep their code."""
    db = get_db()
    cur = db.execute("DELETE FROM templates WHERE id = ? AND is_builtin = 0", (template_id,))
    db.commit()
    return cur.rowcount > 0


def increment_template_use(template_id):
    db = get_db()
    db.execute("UPDATE templates SET use_count = use_count + 1 WHERE id = ?", (template_id,))
    db.commit()


def template_counts_by_language():
    rows = get_db().execute(
        "SELECT language, COUNT(*) AS n FROM templates GROUP BY language"
    ).fetchall()
    return {r["language"]: r["n"] for r in rows}


def list_categories():
    rows = get_db().execute("SELECT DISTINCT category FROM templates ORDER BY category").fetchall()
    return [r["category"] for r in rows]


# ---------------------------------------------------------------- snippets

def _snippet(row):
    if row is None:
        return None
    item = dict(row)
    item["params"] = json.loads(item["params"] or "{}")
    return item


def list_snippets(search=None, language=None, favorites_only=False):
    sql = """SELECT s.*, t.name AS template_name
             FROM snippets s LEFT JOIN templates t ON t.id = s.template_id
             WHERE 1 = 1"""
    args = []
    if search:
        like = f"%{search}%"
        sql += " AND (s.title LIKE ? OR s.code LIKE ?)"
        args += [like, like]
    if language:
        sql += " AND s.language = ?"
        args.append(language)
    if favorites_only:
        sql += " AND s.is_favorite = 1"
    sql += " ORDER BY s.created_at DESC, s.id DESC"
    return [_snippet(r) for r in get_db().execute(sql, args).fetchall()]


def get_snippet(snippet_id):
    row = get_db().execute(
        """SELECT s.*, t.name AS template_name
           FROM snippets s LEFT JOIN templates t ON t.id = s.template_id
           WHERE s.id = ?""",
        (snippet_id,),
    ).fetchone()
    return _snippet(row)


def create_snippet(title, language, code, params, template_id):
    db = get_db()
    cur = db.execute(
        """INSERT INTO snippets (title, language, code, params, template_id)
           VALUES (?, ?, ?, ?, ?)""",
        (title, language, code, json.dumps(params), template_id),
    )
    db.commit()
    return cur.lastrowid


def toggle_favorite(snippet_id):
    db = get_db()
    db.execute(
        "UPDATE snippets SET is_favorite = 1 - is_favorite WHERE id = ?", (snippet_id,)
    )
    db.commit()


def delete_snippet(snippet_id):
    db = get_db()
    cur = db.execute("DELETE FROM snippets WHERE id = ?", (snippet_id,))
    db.commit()
    return cur.rowcount > 0


def snippet_languages():
    rows = get_db().execute("SELECT DISTINCT language FROM snippets").fetchall()
    return {r["language"] for r in rows}


# ---------------------------------------------------------------- stats

def get_stats():
    db = get_db()

    def one(sql):
        return db.execute(sql).fetchone()[0]

    return {
        "templates": one("SELECT COUNT(*) FROM templates"),
        "languages": one("SELECT COUNT(DISTINCT language) FROM templates"),
        "snippets": one("SELECT COUNT(*) FROM snippets"),
        "favorites": one("SELECT COUNT(*) FROM snippets WHERE is_favorite = 1"),
    }
