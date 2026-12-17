"""Quick checks for SnipForge. Run with:  python -m unittest -v test_app

Uses a temporary database, so your real instance/snipforge.db is not touched.
"""
import os
import tempfile
import unittest

_tmp = tempfile.TemporaryDirectory()
os.environ["SNIPFORGE_DB"] = os.path.join(_tmp.name, "test.db")

from app import app  # noqa: E402  (import after setting the test database)
from generator import GenerationError, render_snippet  # noqa: E402


class GeneratorTests(unittest.TestCase):
    def test_name_filters(self):
        code = render_snippet("{{ n|pascal }} {{ n|camel }} {{ n|snake }} {{ n|kebab }}", {"n": "user name"})
        self.assertEqual(code.strip(), "UserName userName user_name user-name")

    def test_loop_over_csv(self):
        code = render_snippet("{% for x in items|csv %}[{{ x }}]{% endfor %}", {"items": "a, b ,c"})
        self.assertEqual(code.strip(), "[a][b][c]")

    def test_sandbox_blocks_python_internals(self):
        with self.assertRaises(GenerationError):
            render_snippet("{{ ''.__class__.__mro__ }}", {})


class RouteTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_home_lists_templates(self):
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"template-row", page.data)

    def test_generate_and_save(self):
        result = self.client.post("/generate/2", data={"p_class_name": "car", "p_attributes": "make, model"})
        self.assertIn(b"class Car:", result.data)

        saved = self.client.post(
            "/snippets",
            data={"template_id": 2, "title": "Car class", "p_class_name": "car", "p_attributes": "make, model"},
            follow_redirects=True,
        )
        self.assertIn(b"Car class", saved.data)
        self.assertIn(b"self.model = model", saved.data)

    def test_api_generate(self):
        response = self.client.post("/api/generate", json={"template_id": 13, "values": {"table_name": "books"}})
        self.assertEqual(response.status_code, 200)
        self.assertIn("FROM books", response.get_json()["code"])

    def test_custom_template_round_trip(self):
        response = self.client.post("/templates/new", data={
            "name": "Greeting", "language": "python", "body": 'print("Hello, {{ who }}!")',
            "defaults": "who = world", "action": "save",
        })
        self.assertEqual(response.status_code, 302)
        page = self.client.post(response.headers["Location"], data={"p_who": "Asha"})
        self.assertIn(b"Hello, Asha!", page.data)

    def test_missing_page_is_404(self):
        self.assertEqual(self.client.get("/snippets/99999").status_code, 404)


if __name__ == "__main__":
    unittest.main()
