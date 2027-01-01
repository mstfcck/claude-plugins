"""The tools this project needs on this computer, and which of them are missing (`wp tools`).

Every line has evidence: a file of the project, or a command in its profile. Nothing is installed here; the
lead shows the list to the user first (adapt playbook, Tools). The project's files are not trusted: tool names
come from this module, and a version is shown only when it looks like one.
"""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from . import gitfp, profile, shell

DEPTH = 2  # folders below the root, for a repository with several packages
FOLDERS = 400  # enough for a large monorepo, and quick on a slow disk
SKIP = {"node_modules", "vendor", "target", "build", "dist", "out", "venv", "env", "Pods", "fixtures", "testdata"}
LOCKS = {  # a lock file names the package manager
    "pnpm-lock.yaml": "pnpm", "yarn.lock": "yarn", "bun.lock": "bun", "bun.lockb": "bun", "package-lock.json": "npm",
    "uv.lock": "uv", "poetry.lock": "poetry", "Pipfile.lock": "pipenv"}
FILES = {  # file: the commands it needs
    "pyproject.toml": ["python3"], "requirements.txt": ["python3"], "Pipfile": ["python3"],
    "go.mod": ["go"], "Cargo.toml": ["cargo"], "Gemfile": ["ruby", "bundle"], "composer.json": ["php", "composer"],
    "mix.exs": ["mix"], "Package.swift": ["swift"], "global.json": ["dotnet"]}
WRAPPERS = {"pom.xml": ("mvnw", "mvn"), "build.gradle": ("gradlew", "gradle"), "build.gradle.kts": ("gradlew", "gradle")}
PINS = {".nvmrc": "node", ".node-version": "node", ".python-version": "python3", ".ruby-version": "ruby"}
WANTS = {  # file: (command, where the version stands in it)
    "pyproject.toml": ("python3", r'(?m)^requires-python\s*=\s*["\']([^"\']+)'),
    "go.mod": ("go", r"(?m)^go\s+(\S+)"),
    "Cargo.toml": ("cargo", r'(?m)^rust-version\s*=\s*["\']([^"\']+)')}
AT_LEAST = {"go.mod", "Cargo.toml"}  # there a bare number is the oldest version that works
VERSION = {"node": ["--version"], "python3": ["--version"], "ruby": ["--version"], "go": ["version"],
           "cargo": ["--version"]}
BUILTINS = {"cd", "export", "set", "source", ".", "test", "[", "true", "false", "echo", "eval", "exec", "if", "for"}


def _read(path):
    try:
        return path.read_text(encoding="utf-8", errors="replace")[:200_000]
    except OSError:
        return ""


def _folders(root):
    todo, seen = [(Path(root), 0)], 0
    while todo and seen < FOLDERS:
        folder, depth = todo.pop(0)
        seen += 1
        try:
            entries = sorted(os.scandir(folder), key=lambda e: e.name)
            names = {e.name for e in entries if e.is_file()}
            below = [e.name for e in entries if e.is_dir(follow_symlinks=False)]
        except OSError:
            continue
        yield folder, names
        if depth < DEPTH:
            todo += [(folder / n, depth + 1) for n in below if not n.startswith(".") and n not in SKIP]


def _numbers(text):
    found = re.search(r"\d+(?:\.\d+)*", text or "")
    return tuple(int(n) for n in found.group().split(".")) if found else ()


def fits(wanted, have, at_least=False):
    """True or False when `wanted` is one plain version or bound; None when a person has to compare."""
    m = re.fullmatch(r"\s*(>=|\^|~|v)?\s*(\d+(?:\.\d+)*)(?:\.[x*])?\s*", wanted)
    if not m or not have:
        return None
    want = _numbers(m.group(2))
    if at_least or m.group(1) == ">=":
        return have + (0,) * (len(want) - len(have)) >= want
    if m.group(1) in ("^", "~"):
        return have[0] == want[0] and have >= want if m.group(1) == "^" and want[0] else None
    return have[:len(want)] == want


