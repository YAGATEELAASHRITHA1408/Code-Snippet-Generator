"""The snippet generation engine.

Templates use Jinja syntax:

    {{ name }}                      insert a value
    {{ name|pascal }}               insert it converted to PascalCase
    {% for f in fields|csv %} ... {% endfor %}   repeat for each comma-separated value

Templates run inside Jinja's *sandbox*, so a custom template written by a user
cannot reach Python internals or the file system.
"""
import re

from jinja2 import TemplateError, TemplateSyntaxError, meta
from jinja2.sandbox import SandboxedEnvironment

MAX_VALUE_LENGTH = 500
MAX_BODY_LENGTH = 20_000


class GenerationError(Exception):
    """Raised when a template can't be read or filled in."""


# ---------------------------------------------------------------- name helpers

def _words(text):
    """'getUserName', 'get user-name', 'GET_USER_NAME' -> ['get', 'user', 'name']"""
    text = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", str(text))
    return [w.lower() for w in re.split(r"[^A-Za-z0-9]+", text) if w]


def to_snake(text):
    return "_".join(_words(text))


def to_kebab(text):
    return "-".join(_words(text))


def to_pascal(text):
    return "".join(w.capitalize() for w in _words(text))


def to_camel(text):
    pascal = to_pascal(text)
    return pascal[:1].lower() + pascal[1:]


def split_csv(text):
    """'a, b ,c' -> ['a', 'b', 'c']"""
    return [part.strip() for part in str(text).split(",") if part.strip()]


def typed_pairs(text, default_type="String"):
    """'name:String, age:int, email' -> [('name','String'), ('age','int'), ('email', default_type)]"""
    pairs = []
    for item in split_csv(text):
        name, _, type_ = item.partition(":")
        pairs.append((name.strip(), type_.strip() or default_type))
    return pairs


def arg_name(text):
    """'tax_rate=0.18' or 'items: list' -> 'tax_rate' / 'items'"""
    return re.split(r"[:=]", str(text), maxsplit=1)[0].strip()


_env = SandboxedEnvironment(trim_blocks=True, lstrip_blocks=True, autoescape=False)
_env.filters.update(
    snake=to_snake,
    kebab=to_kebab,
    pascal=to_pascal,
    camel=to_camel,
    csv=split_csv,
    typed=typed_pairs,
    argname=arg_name,
)

# Shown on the "New template" page.
FILTER_HELP = [
    ("pascal", "{{ name|pascal }}", "user name → UserName"),
    ("camel", "{{ name|camel }}", "user name → userName"),
    ("snake", "{{ name|snake }}", "UserName → user_name"),
    ("kebab", "{{ name|kebab }}", "User Name → user-name"),
    ("upper", "{{ name|upper }}", "get → GET"),
    ("csv", "{% for x in items|csv %}", "loop over 'a, b, c'"),
    ("typed", "{% for n, t in fields|typed('String') %}", "loop over 'name:String, age:int'"),
    ("argname", "{{ p|argname }}", "tax_rate=0.18 → tax_rate"),
]


# ---------------------------------------------------------------- public API

def _syntax_message(err):
    return f"Template problem on line {err.lineno}: {err.message}"


def detect_params(body):
    """Return the blank names used in a template, in the order they first appear."""
    try:
        tree = _env.parse(body)
    except TemplateSyntaxError as err:
        raise GenerationError(_syntax_message(err)) from err
    names = meta.find_undeclared_variables(tree)

    def first_position(name):
        match = re.search(rf"\b{re.escape(name)}\b", body)
        return match.start() if match else len(body)

    return sorted(names, key=first_position)


def build_params(body, defaults):
    """Describe each blank for the form: name, label and default value."""
    detected = detect_params(body)
    ordered = [n for n in defaults if n in detected] + [n for n in detected if n not in defaults]
    return [
        {
            "name": name,
            "label": name.replace("_", " ").capitalize(),
            "default": str(defaults.get(name, "")),
        }
        for name in ordered
    ]


def render_snippet(body, values):
    """Fill the template's blanks with the given values and return the code."""
    if len(body) > MAX_BODY_LENGTH:
        raise GenerationError("Templates can be at most 20,000 characters long.")
    clean = {key: str(value)[:MAX_VALUE_LENGTH] for key, value in values.items()}
    try:
        code = _env.from_string(body).render(clean)
    except TemplateSyntaxError as err:
        raise GenerationError(_syntax_message(err)) from err
    except TemplateError as err:
        raise GenerationError(f"Template problem: {err}") from err
    except Exception as err:  # e.g. calling a method on the wrong type in a custom template
        raise GenerationError(f"Template problem: {err}") from err
    return code.rstrip() + "\n"


def parse_defaults(text):
    """Read 'name = value' lines from the New template form into a dict."""
    defaults = {}
    for number, line in enumerate(text.splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        name, sep, value = line.partition("=")
        name = name.strip()
        if not sep or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name):
            raise GenerationError(
                f"Default values, line {number}: write it as name = value, "
                "where name uses only letters, digits and underscores."
            )
        defaults[name] = value.strip()
    return defaults
