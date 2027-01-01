import unittest

import depconfuse


LOCK = """# yarn lockfile v1

"@acme/ui@^1.0.0", "@acme/ui@^1.2.0":
  version "1.2.0"

acme-core@npm:^2.0.0:
  version: 2.0.1

"old-name@npm:acme-real@^1":
  version: 1.0.0

"acme-app@workspace:.":
  version: 0.0.0

__metadata:
  version: 8
"""


class YarnLockTest(unittest.TestCase):
    def test_registry_packages_are_read(self):
        self.assertEqual(depconfuse.read_yarn_lock(LOCK), ["@acme/ui", "acme-core", "acme-real"])

if __name__ == "__main__":
    unittest.main()
