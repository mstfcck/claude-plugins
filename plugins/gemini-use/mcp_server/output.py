"""Where files go: <project>/.gemini-use/<kind>/<date>-<title>.<ext>."""

from __future__ import annotations

import os
import re
import unicodedata
from datetime import date
from pathlib import Path

FOLDERS = {
    "research": "research",
    "image": "images",
    "video": "videos",
    "music": "music",
    "audio": "music",
    "canvas": "canvas",
    "answer": "answers",
    "code": "code",
    "screenshot": "screenshots",
}


def slugify(title: str) -> str:
    text = unicodedata.normalize("NFKD", title.lower().replace("ı", "i"))
    text = unicodedata.normalize("NFC", re.sub("[\u0300-\u036f]", "", text))
    return re.sub(r"[\W_]+", "-", text).strip("-")[:60].strip("-") or "gemini"


class OutputFolder:
    def __init__(self, root: str | None = None) -> None:
        self.project = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path.cwd())
        custom = root or os.environ.get("GEMINI_DOWNLOAD_DIR")
        self.root = self.resolve(custom) if custom else self.project / ".gemini-use"
        self._ignore_in_git = not custom

    def resolve(self, path: str) -> Path:
        """Relative paths start at the project, not where the server happens to run."""
        return (self.project / Path(path).expanduser()).resolve()

    def save(self, kind: str, title: str, ext: str, data: bytes, folder: str | None = None) -> Path:
        """Never overwrites: the same content keeps its file, other content gets a number."""
        out_dir = self.resolve(folder) if folder else self.root / FOLDERS[kind]
        stem = f"{date.today().isoformat()}-{slugify(title)}"
        path, number = out_dir / f"{stem}{ext}", 2
        while path.exists() and path.read_bytes() != data:
            path, number = out_dir / f"{stem}-{number}{ext}", number + 1
        return path if path.exists() else self.write_new(path, data)

    def write_new(self, path: Path, data: bytes) -> Path:
        if self._ignore_in_git and not self.root.exists() and path.is_relative_to(self.root):
            self.root.mkdir(parents=True)
            (self.root / ".gitignore").write_text("*\n", encoding="utf-8")
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_name(f".{path.name}.part")  # nobody may see half a file
        partial.write_bytes(data)
        partial.replace(path)
        return path

    def save_as(self, path: str, data: bytes) -> Path:
        out = self.resolve(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
        return out
