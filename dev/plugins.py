#!/usr/bin/env python3
"""Package, version and release the plugins. Python 3.11+, stdlib only.

  plugins.py package [NAME...] [--out DIR]   <name>-<version>.zip for each plugin
  plugins.py versions                        version and release state of each plugin
  plugins.py check-versions                  fail when a version is wrong or a change has no new version
  plugins.py bump NAME major|minor|patch|X.Y.Z
  plugins.py release [NAME...]               a GitHub release for each version that has none (needs gh)

The version in plugin.json is the source. A release has the tag <name>--v<version>, the name that
Claude Code looks for when another plugin depends on a version range.
"""
import argparse
import datetime
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SEMVER = re.compile(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)")
# Every other place that repeats the version: files in the plugin, and the text around the number.
COPIES = [
    ("**/*.py", r'(?m)^(__version__ = ")([^"]+)(")'),
    ("skills/*/SKILL.md", r'(?m)^(  version: ")([^"]+)(")'),
]
MANIFEST_VERSION = r'(?m)^(  "version": ")([^"]+)(")'


def git(*args, check=True):
    run = subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True)
    if check and run.returncode:
        sys.exit(f"git {' '.join(args)}: {run.stderr.strip()}")
    return run


def names():
    return sorted(p.parent.parent.name for p in REPO.glob("plugins/*/.claude-plugin/plugin.json"))


def folder(name):
    return REPO / "plugins" / name


def manifest(name):
    return folder(name) / ".claude-plugin" / "plugin.json"


def version(name):
    return json.loads(manifest(name).read_text(encoding="utf-8"))["version"]


def as_numbers(text):
    return tuple(int(n) for n in text.split("."))


def tag(name, number):
    return f"{name}--v{number}"


def released(name):
    """The released versions of a plugin, oldest first."""
    found = [t.removeprefix(tag(name, "")) for t in git("tag", "--list", tag(name, "*")).stdout.split()]
    return sorted((v for v in found if SEMVER.fullmatch(v)), key=as_numbers)


def copies(name):
    """(file, pattern) for each file that repeats the version."""
    for files, pattern in COPIES:
        for path in sorted(folder(name).glob(files)):
            if re.search(pattern, path.read_text(encoding="utf-8")):
                yield path, pattern


def sections(name):
    """The changelog as {heading: text}, newest first. The heading is a version or 'Unreleased'."""
    parts = re.split(r"(?m)^## \[([^\]]+)\].*\n", (folder(name) / "CHANGELOG.md").read_text(encoding="utf-8"))
    return dict(zip(parts[1::2], (text.strip() for text in parts[2::2])))


def problems(name):
    found, number = [], version(name)
    if not SEMVER.fullmatch(number):
        return [f"{number} is not MAJOR.MINOR.PATCH"]
    for path, pattern in copies(name):
        for _, copy, _ in re.findall(pattern, path.read_text(encoding="utf-8")):
            if copy != number:
                found.append(f"{path.relative_to(REPO)} says {copy}, plugin.json says {number}")
    newest = next((v for v in sections(name) if v != "Unreleased"), None)
    if newest != number:
        found.append(f"the newest version in CHANGELOG.md is {newest}, plugin.json says {number}")
    done = released(name)
    if done and as_numbers(number) < as_numbers(done[-1]):
        found.append(f"{number} is lower than {done[-1]}, which is released")
    if number in done and changed_since_release(name):
        found.append(f"files changed after the release of {number}, so users would not get them: "
                     f"run make bump-{name} V=patch")
    return found


def changed_since_release(name):
    return git("diff", "--quiet", tag(name, version(name)), "--", f"plugins/{name}", check=False).returncode != 0


def package(name, out):
    """Zip what git knows of the plugin, with plugin.json at the root. The same files give the same bytes."""
    root = folder(name)
    listed = git("ls-files", "-z", "-co", "--exclude-standard", "--", str(root)).stdout.split("\0")
    files = sorted({REPO / rel for rel in listed if rel and (REPO / rel).is_file()})
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"{name}-{version(name)}.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            info = zipfile.ZipInfo(path.relative_to(root).as_posix(), (1980, 1, 1, 0, 0, 0))
            info.create_system = 3  # Unix, so the executable bit below counts
            info.external_attr = (0o100755 if path.stat().st_mode & 0o100 else 0o100644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, path.read_bytes())
    return target


