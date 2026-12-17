"""SnipForge: a code snippet generator built with Flask and SQLite.

Start it with:   python app.py
Then open:       http://127.0.0.1:5000
"""
import re
from datetime import datetime

from flask import (Flask, Response, abort, flash, jsonify, redirect,
                   render_template, request, url_for)
from markupsafe import Markup, escape

import database
import models
from config import LANGUAGES, Config
from generator import (FILTER_HELP, MAX_BODY_LENGTH, GenerationError,
                       build_params, parse_defaults, render_snippet, to_snake)

app = Flask(__name__)
app.config.from_object(Config)
database.init_app(app)           # connects SQLite, creates tables, seeds templates


# =================================================================== helpers

def language_info(key):
    return LANGUAGES.get(
        key, {"label": key.title(), "ext": "txt", "hljs": "plaintext", "color": "#7A7F87"}
    )


def suggest_filename(title, language, code):
    """Java files must be named after their public class; others use the title."""
    if language == "java":
        match = re.search(r"public\s+class\s+(\w+)", code)
        if match:
            return f"{match.group(1)}.java"
    base = to_snake(title)[:60] or "snippet"
    return f"{base}.{language_info(language)['ext']}"


def read_values(params, source):
    """Pull blank values out of a form or query string (fields are named p_<blank>)."""
    return {p["name"]: source.get("p_" + p["name"], p["default"]).strip() for p in params}


def default_title(template, values):
    first = next((v for v in values.values() if v), "")
    return f"{template['name']} ({first})" if first else template["name"]


def get_template_or_404(template_id):
    template = models.get_template(template_id)
    if template is None:
        abort(404)
    return template


def get_snippet_or_404(snippet_id):
    snippet = models.get_snippet(snippet_id)
    if snippet is None:
        abort(404)
    return snippet


@app.context_processor
def inject_globals():
    return {"LANGUAGES": LANGUAGES, "language_info": language_info}


@app.template_filter("pretty_date")
def pretty_date(value):
    try:
        dt = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return value
    return f"{dt.day} {dt:%b %Y}, " + dt.strftime("%I:%M %p").lstrip("0").lower()


_BLANK = re.compile(r"(\{\{.*?\}\}|\{%.*?%\})", re.S)


@app.template_filter("mark_blanks")
def mark_blanks(body):
    """Show a template's source with its {{ blanks }} highlighted."""
    parts = []
    for piece in _BLANK.split(body):
        if piece.startswith("{{"):
            parts.append(f'<mark class="blank">{escape(piece)}</mark>')
        elif piece.startswith("{%"):
            parts.append(f'<span class="logic">{escape(piece)}</span>')
        else:
            parts.append(str(escape(piece)))
    return Markup("".join(parts))


@app.template_filter("first_lines")
def first_lines(code, count=2):
    lines = [line for line in code.splitlines() if line.strip()]
    return "\n".join(lines[:count])


# =================================================================== pages

@app.route("/")
def index():
    language = request.args.get("lang") or None
    search = request.args.get("q", "").strip()
    templates = models.list_templates(language, search)
    groups = [
        {"key": key, "info": info, "templates": [t for t in templates if t["language"] == key]}
        for key, info in LANGUAGES.items()
    ]
    counts = models.template_counts_by_language()
    return render_template(
        "index.html",
        groups=[g for g in groups if g["templates"]],
        lang_counts=counts,
        total=sum(counts.values()),
        current_lang=language,
        q=search,
        stats=models.get_stats(),
    )


@app.route("/generate/<int:template_id>", methods=["GET", "POST"])
def generate(template_id):
    template = get_template_or_404(template_id)
    try:
        params = build_params(template["body"], template["defaults"])
    except GenerationError as err:
        params, error = [], str(err)
    else:
        error = None

    source = request.form if request.method == "POST" else request.args
    values = read_values(params, source)
    code = None

    if request.method == "POST" and not error:
        try:
            code = render_snippet(template["body"], values)
            models.increment_template_use(template_id)
        except GenerationError as err:
            error = str(err)

    title = default_title(template, values)
    return render_template(
        "generate.html",
        tpl=template,
        lang=language_info(template["language"]),
        params=params,
        values=values,
        code=code,
        error=error,
        title=title,
        filename=suggest_filename(title, template["language"], code or ""),
    )


@app.post("/snippets")
def save_snippet():
    template = get_template_or_404(request.form.get("template_id", type=int))
    params = build_params(template["body"], template["defaults"])
    values = read_values(params, request.form)
    title = request.form.get("title", "").strip()[:120] or template["name"]
    try:
        # Re-render on the server so what's saved always matches the template.
        code = render_snippet(template["body"], values)
    except GenerationError as err:
        flash(f"Couldn't save the snippet. {err}", "error")
        return redirect(url_for("generate", template_id=template["id"]))
    snippet_id = models.create_snippet(title, template["language"], code, values, template["id"])
    flash(f"Saved “{title}” to your library.", "success")
    return redirect(url_for("snippet_detail", snippet_id=snippet_id))


@app.route("/snippets")
def library():
    search = request.args.get("q", "").strip()
    language = request.args.get("lang") or None
    favorites = request.args.get("fav") == "1"
    snippets = models.list_snippets(search, language, favorites)
    return render_template(
        "library.html",
        snippets=snippets,
        q=search,
        current_lang=language,
        favorites=favorites,
        used_languages=models.snippet_languages(),
        stats=models.get_stats(),
        filtering=bool(search or language or favorites),
    )


