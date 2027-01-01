import tempfile
import unittest
from pathlib import Path

import depconfuse


def run(filename, text, public=()):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / filename
        path.write_text(text, encoding="utf-8")
        return depconfuse.check(path, ["acme-*", "@acme/*"], lambda eco, name: name in public)


class DepconfuseTest(unittest.TestCase):
    def test_public_copy(self):
        found = run("requirements.txt", "requests>=2\nAcme_Billing==1.0\n", public={"acme-billing"})
        self.assertEqual([(s, p) for s, p, _ in found], [("high", "Acme_Billing")])

    def test_unclaimed(self):
        self.assertEqual(run("requirements.txt", "acme-core\n")[0][0], "medium")

    def test_extra_index(self):
        found = run("requirements.txt", "--extra-index-url https://pkgs.example/simple\nrequests\n")
        self.assertEqual(found[0][1], "--extra-index-url")

    def test_package_json(self):
        text = '{"dependencies": {"@acme/ui": "^1", "acme-local": "file:../x", "react": "18"}}'
        self.assertEqual([(s, p) for s, p, _ in run("package.json", text)], [("low", "@acme/ui")])

    def test_lock_file(self):
        text = '{"packages": {"": {}, "node_modules/react": {}, "node_modules/a/node_modules/acme-log": {}}}'
        self.assertEqual([p for _, p, _ in run("package-lock.json", text)], ["acme-log"])


class OddFileTest(unittest.TestCase):
    def test_wrong_shapes_are_handled(self):
        for name in ("package.json", "package-lock.json"):
            with self.assertRaises(ValueError):
                run(name, "null")
        self.assertEqual(run("package.json", '{"dependencies": "x"}'), [])
        self.assertEqual(run("package-lock.json", '{"packages": {"node_modules/acme-a": 0}}')[0][1], "acme-a")


class OldLockFileTest(unittest.TestCase):
    def test_an_npm_6_lock_file_is_read_with_its_nested_packages(self):
        lock = ('{"lockfileVersion": 1, "dependencies": {"left": {"version": "1.0.0",'
                ' "dependencies": {"acme-deep": {"version": "2.0.0"}}},'
                ' "acme-local": {"version": "file:../local"}}}')
        self.assertEqual([p for _, p, _ in run("package-lock.json", lock)], ["acme-deep"])


if __name__ == "__main__":
    unittest.main()
