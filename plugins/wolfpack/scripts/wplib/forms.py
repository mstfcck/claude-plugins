"""File templates as schemas (spec §7).

A template in templates/<type>.md is both the seed of a file and its rules:
- frontmatter: every file has `type`, `path`, `status`, `owner`, `max_lines`, plus a few flat fields.
  A template value `a | b | c` is the list of allowed values; `{name}` is filled when the file is made.
- sections: each `## Heading` of the template is required, unless the heading line ends with
  `<!-- optional -->`.
- `## Log`, when the template has it, is the last section; each entry is `- YYYY-MM-DD <role>: <what>`.
- every table row has as many cells as its header row.

check() runs only on the file that was touched (PostToolUse, `wp lint`, before `wp` writes a file),
never over the whole folder.
"""
import re

from . import fm, paths

COMMON = ("type", "path", "status", "owner", "max_lines")
OPTIONAL = "<!-- optional -->"
_HEADING = re.compile(r"^## (.+?)\s*$", re.M)
_LOG = re.compile(r"^- \d{4}-\d{2}-\d{2} [a-z][a-z-]*: \S")
_PLACEHOLDER = re.compile(r"\{([a-z_]+)\}")


def template_path(kind):
    return paths.TEMPLATES / f"{kind}.md"


def load(kind):
    """(fields, body) of a template, or None when there is no template of that type."""
    path = template_path(kind)
    if not path.is_file():
        return None
    return fm.split(path.read_text(encoding="utf-8"))


def choices(value):
    value = str(value)
    return [v.strip() for v in value.split("|")] if " | " in value else None


def sections(body):
    """[(heading, optional)] in order."""
    out = []
    for m in _HEADING.finditer(body):
        title = m.group(1)
        optional = title.endswith(OPTIONAL)
        out.append((title[: -len(OPTIONAL)].strip() if optional else title.strip(), optional))
    return out


def section(text, title):
    """The text of one `## title` section (without its heading), or None."""
    m = re.search(rf"^## {re.escape(title)}[^\n]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1) if m else None


def fill(text, values):
    return _PLACEHOLDER.sub(lambda m: str(values.get(m.group(1), m.group(0))), text)


def prune(body, tbody):
    """Remove the template's optional sections that are still empty (blank or only comments)."""
    for title, optional in sections(tbody):
        content = section(body, title)
        if optional and content is not None and not re.sub(r"<!--.*?-->", "", content, flags=re.S).strip():
            body = re.sub(rf"^## {re.escape(title)}[^\n]*\n(.*?)(?=^## |\Z)", "", body, count=1, flags=re.M | re.S)
    return body


def instantiate(kind, values=None, fields=None, log=None, drop_empty=False):
    """Make a file from its template: placeholders filled, each `a | b` field set to its first value
    (or the one in `fields`), optional markers removed, and one log entry when given. With
    `drop_empty`, optional sections left empty are removed."""
    values = values or {}
    tfields, body = load(kind)
    tbody = body
    out = {}
    for key, value in tfields.items():
        if fields and key in fields:
            out[key] = fields[key]
        elif isinstance(value, list):
            out[key] = value
        elif choices(value):
            out[key] = choices(value)[0]
        else:
            out[key] = fill(value, values)
    for key, value in (fields or {}).items():
        out.setdefault(key, value)
    body = fill(body, values)
    if drop_empty:
        body = prune(body, tbody)
    body = body.replace(" " + OPTIONAL, "")
    if log:
        body = add_log(body, log)
    return fm.join(out, body, block_lists=())


def add_log(text, entry):
    """Append `- <entry>` to the `## Log` section (it is the last section)."""
    line = f"- {entry}"
    if re.search(r"^## Log\s*$", text, re.M):
        return text.rstrip("\n") + "\n" + line + "\n"
    return text.rstrip("\n") + "\n\n## Log\n" + line + "\n"


def _cells(row):
    row = row.strip()
    if row.startswith("|"):
        row = row[1:]
    if row.endswith("|") and not row.endswith("\\|"):
        row = row[:-1]
    return len(re.split(r"(?<!\\)\|", row))


def _tables(body):
    """[(first line number, [rows])] for each markdown table."""
    tables, current, start = [], [], 0
    for i, line in enumerate(body.split("\n"), 1):
        if line.strip().startswith("|"):
            if not current:
                start = i
            current.append(line)
        elif current:
            tables.append((start, current))
            current = []
    if current:
        tables.append((start, current))
    return tables


def check(text, rel=None, kind=None):
    """Problems with one file against its template; [] when it fits or has no template."""
    fields, body = fm.split(text)
    kind = kind or fields.get("type")
    if not kind:
        return [] if rel is None else ["no frontmatter `type`: the file does not follow a template"]
    tpl = load(kind)
    if tpl is None:
        return [f"type `{kind}` has no template"]
    tfields, tbody = tpl
    problems = []
    for key in tfields:
        if key not in fields or fields[key] in ("", []) and key in COMMON:
            problems.append(f"frontmatter: `{key}` is missing")
            continue
        allowed = choices(tfields[key])
        if allowed and str(fields[key]).strip() not in allowed:
            problems.append(f"frontmatter: `{key}: {fields[key]}` is not one of {', '.join(allowed)}")
    if rel and fields.get("path") and str(fields["path"]) != rel:
        problems.append(f"frontmatter: `path: {fields['path']}` but the file is {rel}")
    limit = [int(v) for v in (fields.get("max_lines"), tfields.get("max_lines")) if str(v).isdigit()]
    lines = len(text.rstrip("\n").split("\n"))
    if limit and lines > min(limit):
        problems.append(f"{lines} lines; the limit is {min(limit)}")
    present = [h for h, _ in sections(body)]
    for title, optional in sections(tbody):
        if not optional and title not in present:
            problems.append(f"section `## {title}` is missing")
    if any(h == "Log" for h, _ in sections(tbody)) and "Log" in present:
        if present[-1] != "Log":
            problems.append("`## Log` must be the last section")
        for entry in (section(body, "Log") or "").strip().splitlines():
            if entry.strip() and not entry.lstrip().startswith("<!--") and not _LOG.match(entry.strip()):
                problems.append(f"log entry `{entry.strip()[:60]}` is not `- YYYY-MM-DD <role>: <what>`")
    for start, rows in _tables(body):
        width = _cells(rows[0])
        for n, row in enumerate(rows[1:], 1):
            if _cells(row) != width:
                problems.append(f"table at body line {start}: row {n + 1} has {_cells(row)} cells, the header {width}")
    return problems
