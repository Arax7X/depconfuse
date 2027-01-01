import tempfile
import unittest
from pathlib import Path

import depconfuse


class IncludedFileTest(unittest.TestCase):
    def test_packages_in_included_files_are_checked(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "base.txt").write_text(
                "--extra-index-url https://pkgs.example/simple\nacme-core\n-r requirements.txt\n", encoding="utf-8")
            top = Path(folder) / "requirements.txt"
            top.write_text("-r base.txt  # shared\nrequests\n", encoding="utf-8")
            found = depconfuse.check(top, ["acme-*"], lambda eco, name: False)
        self.assertEqual([p for _, p, _ in found], ["--extra-index-url", "acme-core"])

if __name__ == "__main__":
    unittest.main()
