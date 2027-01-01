import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import depconfuse


class DeepFileTest(unittest.TestCase):
    def test_a_file_nested_too_deeply_is_an_error(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "package.json"
            path.write_text("[" * 100000, encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(depconfuse.main([str(path), "--internal", "x"]), 2)

if __name__ == "__main__":
    unittest.main()
