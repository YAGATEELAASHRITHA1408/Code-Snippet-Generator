# SnipForge: Code Snippet Generator

A small website that writes boilerplate code for you. Pick a template (for example
*Java class with getters and setters*), fill in a few values (`Student`,
`name:String, age:int`) and SnipForge generates the complete code. You can copy it,
download it as a file or save it to your snippet library.

Built with **Python (Flask)** for the backend, **SQLite** for the database and
**HTML, CSS and JavaScript (Jinja templates)** for the frontend.

---

## Features

- **16 built-in templates** in Python, JavaScript, Java, C, SQL, HTML and CSS
- **Live generator**: every blank in a template becomes a form field
- **Smart naming**: type `bank account` and get `BankAccount`, `bankAccount`, `bank_account` or `bank-account` wherever each style is needed
- **Snippet library**: save, search, filter by language, star favourites, download, delete
- **Regenerate**: reopen a saved snippet in the generator with its values filled in
- **Custom templates**: write your own with a live preview, stored in the database
- **JSON API** for templates, generation and snippets
- **Works offline**: fonts and syntax highlighting are bundled; no CDN needed
- Responsive layout down to phone size, keyboard accessible

---

## Quick start

You need **Python 3.9 or newer**.

**Windows (Command Prompt or PowerShell)**

```bat
cd snipforge
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

**macOS / Linux**

```bash
cd snipforge
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python3 app.py
```

Open **http://127.0.0.1:5000** in your browser.

The database file `instance/snipforge.db` is created automatically the first time
the app starts, and the 16 built-in templates are loaded into it.

To wipe everything and start fresh:

```bash
flask --app app init-db --reset
```

To run the tests:

```bash
python -m unittest -v test_app
```

---

## Project structure

```
snipforge/
├── app.py              Backend: Flask routes (pages + JSON API)
├── database.py         Database connectivity: open/close SQLite, create tables, seed
├── models.py           All SQL queries (templates and snippets)
├── generator.py        Code generation engine (fills in template blanks safely)
├── seed_data.py        The 16 built-in templates
├── schema.sql          Database tables
├── config.py           Settings and the list of supported languages
├── test_app.py         Unit tests
├── requirements.txt    Python packages (just Flask)
├── templates/          Frontend: HTML pages (Jinja)
│   ├── base.html           Shared layout: header, navigation, footer
│   ├── index.html          Home: hero + template browser with search and filters
│   ├── generate.html       Generator: value form + generated code
│   ├── library.html        My snippets: search, filter, star
│   ├── snippet.html        One saved snippet: copy, download, regenerate, delete
│   ├── template_form.html  New template editor with preview
│   └── 404.html
├── static/
│   ├── css/style.css       All styles
│   ├── js/main.js          Copy, download, instant search, confirm dialogs
│   ├── fonts/              Archivo + JetBrains Mono (SIL Open Font License)
│   └── vendor/highlight/   highlight.js for syntax colours (BSD licence)
└── instance/
    └── snipforge.db        SQLite database (created on first run)
```

### How the three layers connect

```
Browser (HTML/CSS/JS)
   │  form submit / link / fetch
   ▼
app.py  (Flask routes)  ──►  generator.py  (fill blanks → code)
   │
   ▼
models.py  (SQL queries)
   │
   ▼