def bump(name, step):
    old = version(name)
    if step in ("major", "minor", "patch"):
        major, minor, patch = as_numbers(old)
        new = {"major": f"{major + 1}.0.0", "minor": f"{major}.{minor + 1}.0", "patch": f"{major}.{minor}.{patch + 1}"}[step]
    elif SEMVER.fullmatch(step) and as_numbers(step) > as_numbers(old):
        new = step
    else:
        sys.exit(f"V must be major, minor, patch or a version above {old}, not {step!r}")
    if not sections(name).get("Unreleased"):
        sys.exit(f"First describe the change in plugins/{name}/CHANGELOG.md under '## [Unreleased]'.")
    for path, pattern in [(manifest(name), MANIFEST_VERSION), *copies(name)]:
        text = path.read_text(encoding="utf-8")
        path.write_text(re.sub(pattern, rf"\g<1>{new}\g<3>", text), encoding="utf-8")
    log = folder(name) / "CHANGELOG.md"
    heading = f"## [{new}] - {datetime.date.today().isoformat()}"
    log.write_text(re.sub(r"(?m)^## \[Unreleased\].*$", heading, log.read_text(encoding="utf-8"), count=1), encoding="utf-8")
    print(f"{name} {old} -> {new}")


def release(chosen):
    if git("status", "--porcelain").stdout:
        sys.exit("Commit or stash your changes first: a release is made from a commit.")
    git("fetch", "--quiet", "--tags", "origin", "main")
    if git("merge-base", "--is-ancestor", "HEAD", "origin/main", check=False).returncode:
        sys.exit("Push this commit to main first: a release points to a commit on GitHub.")
    commit = git("rev-parse", "HEAD").stdout.strip()
    for name in chosen:
        number = version(name)
        label = tag(name, number)
        seen = subprocess.run(["gh", "release", "view", label], cwd=REPO, capture_output=True, text=True)
        if seen.returncode == 0:
            print(f"{label}: already released")
            continue
        if "not found" not in seen.stderr:
            sys.exit(f"gh release view {label}: {seen.stderr.strip()}")
        if found := problems(name):
            sys.exit(f"{name}: " + "; ".join(found))
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["gh", "release", "create", label, str(package(name, Path(tmp))), "--target", commit,
                            "--title", f"{name} {number}", "--notes", sections(name)[number], "--latest=false"],
                           cwd=REPO, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("package", "release"):
        sub = commands.add_parser(command)
        sub.add_argument("names", nargs="*")
        if command == "package":
            sub.add_argument("--out", type=Path, default=REPO)
    commands.add_parser("versions")
    commands.add_parser("check-versions")
    sub = commands.add_parser("bump")
    sub.add_argument("name")
    sub.add_argument("step")
    args = parser.parse_args()

    chosen = [args.name] if args.command == "bump" else getattr(args, "names", None) or names()
    if unknown := set(chosen) - set(names()):
        sys.exit(f"No such plugin: {', '.join(sorted(unknown))}. The plugins are {', '.join(names())}.")

    if args.command == "package":
        for name in chosen:
            target = package(name, args.out)
            print(f"{target}  ({target.stat().st_size // 1024} KB)")
    elif args.command == "versions":
        for name in chosen:
            number = version(name)
            state = ("not released" if number not in released(name) else
                     "changed after its release" if changed_since_release(name) else "released")
            print(f"{name:<32}{number:<10}{state}")
    elif args.command == "check-versions":
        found = [f"{name}: {problem}" for name in chosen for problem in problems(name)]
        sys.exit("\n".join(found) if found else 0)
    elif args.command == "bump":
        bump(args.name, args.step)
    else:
        release(chosen)


if __name__ == "__main__":
    main()
