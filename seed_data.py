"""Built-in templates, inserted into the database on first run.

Each template has blanks written as {{ name }}. The "defaults" dict sets the
order of the form fields and their starting values.
"""

BUILTIN_TEMPLATES = [
    # ------------------------------------------------------------ Python
    {
        "name": "Function with docstring",
        "language": "python",
        "category": "Functions",
        "description": "A function stub with a Google-style docstring for each argument.",
        "defaults": {
            "function_name": "calculate_total",
            "parameters": "items, tax_rate=0.18",
            "description": "Return the total price of all items including tax.",
        },
        "body": r'''
def {{ function_name|snake }}({{ parameters }}):
    """{{ description }}
{% if parameters|csv %}

    Args:
{% for p in parameters|csv %}
        {{ p|argname }}: Describe {{ p|argname }}.
{% endfor %}
{% endif %}

    Returns:
        The result of {{ function_name|snake }}.
    """
    # TODO: implement {{ function_name|snake }}
    result = None
    return result
''',
    },
    {
        "name": "Class with constructor",
        "language": "python",
        "category": "OOP",
        "description": "A class with __init__, __repr__ and to_dict built from a list of attributes.",
        "defaults": {
            "class_name": "Student",
            "attributes": "name, age, grade",
            "description": "Represents a student enrolled in a course.",
        },
        "body": r'''
class {{ class_name|pascal }}:
    """{{ description }}"""

    def __init__(self{% for a in attributes|csv %}, {{ a|snake }}{% endfor %}):
{% for a in attributes|csv %}
        self.{{ a|snake }} = {{ a|snake }}
{% else %}
        pass
{% endfor %}

    def __repr__(self):
        return f"{{ class_name|pascal }}({% for a in attributes|csv %}{{ a|snake }}={self.{{ a|snake }}!r}{% if not loop.last %}, {% endif %}{% endfor %})"

    def to_dict(self):
        return {
{% for a in attributes|csv %}
            "{{ a|snake }}": self.{{ a|snake }},
{% endfor %}
        }
''',
    },
    {
        "name": "Read and write a text file",
        "language": "python",
        "category": "File I/O",
        "description": "Two helpers that read a file into a list of lines and write lines back.",
        "defaults": {"name": "notes", "file_path": "notes.txt", "encoding": "utf-8"},
        "body": r'''
from pathlib import Path


def read_{{ name|snake }}(path="{{ file_path }}"):
    """Read {{ file_path }} and return its lines."""
    file = Path(path)
    if not file.exists():
        raise FileNotFoundError(f"{file} does not exist")
    with file.open("r", encoding="{{ encoding }}") as f:
        return [line.rstrip("\n") for line in f]


def write_{{ name|snake }}(lines, path="{{ file_path }}"):
    """Write a list of lines to {{ file_path }}, replacing its contents."""
    with open(path, "w", encoding="{{ encoding }}") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    write_{{ name|snake }}(["first line", "second line"])
    for line in read_{{ name|snake }}():
        print(line)
''',
    },
    {
        "name": "HTTP GET request",
        "language": "python",
        "category": "Networking",
        "description": "Call a JSON API with the requests library, with a timeout and error handling.",
        "defaults": {
            "resource": "posts",
            "url": "https://jsonplaceholder.typicode.com/posts",
            "timeout": "10",
        },
        "body": r'''
import requests

BASE_URL = "{{ url }}"


def fetch_{{ resource|snake }}(params=None, timeout={{ timeout }}):
    """GET BASE_URL and return the decoded JSON, or None if the request fails."""
    try:
        response = requests.get(BASE_URL, params=params, timeout=timeout)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.HTTPError as err:
        print(f"Server returned an error: {err}")
    except requests.exceptions.RequestException as err:
        print(f"Request failed: {err}")
    return None


if __name__ == "__main__":
    data = fetch_{{ resource|snake }}()
    print(data)
''',
    },
    {
        "name": "Flask API route",
        "language": "python",
        "category": "Web",
        "description": "A minimal Flask app with one route that lists items on GET and adds one on POST.",
        "defaults": {"endpoint": "users", "port": "5000"},
        "body": r'''
from flask import Flask, jsonify, request

app = Flask(__name__)
{{ endpoint|snake }} = []


@app.route("/{{ endpoint|kebab }}", methods=["GET", "POST"])
def handle_{{ endpoint|snake }}():
    if request.method == "POST":
        item = request.get_json(silent=True) or {}
        {{ endpoint|snake }}.append(item)
        return jsonify({"message": "Created", "item": item}), 201
    return jsonify({"{{ endpoint|snake }}": {{ endpoint|snake }}, "count": len({{ endpoint|snake }})})


if __name__ == "__main__":
    app.run(debug=True, port={{ port }})
''',
    },
    # ------------------------------------------------------------ JavaScript
    {
        "name": "Function with JSDoc",
        "language": "javascript",
        "category": "Functions",
        "description": "A function stub with a JSDoc comment for each parameter.",
        "defaults": {
            "function_name": "calculate total",
            "parameters": "items, taxRate = 0.18",
            "description": "Calculate the total price including tax.",
        },
        "body": r'''
/**
 * {{ description }}
{% for p in parameters|csv %}
 * @param {*} {{ p|argname }}
{% endfor %}
 * @returns {*}
 */
function {{ function_name|camel }}({{ parameters }}) {
  // TODO: implement {{ function_name|camel }}
  return null;
}
''',
    },
    {
        "name": "Fetch API call",
        "language": "javascript",
        "category": "Networking",
        "description": "An async function that calls an API with fetch and handles errors.",
        "defaults": {
            "function_name": "load users",
            "url": "https://jsonplaceholder.typicode.com/users",
            "method": "get",
        },
        "body": r'''
async function {{ function_name|camel }}() {
  const url = "{{ url }}";

  try {
    const response = await fetch(url, {
      method: "{{ method|upper }}",
      headers: { "Content-Type": "application/json" },
    });

    if (!response.ok) {
      throw new Error(`Request failed with status ${response.status}`);
    }

    const data = await response.json();
    console.log(data);
    return data;
  } catch (error) {
    console.error("{{ function_name|camel }} failed:", error);
    return null;
  }
}

{{ function_name|camel }}();
''',
    },
    {
        "name": "DOM event listener",
        "language": "javascript",
        "category": "DOM",
        "description": "Wait for the page to load, find an element and react to an event on it.",
        "defaults": {"selector": "#submit-btn", "event": "click"},
        "body": r'''
document.addEventListener("DOMContentLoaded", () => {
  const element = document.querySelector("{{ selector }}");

  if (!element) {
    console.warn("No element matches {{ selector }}");
    return;
  }

  element.addEventListener("{{ event }}", (event) => {
    event.preventDefault();
    console.log("{{ event }} on", event.target);
    // TODO: handle the {{ event }} event
  });
});
''',
    },
    # ------------------------------------------------------------ Java
    {
        "name": "Class with getters and setters",
        "language": "java",
        "category": "OOP",
        "description": "A Java bean: private fields, constructors, getters, setters and toString.",
        "defaults": {"class_name": "Student", "fields": "name:String, age:int, email:String"},
        "body": r'''
public class {{ class_name|pascal }} {

{% for name, type in fields|typed('String') %}
    private {{ type }} {{ name|camel }};
{% endfor %}

    public {{ class_name|pascal }}() {
    }
{% if fields|typed %}

    public {{ class_name|pascal }}({% for name, type in fields|typed('String') %}{{ type }} {{ name|camel }}{% if not loop.last %}, {% endif %}{% endfor %}) {
{% for name, type in fields|typed('String') %}
        this.{{ name|camel }} = {{ name|camel }};
{% endfor %}
    }
{% endif %}
{% for name, type in fields|typed('String') %}

    public {{ type }} get{{ name|pascal }}() {
        return {{ name|camel }};
    }

    public void set{{ name|pascal }}({{ type }} {{ name|camel }}) {
        this.{{ name|camel }} = {{ name|camel }};
    }
{% endfor %}

    @Override
    public String toString() {
        return "{{ class_name|pascal }}{" +
{% for name, type in fields|typed('String') %}
                "{% if not loop.first %}, {% endif %}{{ name|camel }}=" + {{ name|camel }} +
{% endfor %}
                "}";
    }
}
''',
    },
    {
        "name": "Main program with input",
        "language": "java",
        "category": "Basics",
        "description": "Reads a number with Scanner and sums the numbers from 1 to it in a loop.",
        "defaults": {"class_name": "SumCalculator", "prompt": "How many numbers should I add?"},
        "body": r'''
import java.util.Scanner;

public class {{ class_name|pascal }} {

    public static void main(String[] args) {
        Scanner scanner = new Scanner(System.in);

        System.out.print("{{ prompt }} ");
        int count = scanner.nextInt();

        int sum = 0;
        for (int i = 1; i <= count; i++) {
            sum += i;
        }

        System.out.println("Sum of 1 to " + count + " is " + sum);
        scanner.close();
    }
}
''',
    },
    # ------------------------------------------------------------ C
    {
        "name": "Array sum and average",
        "language": "c",
        "category": "Basics",
        "description": "Reads N integers into an array and prints their sum and average.",
        "defaults": {"size": "5"},
        "body": r'''
#include <stdio.h>

#define SIZE {{ size }}

int main(void) {
    int numbers[SIZE];
    int sum = 0;

    printf("Enter %d numbers:\n", SIZE);
    for (int i = 0; i < SIZE; i++) {
        scanf("%d", &numbers[i]);
        sum += numbers[i];
    }

    printf("Sum = %d\n", sum);
    printf("Average = %.2f\n", (float) sum / SIZE);
    return 0;
}
''',
    },
    # ------------------------------------------------------------ SQL
    {
        "name": "Create table",
        "language": "sql",
        "category": "Schema",
        "description": "CREATE TABLE with an id and timestamp. Set dialect to sqlite, mysql or postgres.",
        "defaults": {
            "table_name": "students",
            "columns": "name:VARCHAR(100), email:VARCHAR(255), age:INTEGER",
            "dialect": "sqlite",
        },
        "body": r'''
CREATE TABLE IF NOT EXISTS {{ table_name|snake }} (
{% if dialect|lower == "mysql" %}
    id INT AUTO_INCREMENT PRIMARY KEY,
{% elif dialect|lower in ["postgres", "postgresql"] %}
    id SERIAL PRIMARY KEY,
{% else %}
    id INTEGER PRIMARY KEY AUTOINCREMENT,
{% endif %}
{% for name, type in columns|typed('TEXT') %}
    {{ name|snake }} {{ type|upper }},
{% endfor %}
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
''',
    },
    {
        "name": "Select with filter",
        "language": "sql",
        "category": "Queries",
        "description": "SELECT with WHERE, ORDER BY and LIMIT.",
        "defaults": {
            "columns": "id, name, email",
            "table_name": "students",
            "condition": "age >= 18",
            "order_by": "name",
            "direction": "asc",
            "limit": "10",
        },
        "body": r'''
SELECT {{ columns }}
FROM {{ table_name|snake }}
WHERE {{ condition }}
ORDER BY {{ order_by }} {{ direction|upper }}
LIMIT {{ limit }};
''',
    },
    {
        "name": "Insert row",
        "language": "sql",
        "category": "Queries",
        "description": "A parameterised INSERT that is safe from SQL injection.",
        "defaults": {"table_name": "students", "columns": "name, email, age"},
        "body": r'''
-- Insert one row into {{ table_name|snake }}.
-- Pass the values separately, e.g. cursor.execute(sql, ({% for c in columns|csv %}{{ c|snake }}{% if not loop.last %}, {% endif %}{% endfor %}))
INSERT INTO {{ table_name|snake }} ({% for c in columns|csv %}{{ c|snake }}{% if not loop.last %}, {% endif %}{% endfor %})
VALUES ({% for c in columns|csv %}?{% if not loop.last %}, {% endif %}{% endfor %});
''',
    },
    # ------------------------------------------------------------ HTML
    {
        "name": "Page boilerplate",
        "language": "html",
        "category": "Layout",
        "description": "A complete HTML5 page with header, main, footer, stylesheet and script.",
        "defaults": {
            "title": "My Portfolio",
            "intro": "Welcome to my website.",
            "author": "Your Name",
            "year": "2026",
            "lang": "en",
            "stylesheet": "style.css",
            "script": "script.js",
        },
        "body": r'''
<!DOCTYPE html>
<html lang="{{ lang }}">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }}</title>
    <link rel="stylesheet" href="{{ stylesheet }}">
</head>
<body>
    <header>
        <h1>{{ title }}</h1>
    </header>

    <main>
        <p>{{ intro }}</p>
    </main>

    <footer>
        <p>&copy; {{ year }} {{ author }}</p>
    </footer>

    <script src="{{ script }}"></script>
</body>
</html>
''',
    },
    # ------------------------------------------------------------ CSS
    {
        "name": "Button style",
        "language": "css",
        "category": "Components",
        "description": "A button class with hover, focus and disabled states.",
        "defaults": {"class_name": "primary button", "color": "#2F5BEA", "radius": "8px"},
        "body": r'''
.{{ class_name|kebab }} {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    padding: 0.75rem 1.5rem;
    background-color: {{ color }};
    color: #ffffff;
    border: none;
    border-radius: {{ radius }};
    font-weight: 600;
    cursor: pointer;
    transition: transform 0.15s ease, box-shadow 0.15s ease;
}

.{{ class_name|kebab }}:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 16px rgba(0, 0, 0, 0.15);
}

.{{ class_name|kebab }}:focus-visible {
    outline: 3px solid {{ color }};
    outline-offset: 3px;
}

.{{ class_name|kebab }}:disabled {
    opacity: 0.5;
    cursor: not-allowed;
    transform: none;
}
''',
    },
]
