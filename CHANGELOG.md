# Changelog

## Unreleased

- A file nested too deeply to read is reported instead of crashing.
- `--internal-file` keeps the list of private names in one place.
- Reads `yarn.lock`.
- Reads `pyproject.toml`, including optional dependencies, dependency groups and Poetry tables.
- Files pulled in with `-r` are now checked too; their packages were skipped before.
- Lock files from npm 6 and older are read; before, they reported nothing.
- A package file with an unexpected shape gives an error message instead of a crash.
- Redirected output on Windows no longer crashes on names with letters outside its codepage.
- Cutting the output short, as with `| head`, no longer ends in an error.
- Reads package-lock.json, including nested packages.
## 0.1.0

- First version.
