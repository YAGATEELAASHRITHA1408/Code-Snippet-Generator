"""Application settings and the list of supported languages."""
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # Change SECRET_KEY before deploying anywhere public.
    SECRET_KEY = os.environ.get("SECRET_KEY", "snipforge-dev-key-change-me")
    # SQLite database file. It is created automatically on first run.
    DATABASE = os.environ.get(
        "SNIPFORGE_DB", os.path.join(BASE_DIR, "instance", "snipforge.db")
    )


# key -> display label, file extension, highlight.js class, swatch colour
LANGUAGES = {
    "python":     {"label": "Python",     "ext": "py",   "hljs": "python",     "color": "#3572A5"},
    "javascript": {"label": "JavaScript", "ext": "js",   "hljs": "javascript", "color": "#F1E05A"},
    "java":       {"label": "Java",       "ext": "java", "hljs": "java",       "color": "#B07219"},
    "c":          {"label": "C",          "ext": "c",    "hljs": "c",          "color": "#7A7F87"},
    "cpp":        {"label": "C++",        "ext": "cpp",  "hljs": "cpp",        "color": "#F34B7D"},
    "sql":        {"label": "SQL",        "ext": "sql",  "hljs": "sql",        "color": "#E38C00"},
    "html":       {"label": "HTML",       "ext": "html", "hljs": "xml",        "color": "#E34C26"},
    "css":        {"label": "CSS",        "ext": "css",  "hljs": "css",        "color": "#663399"},
}
