"""Database connectivity: opening/closing the SQLite connection and setup."""
import json
import os
import sqlite3

import click
from flask import current_app, g


def get_db():
    """Return the SQLite connection for the current request (opened once per request)."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row          # rows behave like dicts: row["title"]
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_error=None):
    """Close the connection at the end of every request."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(reset=False):
    """Create the tables (and drop them first if reset=True), then seed templates."""
    db = get_db()
    if reset:
        db.executescript("DROP TABLE IF EXISTS snippets; DROP TABLE IF EXISTS templates;")
    with current_app.open_resource("schema.sql") as f:
        db.executescript(f.read().decode("utf-8"))
    seed_builtin_templates(db)
    db.commit()


def seed_builtin_templates(db):
    """Insert the built-in templates once, on an empty database."""
    from seed_data import BUILTIN_TEMPLATES

    already = db.execute("SELECT COUNT(*) FROM templates WHERE is_builtin = 1").fetchone()[0]
    if already:
        return
    db.executemany(
        """INSERT INTO templates (name, language, category, description, body, defaults, is_builtin)
           VALUES (?, ?, ?, ?, ?, ?, 1)""",
        [
            (t["name"], t["language"], t["category"], t["description"],
             t["body"].strip("\n"), json.dumps(t["defaults"]))
            for t in BUILTIN_TEMPLATES
        ],
    )


@click.command("init-db")
@click.option("--reset", is_flag=True, help="Delete all data and start fresh.")
def init_db_command(reset):
    """flask --app app init-db [--reset]"""
    init_db(reset=reset)
    click.echo("Database reset and seeded." if reset else "Database ready.")


def init_app(app):
    """Register database hooks on the Flask app and make sure the tables exist."""
    os.makedirs(os.path.dirname(app.config["DATABASE"]), exist_ok=True)
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    with app.app_context():
        init_db()