def _version(name):
    try:  # not in the project folder: its settings could make a version manager download something
        run = subprocess.run([shutil.which(name), *VERSION[name]], cwd=Path.home().anchor or "/", timeout=15,
                             stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
    except (OSError, subprocess.TimeoutExpired):
        return None
    return _numbers(run.stdout + run.stderr) if run.returncode == 0 else None


def needs(project):
    """{command: {"why": [evidence], "wants": [(version, file, at_least)]}}, in the order found."""
    out = {}

    def need(name, why, wants=None, at_least=False):
        row = out.setdefault(name, {"why": [], "wants": []})
        if why not in row["why"]:
            row["why"].append(why)
        if wants and re.fullmatch(r"[\w.*^~<>=|, -]{1,40}", wants.strip()):
            row["wants"].append((wants.strip(), why, at_least))

    need("git", "Wolfpack")
    root_lock = None
    for folder, names in _folders(project.root):
        def at(name, folder=folder):
            return (folder / name).relative_to(project.root).as_posix()

        for name in FILES:
            if name in names:
                for tool in FILES[name]:
                    need(tool, at(name))
        for name, (tool, pattern) in WANTS.items():
            found = re.search(pattern, _read(folder / name)) if name in names else None
            if found:
                need(tool, at(name), found.group(1), name in AT_LEAST)
        for name, tool in PINS.items():
            if name in names:
                need(tool, at(name), (_read(folder / name).split() or [""])[0])
        locks = [(LOCKS[n], at(n)) for n in LOCKS if n in names]
        for tool, why in locks:
            need(tool, why)
        if "package.json" in names:
            try:
                package = json.loads(_read(folder / "package.json"))
            except ValueError:
                package = {}
            package = package if isinstance(package, dict) else {}
            engines = package.get("engines")
            manager = str(package.get("packageManager") or "").split("@")[0]
            js = [t for t, _ in locks if t in ("pnpm", "yarn", "bun", "npm")]
            if "bun" not in js:
                need("node", at("package.json"), str(engines.get("node") or "") if isinstance(engines, dict) else None)
            if manager in ("pnpm", "yarn", "bun", "npm"):
                need(manager, at("package.json"))
                js.append(manager)
            if folder == Path(project.root):
                root_lock = js
            if not js and not root_lock:  # a package in a workspace uses the root's package manager
                need("npm", at("package.json"))
        for name, (wrapper, tool) in WRAPPERS.items():
            if name in names:
                need("java", at(name))
                if not {wrapper} & names and not (Path(project.root) / wrapper).is_file():
                    need(tool, at(name))
        if "pubspec.yaml" in names:
            need("flutter" if re.search(r"sdk:\s*flutter", _read(folder / "pubspec.yaml")) else "dart", at("pubspec.yaml"))
        if any(n.endswith((".csproj", ".fsproj")) for n in names):
            need("dotnet", at(next(n for n in sorted(names) if n.endswith((".csproj", ".fsproj")))))
    for key, value in ((profile.read(project) or {}).get("commands") or {}).items():
        if not value or key in ("outside-sandbox", "never-commit"):
            continue
        for command in shell.parse(value.strip("`"))[0]:
            words = [w for w in command.argv if not re.match(r"\w+=", w)]
            if words and re.fullmatch(r"[\w.+-]+", words[0]) and words[0] not in BUILTINS:
                need(words[0], f"profile: {key}")
    return out


def report(project):
    """[(status, command, detail)]: `missing`, `compare` (a version a person has to judge) or `ok`."""
    rows = []
    for name, row in needs(project).items():
        why = ", ".join(row["why"][:3]) + (f" and {len(row['why']) - 3} more" if len(row["why"]) > 3 else "")
        if not (os.access(gitfp.GIT, os.X_OK) if name == "git" and os.path.isabs(gitfp.GIT) else shutil.which(name)):
            asks = "".join(f"; {where} asks for {version}" for version, where, _ in row["wants"])
            rows.append(("missing", name, why + asks))
            continue
        have = _version(name) if row["wants"] else None
        off = [f"{where} asks for {version}" for version, where, low in row["wants"] if fits(version, have, low) is not True]
        here = ".".join(map(str, have)) if have else "a version that could not be read"
        rows.append(("compare", name, f"{here} is here; " + "; ".join(off)) if off else ("ok", name, why))
    return sorted(rows, key=lambda r: ("missing", "compare", "ok").index(r[0]))


def devcontainer(project):
    """Where an install has to be written down so that a rebuild of the container keeps it, or None."""
    root = Path(project.root)
    for path in (root / ".devcontainer" / "devcontainer.json", root / ".devcontainer.json",
                 *sorted(root.glob(".devcontainer/*/devcontainer.json"))):
        if path.is_file():
            return path.relative_to(root).as_posix()
    return None


def in_container():
    return any(os.path.exists(p) for p in ("/.dockerenv", "/run/.containerenv"))
