# depconfuse

Find private package names that someone else could publish, or already has, on a public registry.

**Why:** If your build can fetch a private name from a public registry, a stranger can run code in it.

## Install

```sh
pip install git+https://github.com/Arax7X/depconfuse
```

## Use

```sh
depconfuse requirements.txt --internal 'acme-*'
depconfuse package.json --internal '@acme/*'
```

## What it does

Reads `requirements*.txt` (following `-r`), `pyproject.toml`, `package.json`, `package-lock.json` and `yarn.lock`. Keep your private names in a file and pass it with `--internal-file`, as in `depconfuse pyproject.toml --internal-file private.txt`. It asks PyPI or npm whether each private name exists, and warns about `--extra-index-url`. The names you mark as private are sent to those registries.

## Licence

MIT