@app.route("/snippets/<int:snippet_id>")
def snippet_detail(snippet_id):
    snippet = get_snippet_or_404(snippet_id)
    regenerate_url = None
    if snippet["template_id"]:
        regenerate_url = url_for(
            "generate",
            template_id=snippet["template_id"],
            **{f"p_{k}": v for k, v in snippet["params"].items()},
        )
    return render_template(
        "snippet.html",
        snippet=snippet,
        lang=language_info(snippet["language"]),
        filename=suggest_filename(snippet["title"], snippet["language"], snippet["code"]),
        regenerate_url=regenerate_url,
    )


@app.post("/snippets/<int:snippet_id>/favorite")
def toggle_favorite(snippet_id):
    get_snippet_or_404(snippet_id)
    models.toggle_favorite(snippet_id)
    next_url = request.form.get("next", "")
    if not next_url.startswith("/") or next_url.startswith("//"):   # only redirect within this site
        next_url = url_for("snippet_detail", snippet_id=snippet_id)
    return redirect(next_url)


@app.post("/snippets/<int:snippet_id>/delete")
def delete_snippet(snippet_id):
    snippet = get_snippet_or_404(snippet_id)
    models.delete_snippet(snippet_id)
    flash(f"Deleted “{snippet['title']}”.", "success")
    return redirect(url_for("library"))


@app.route("/snippets/<int:snippet_id>/download")
def download_snippet(snippet_id):
    snippet = get_snippet_or_404(snippet_id)
    filename = suggest_filename(snippet["title"], snippet["language"], snippet["code"])
    return Response(
        snippet["code"],
        mimetype="text/plain",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.route("/templates/new", methods=["GET", "POST"])
def new_template():
    form = {"name": "", "language": "python", "category": "", "description": "",
            "body": "", "defaults": ""}
    errors, preview, params = [], None, []

    if request.method == "POST":
        for key in form:
            form[key] = request.form.get(key, "").replace("\r\n", "\n")
        for key in ("name", "category", "description", "defaults"):
            form[key] = form[key].strip()
        form["body"] = form["body"].strip("\n").rstrip()   # keep leading indentation

        if not form["name"]:
            errors.append("Give the template a name.")
        if form["language"] not in LANGUAGES:
            errors.append("Choose a language from the list.")
        if not form["body"]:
            errors.append("Write the template code.")
        elif len(form["body"]) > MAX_BODY_LENGTH:
            errors.append("Templates can be at most 20,000 characters long.")

        defaults = {}
        try:
            defaults = parse_defaults(form["defaults"])
        except GenerationError as err:
            errors.append(str(err))

        if form["body"] and len(form["body"]) <= MAX_BODY_LENGTH:
            try:
                params = build_params(form["body"], defaults)
                preview = render_snippet(form["body"], {p["name"]: p["default"] for p in params})
            except GenerationError as err:
                errors.append(str(err))

        if not errors and request.form.get("action") == "save":
            template_id = models.create_template(
                form["name"][:80], form["language"], form["category"][:40] or "General",
                form["description"][:240], form["body"],
                {p["name"]: p["default"] for p in params},
            )
            flash(f"Created the “{form['name']}” template. Fill in the values to try it.", "success")
            return redirect(url_for("generate", template_id=template_id))

    return render_template(
        "template_form.html",
        form=form,
        errors=errors,
        preview=preview,
        params=params,
        filter_help=FILTER_HELP,
        categories=models.list_categories(),
        lang=language_info(form["language"]),
    )


@app.post("/templates/<int:template_id>/delete")
def delete_template(template_id):
    template = get_template_or_404(template_id)
    if template["is_builtin"]:
        flash("Built-in templates can't be deleted.", "error")
        return redirect(url_for("generate", template_id=template_id))
    models.delete_template(template_id)
    flash(f"Deleted the “{template['name']}” template. Snippets saved from it are still in your library.", "success")
    return redirect(url_for("index"))


# =================================================================== JSON API

@app.get("/api/templates")
def api_templates():
    language = request.args.get("lang") or None
    items = []
    for t in models.list_templates(language):
        params = build_params(t["body"], t["defaults"])
        items.append({
            "id": t["id"], "name": t["name"], "language": t["language"],
            "category": t["category"], "description": t["description"],
            "builtin": bool(t["is_builtin"]), "uses": t["use_count"],
            "params": {p["name"]: p["default"] for p in params},
        })
    return jsonify(items)


@app.post("/api/generate")
def api_generate():
    data = request.get_json(silent=True) or {}
    try:
        template = models.get_template(int(data.get("template_id")))
    except (TypeError, ValueError):
        template = None
    if template is None:
        return jsonify(error="No template with that template_id."), 404
    values = data.get("values") or {}
    if not isinstance(values, dict):
        return jsonify(error="values must be an object, e.g. {\"class_name\": \"Car\"}."), 400
    params = build_params(template["body"], template["defaults"])
    merged = {p["name"]: str(values.get(p["name"], p["default"])) for p in params}
    try:
        code = render_snippet(template["body"], merged)
    except GenerationError as err:
        return jsonify(error=str(err)), 422
    models.increment_template_use(template["id"])
    return jsonify(template_id=template["id"], language=template["language"], values=merged, code=code)


@app.get("/api/snippets")
def api_snippets():
    snippets = models.list_snippets(request.args.get("q"), request.args.get("lang"))
    return jsonify([
        {"id": s["id"], "title": s["title"], "language": s["language"], "code": s["code"],
         "params": s["params"], "favorite": bool(s["is_favorite"]), "created_at": s["created_at"]}
        for s in snippets
    ])


# =================================================================== errors

@app.errorhandler(404)
def not_found(_error):
    return render_template("404.html"), 404


if __name__ == "__main__":
    app.run(debug=True)
