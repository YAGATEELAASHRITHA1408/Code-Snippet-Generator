-- SnipForge database schema (SQLite)

-- Code templates. Built-in ones are seeded on first run;
-- users can add their own from the "New template" page.
CREATE TABLE IF NOT EXISTS templates (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT    NOT NULL,
    language    TEXT    NOT NULL,
    category    TEXT    NOT NULL DEFAULT 'General',
    description TEXT    NOT NULL DEFAULT '',
    body        TEXT    NOT NULL,              -- template text with {{ blanks }}
    defaults    TEXT    NOT NULL DEFAULT '{}', -- JSON: blank name -> default value
    is_builtin  INTEGER NOT NULL DEFAULT 0,
    use_count   INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

-- Snippets the user generated and chose to save.
CREATE TABLE IF NOT EXISTS snippets (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT    NOT NULL,
    language    TEXT    NOT NULL,
    code        TEXT    NOT NULL,
    params      TEXT    NOT NULL DEFAULT '{}', -- JSON: values used to generate it
    template_id INTEGER REFERENCES templates(id) ON DELETE SET NULL,
    is_favorite INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE INDEX IF NOT EXISTS idx_templates_language ON templates(language);
CREATE INDEX IF NOT EXISTS idx_snippets_language  ON snippets(language);
CREATE INDEX IF NOT EXISTS idx_snippets_created   ON snippets(created_at);
