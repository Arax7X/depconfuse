import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import depconfuse


class InternalFileTest(unittest.TestCase):
    def test_names_come_from_the_file(self):
        with tempfile.TemporaryDirectory() as folder:
            names, manifest = Path(folder) / "private.txt", Path(folder) / "requirements.txt"
            names.write_text("# ours\nacme-*\n", encoding="utf-8")
            manifest.write_text("acme-core\n", encoding="utf-8")
            seen = []
            with mock.patch.object(depconfuse, "check", lambda path, internal: seen.append(internal) or []), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(depconfuse.main([str(manifest), "--internal-file", str(names)]), 0)
        self.assertEqual(seen, [["acme-*"]])

    def test_no_names_at_all_is_an_error(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            depconfuse.main(["requirements.txt"])

if __name__ == "__main__":
    unittest.main()
