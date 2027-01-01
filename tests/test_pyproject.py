import tempfile
import unittest
from pathlib import Path

import depconfuse


TEXT = """
[build-system]
requires = ["setuptools", "acme-build"]
[project]
dependencies = ["requests>=2", "acme-core>=1; python_version > '3'", "acme-direct @ https://x.example/a.whl"]
[project.optional-dependencies]
extra = ["acme-extra"]
[dependency-groups]
dev = ["acme-dev", {include-group = "other"}]
[tool.poetry.dependencies]
python = "^3.11"
acme-poetry = "^1"
acme-local = {path = "../local"}
"""


class PyprojectTest(unittest.TestCase):
    def test_every_table_is_read(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "pyproject.toml"
            path.write_text(TEXT, encoding="utf-8")
            found = depconfuse.check(path, ["acme-*"], lambda eco, name: False)
        self.assertEqual(sorted(p for _, p, _ in found),
                         ["acme-build", "acme-core", "acme-dev", "acme-extra", "acme-poetry"])

if __name__ == "__main__":
    unittest.main()
