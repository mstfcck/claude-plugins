"""Work fingerprint: identifies the exact code a receipt was earned on.

Any change to tracked or untracked (not ignored) files outside .wolfpack/ changes it.
.wolfpack/ is excluded, so writing a receipt does not invalidate the receipt.
"""
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

EXCLUDE = ":(exclude).wolfpack"
SKIP_DIRS = {".git", ".wolfpack", "node_modules", "__pycache__", ".venv", "venv", "build", "dist", ".gradle"}


# On macOS /usr/bin/git is a shim that runs xcrun, and xcrun fails where it cannot write its
# cache (some sandboxes). A hook outside the sandbox and the CLI inside it would then disagree
# on the fingerprint, so call a real git binary when there is one.
_REAL_GIT = ("/opt/homebrew/bin/git", "/usr/local/bin/git",
             "/Library/Developer/CommandLineTools/usr/bin/git",
             "/Applications/Xcode.app/Contents/Developer/usr/bin/git")


def git_binary():
    found = shutil.which("git")
    if sys.platform == "darwin" and found in (None, "/usr/bin/git"):
        for path in _REAL_GIT:
            if os.access(path, os.X_OK):
                return path
    return found or "git"


GIT = git_binary()


def _git(root, *args):
    run = subprocess.run([GIT, *args], cwd=root, capture_output=True, timeout=60)
    if run.returncode != 0:
        raise RuntimeError(run.stderr.decode(errors="replace").strip())
    return run.stdout


def is_git(root):
    try:
        return _git(root, "rev-parse", "--is-inside-work-tree").strip() == b"true"
    except (RuntimeError, OSError, subprocess.TimeoutExpired):
        return False


def snapshot(root):
    """A git tree id of the working tree as it is now (tracked and new files, without .wolfpack).
    Uses a throwaway index, so the user's index and history are untouched. None without git."""
    import os
    import tempfile
    try:
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, "GIT_INDEX_FILE": os.path.join(tmp, "index")}
            def git(*args):
                run = subprocess.run([GIT, *args], cwd=root, capture_output=True, timeout=60, env=env)
                if run.returncode != 0:
                    raise RuntimeError(run.stderr.decode(errors="replace").strip())
                return run.stdout
            if head(root):
                git("read-tree", "HEAD")
            git("add", "-A", "--", ".", EXCLUDE)
            return git("write-tree").decode().strip() or None
    except (RuntimeError, OSError, subprocess.TimeoutExpired):
        return None


def changed_files(root, tree):
    """[(lines added + removed, paths)] between a snapshot tree and the working tree now, or None. A binary
    file counts as 100 lines; a renamed file has its old and its new path. Without .wolfpack/: a snapshot holds the
    records of its commit, so a commit in the middle of a slice would count as a change of the product."""
    now = snapshot(root)
    if not tree or not now:
        return None
    try:
        out = _git(root, "diff", "--numstat", "-z", tree, now, "--", ".", EXCLUDE).decode(errors="replace")
    except (RuntimeError, OSError, subprocess.TimeoutExpired):
        return None
    changes, rows = [], iter(out.split("\0"))
    for row in rows:
        if not row:
            continue
        added, removed, name = row.split("\t", 2)
        names = [name] if name else [next(rows), next(rows)]  # a rename: the two paths follow
        changes.append((sum(int(n) if n.isdigit() else 50 for n in (added, removed)), names))
    return changes


def _match(rel, pattern):
    import fnmatch
    if pattern.endswith("/**"):
        base = pattern[:-3]
        return rel == base or rel.startswith(base + "/")
    return fnmatch.fnmatchcase(rel, pattern)


def matching_files(root, globs):
    """Project files matching any of the globs (`src/**`, `*.css`), relative and sorted; generated folders
    (.git, .wolfpack, node_modules, …) are skipped."""
    out = []
    root = str(root)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in filenames:
            rel = os.path.relpath(os.path.join(dirpath, name), root).replace(os.sep, "/")
            if any(_match(rel, g) for g in globs):
                out.append(rel)
    return sorted(out)


def files_digest(root, globs):
    """A hash of the paths and contents of the files matching the globs: a check's own fingerprint."""
    digest = hashlib.sha256()
    _hash_files(root, matching_files(root, globs), digest)
    return digest.hexdigest()[:16]


def head(root):
    """The current commit, or None (no git, or no commits yet)."""
    try:
        return _git(root, "rev-parse", "HEAD").decode().strip() or None
    except (RuntimeError, OSError, subprocess.TimeoutExpired):
        return None


def _hash_files(root, rels, digest):
    for rel in sorted(rels):
        path = Path(root) / rel
        digest.update(rel.encode() + b"\0")
        try:
            with open(path, "rb") as fh:
                for chunk in iter(lambda: fh.read(65536), b""):
                    digest.update(chunk)
        except OSError:
            digest.update(b"<unreadable>")


def fingerprint(root):
    root = Path(root)
    digest = hashlib.sha256()
    if is_git(root):
        try:
            head = _git(root, "rev-parse", "HEAD").decode().strip()
        except RuntimeError:
            head = None
        if head:
            digest.update(_git(root, "diff", "HEAD", "--binary", "--", ".", EXCLUDE))
            others = _git(root, "ls-files", "--others", "--exclude-standard", "-z", "--", ".", EXCLUDE)
            _hash_files(root, [p for p in others.decode().split("\0") if p], digest)
            return f"{head[:12]}:{digest.hexdigest()[:16]}"
        files = _git(root, "ls-files", "--cached", "--others", "--exclude-standard", "-z", "--", ".", EXCLUDE)
        _hash_files(root, [p for p in files.decode().split("\0") if p], digest)
        return f"nohead:{digest.hexdigest()[:16]}"
    # No git: path, size and mtime of every file outside the usual generated folders.
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            path = Path(dirpath) / name
            try:
                st = path.stat()
            except OSError:
                continue
            digest.update(f"{path.relative_to(root).as_posix()}\0{st.st_size}\0{st.st_mtime_ns}\n".encode())
    return f"nogit:{digest.hexdigest()[:16]}"
