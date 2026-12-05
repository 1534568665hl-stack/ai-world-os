import unittest

from backend.api import app


class ApiImportTest(unittest.TestCase):

    def test_fastapi_exposes_health_and_chat_routes(self):
        route_paths = {
            route.path
            for route in app.routes
            if hasattr(route, "path")
        }
        self.assertIn("/", route_paths)
        self.assertIn("/chat", route_paths)


if __name__ == "__main__":
    unittest.main()