database.py  ──►  instance/snipforge.db  (SQLite)
```

1. You submit the form on the generator page (`POST /generate/<id>`).
2. `app.py` loads the template from the database through `models.get_template()`.
3. `generator.render_snippet()` fills the blanks with your values.
4. The page shows the code. **Save to library** sends `POST /snippets`, which
   stores it with `models.create_snippet()`.

`database.get_db()` opens one SQLite connection per request, and
`close_db()` closes it automatically when the request ends.

---

## Database design

**templates**

| Column      | Type    | Notes |
|-------------|---------|-------|
| id          | INTEGER | Primary key |
| name        | TEXT    | e.g. "Class with constructor" |
| language    | TEXT    | python, javascript, java, c, cpp, sql, html, css |
| category    | TEXT    | e.g. OOP, Queries |
| description | TEXT    | |
| body        | TEXT    | Template code with `{{ blanks }}` |
| defaults    | TEXT    | JSON: blank name → example value |
| is_builtin  | INTEGER | 1 = built-in (can't be deleted) |
| use_count   | INTEGER | How many times it was generated |
| created_at  | TEXT    | |

**snippets**

| Column      | Type    | Notes |
|-------------|---------|-------|
| id          | INTEGER | Primary key |
| title       | TEXT    | |
| language    | TEXT    | |
| code        | TEXT    | The generated code |
| params      | TEXT    | JSON: the values used |
| template_id | INTEGER | Foreign key → templates.id (set to NULL if the template is deleted) |
| is_favorite | INTEGER | 1 = starred |
| created_at  | TEXT    | |

All queries use `?` placeholders, so user input can't inject SQL.

---

## Pages and routes

| Method | URL | What it does |
|--------|-----|--------------|
| GET  | `/` | Home page and template browser (`?q=` search, `?lang=` filter) |
| GET / POST | `/generate/<id>` | Show the form / generate code |
| POST | `/snippets` | Save a generated snippet |
| GET  | `/snippets` | Library (`?q=`, `?lang=`, `?fav=1`) |
| GET  | `/snippets/<id>` | Snippet detail |
| GET  | `/snippets/<id>/download` | Download as a file (Java files are named after the class) |
| POST | `/snippets/<id>/favorite` | Star / unstar |
| POST | `/snippets/<id>/delete` | Delete a snippet |
| GET / POST | `/templates/new` | Write, preview and save a custom template |
| POST | `/templates/<id>/delete` | Delete a custom template |

## JSON API

```bash
# List templates and their blanks
curl http://127.0.0.1:5000/api/templates

# Generate code
curl -X POST http://127.0.0.1:5000/api/generate \
     -H "Content-Type: application/json" \
     -d '{"template_id": 12, "values": {"table_name": "orders", "columns": "item, qty:INTEGER", "dialect": "mysql"}}'

# List saved snippets
curl http://127.0.0.1:5000/api/snippets
```

From Python:

```python
import requests
r = requests.post("http://127.0.0.1:5000/api/generate",
                  json={"template_id": 2, "values": {"class_name": "Car", "attributes": "make, model"}})
print(r.json()["code"])
```

---

## Writing your own templates

Go to **New template**. Blanks use double braces, and a helper after `|` changes
how the value is written:

| You write | Value | Result |
|-----------|-------|--------|
| `{{ name }}` | user name | user name |
| `{{ name\|pascal }}` | user name | UserName |
| `{{ name\|camel }}` | user name | userName |
| `{{ name\|snake }}` | UserName | user_name |
| `{{ name\|kebab }}` | User Name | user-name |
| `{{ name\|upper }}` | get | GET |

Repeat a line for each item in a comma-separated list:

```
{% for f in fields|csv %}
    self.{{ f|snake }} = {{ f|snake }}
{% endfor %}
```

For `name:Type` pairs (useful for Java or SQL), use `typed`:

```
{% for name, type in fields|typed('String') %}
    private {{ type }} {{ name }};
{% endfor %}
```

Add example values, one per line, as `name = value`. Choose **Preview** to check
the output before saving.

Templates run inside Jinja's **sandbox**, so a template can't access Python
internals or files on your computer.

---

## Ideas for extending it

- Add user accounts (Flask-Login) so each person has a private library
- Switch to MySQL: install `mysql-connector-python`, change `get_db()` in
  `database.py` to `mysql.connector.connect(...)`, change `?` to `%s` in
  `models.py`, and in `schema.sql` use `INT AUTO_INCREMENT PRIMARY KEY` and
  `DEFAULT CURRENT_TIMESTAMP` instead of the SQLite versions
- Add more languages in `config.py` and more templates in `seed_data.py`
- Export the whole library as a ZIP
