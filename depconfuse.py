#!/usr/bin/env python3
"""Find private package names that someone else could publish, or already has, on a public registry."""
import argparse
import fnmatch
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

__version__ = "0.1.0"
URLS = {"pypi": "https://pypi.org/pypi/{}/json", "npm": "https://registry.npmjs.org/{}"}


def exists(ecosystem, name):
    url = URLS[ecosystem].format(urllib.parse.quote(name, safe="@"))
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=15):
            return True
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return False
        raise


def normal(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def read_requirements(text):
    """Package names, and whether an extra index is configured."""
    names, extra = [], False
    for line in text.splitlines():
        line = line.split(" #")[0].strip()
        if line.startswith("--extra-index-url"):
            extra = True
        if not line or line.startswith(("#", "-")) or "://" in line:
            continue
        match = re.match(r"[A-Za-z0-9][A-Za-z0-9._-]*", line)
        if match:
            names.append(match.group())
    return names, extra


def read_requirement_files(path, seen=None):
    """Like read_requirements, following the files that -r pulls in."""
    seen = set() if seen is None else seen
    seen.add(path.resolve())
    text = path.read_text(encoding="utf-8-sig")
    names, extra = read_requirements(text)
    for line in text.splitlines():
        match = re.match(r"\s*(?:-r\s*|--requirement(?:\s+|=))([^\s#]+)", line)
        if not match or "://" in match[1]:
            continue
        inner = path.parent / match[1]
        if inner.resolve() not in seen:
            more, also = read_requirement_files(inner, seen)
            names += more
            extra = extra or also
    return names, extra


def json_object(text):
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("not a package file: the top level is not a JSON object")
    return data


def as_dict(value):
    return value if isinstance(value, dict) else {}


def read_package_json(text):
    data = json_object(text)
    names = []
    for field in ("dependencies", "devDependencies", "optionalDependencies"):
        for name, version in as_dict(data.get(field)).items():
            # Local, git and URL dependencies are never fetched by name.
            if not re.match(r"(file:|link:|workspace:|git|https?:)", str(version)):
                names.append(name)
    return names


def read_package_lock(text):
    """Every installed package, including the ones your dependencies pull in."""
    data = json_object(text)
    names = set()
    for key, entry in as_dict(data.get("packages")).items():
        entry = as_dict(entry)
        if "node_modules/" in key and not entry.get("link"):
            names.add(entry.get("name") or key.rsplit("node_modules/", 1)[1])
    # Lock files written by npm 6 and older have a tree of "dependencies" instead.
    if "packages" not in data:
        waiting = [as_dict(data.get("dependencies"))]
        while waiting:
            for name, entry in waiting.pop().items():
                entry = as_dict(entry)
                if not re.match(r"(file:|link:|git|https?:)", str(entry.get("version", ""))):
                    names.add(name)
                waiting.append(as_dict(entry.get("dependencies")))
    return sorted(names)


def read_yarn_lock(text):
    """Package names in a yarn.lock, from Yarn 1 or later."""
    names = {}
    for line in text.splitlines():
        if not line or line[0] in " #" or not line.endswith(":") or line.startswith("__metadata"):
            continue
        spec = line[:-1].split(",")[0].strip().strip('"')
        at = spec.find("@", 1)
        if at < 1:
            continue
        name, version = spec[:at], spec[at + 1:]
        if version.startswith("npm:"):
            # "alias@npm:real@1" installs the package called "real".
            real = version[4:]
            cut = real.find("@", 1)
            name = real[:cut] if cut > 0 else name
        elif re.match(r"(file:|link:|workspace:|portal:|patch:|git|https?:)", version):
            continue
        names[name] = None
    return list(names)


def read_pyproject(text):
    """Every package a pyproject.toml asks for, whether it uses the standard tables or Poetry's."""
    try:
        import tomllib
    except ImportError:  # Python 3.10
        import tomli as tomllib
    data = tomllib.loads(text)
    project = as_dict(data.get("project"))
    lists = [project.get("dependencies"), as_dict(data.get("build-system")).get("requires"),
             *as_dict(project.get("optional-dependencies")).values(), *as_dict(data.get("dependency-groups")).values()]
    lines = [item for group in lists if isinstance(group, list) for item in group if isinstance(item, str)]
    names = read_requirements("\n".join(lines))[0]
    poetry = as_dict(as_dict(data.get("tool")).get("poetry"))
    tables = [poetry.get("dependencies"), *(as_dict(g).get("dependencies") for g in as_dict(poetry.get("group")).values())]
    for table in tables:
        for name, spec in as_dict(table).items():
            # Path, git and URL dependencies are never fetched by name.
            if name != "python" and not as_dict(spec).keys() & {"path", "git", "url"}:
                names.append(name)
    return list(dict.fromkeys(names))


def check(path, internal, lookup=exists):
    """Return (severity, package, problem) for one manifest."""
    text = path.read_text(encoding="utf-8")
    npm = path.name.endswith(".json") or path.name == "yarn.lock"
    if path.name == "package-lock.json":
        names, extra = read_package_lock(text), False
    elif path.name == "yarn.lock":
        names, extra = read_yarn_lock(text), False
    elif path.name == "pyproject.toml":
        names, extra = read_pyproject(text), False
    elif npm:
        names, extra = read_package_json(text), False
    else:
        names, extra = read_requirement_files(path)
    ecosystem = "npm" if npm else "pypi"
    found = []
    if extra:
        found.append(("high", "--extra-index-url",
                      "pip picks the highest version from any index, so a public copy can win; use one --index-url"))
    for name in names:
        plain = name if npm else normal(name)
        if not any(fnmatch.fnmatch(plain.lower(), p.lower() if npm else normal(p)) for p in internal):
            continue
        if lookup(ecosystem, plain):
            found.append(("high", name, f"also exists on the public {ecosystem} registry; check who owns it"))
        else:
            # A scope belongs to one account, so nobody else can publish under one you own.
            severity = "low" if npm and name.startswith("@") else "medium"
            advice = "check that your organisation owns the scope" if severity == "low" else "reserve the name"
            found.append((severity, name, f"not on the public {ecosystem} registry; {advice}"))
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(prog="depconfuse", description=__doc__)
    parser.add_argument("manifests", nargs="+", help="requirements*.txt, pyproject.toml, package.json, package-lock.json or yarn.lock files")
    parser.add_argument("--internal", action="append", default=[],
                        help="name or pattern of your private packages, such as 'acme-*' (repeatable)")
    parser.add_argument("--internal-file", help="file with one private name or pattern per line, # for comments")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    internal = list(args.internal)
    if args.internal_file:
        try:
            lines = Path(args.internal_file).read_text(encoding="utf-8-sig").splitlines()
        except (OSError, UnicodeDecodeError) as error:
            parser.error(str(error))
        internal += [p for p in (line.split("#")[0].strip() for line in lines) if p]
    if not internal:
        # With no names there is nothing to compare, and "0 findings" would mislead.
        parser.error("give --internal or --internal-file")
    results = []
    try:
        for name in args.manifests:
            results += [{"file": name, "severity": s, "package": p, "problem": m}
                        for s, p, m in check(Path(name), internal)]
    except (OSError, ValueError, RecursionError) as error:
        print(f"depconfuse: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            print(f"[{r['severity']}] {r['file']}: {r['package']} {r['problem']}")
        print(f"{len(results)} finding(s)")
    return 1 if any(r["severity"] == "high" for r in results) else 0


def run():
    """main(), but quiet when the reader of a pipe stops early, as `head` does."""
    # Redirected output on Windows cannot hold every letter that a name can.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    try:
        code = main()
        sys.stdout.flush()
        return code
    except BrokenPipeError:
        # Send what is still buffered nowhere, so that exiting stays quiet too.
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 141


if __name__ == "__main__":
    raise SystemExit(run())
