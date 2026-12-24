"""Frontmatter for slice files: the small YAML subset Wolfpack writes.

Supported: `key: scalar`, quoted strings, inline lists `[a, b]`, block lists of scalars.
A check is `name: command` (command check), `lens:<name>` (review) or `artifact:<path>` (design output).
"""
import re


def _scalar(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    if value.startswith("[") and value.endswith("]"):
        return [_scalar(v) for v in value[1:-1].split(",") if v.strip()]
    return value


def split(text):
    """Return (fields, body). Text without frontmatter gives ({}, text)."""
    if not text.startswith("---"):
        return {}, text
    lines = text.split("\n")
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        return {}, text
    fields, key = {}, None
    for line in lines[1:end]:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if line[0] in " \t" or stripped.startswith("- "):
            if key is not None and stripped.startswith("- "):
                if not isinstance(fields.get(key), list):
                    fields[key] = []
                fields[key].append(stripped[2:].strip())
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        fields[key] = _scalar(value) if value.strip() else []
    return fields, "\n".join(lines[end + 1:])


def _dump_value(value):
    if isinstance(value, list):
        return "[" + ", ".join(str(v) for v in value) + "]"
    return str(value)


def join(fields, body, block_lists=("checks",)):
    out = ["---"]
    for key, value in fields.items():
        if key in block_lists and isinstance(value, list):
            out.append(f"{key}:")
            out.extend(f"  - {item}" for item in value)
        else:
            out.append(f"{key}: {_dump_value(value)}")
    out.append("---")
    return "\n".join(out) + "\n" + body.lstrip("\n")


def parse_check(item):
    """'unit: npm test' -> {'name': 'unit', 'run': 'npm test'}; 'lens:security' -> lens check;
    'artifact:prototypes/S-003/' -> the path must exist and the slice must have a design decision."""
    item = str(item).strip()
    if item.startswith("lens:"):
        return {"name": item, "lens": item.split(":", 1)[1].strip()}
    if item.startswith("artifact:"):
        return {"name": item, "artifact": item.split(":", 1)[1].strip()}
    name, sep, run = item.partition(": ")
    if not sep or not run.strip():
        raise ValueError(f"check must be 'name: command' or 'lens:<name>', got {item!r}")
    check = {"name": name.strip(), "run": run.strip()}
    while True:  # trailing `[inputs: …]` and `[bar: …]`, in either order
        m = re.search(r"\s*\[(inputs|bar):\s*([^\]]+)\]\s*$", check["run"])
        if not m:
            break
        check["run"] = check["run"][:m.start()].strip()
        if m.group(1) == "inputs":  # `[inputs: src/**, test/**]`: the receipt binds to these files only
            check["inputs"] = [g.strip() for g in m.group(2).split(",") if g.strip()]
        else:  # `[bar: ΔE < 2 (WCAG 2.2 1.4.11)]`: the quality bar, its tolerance and source
            check["bar"] = m.group(2).strip()
    return check


def format_check(check):
    if "run" not in check:
        return check["name"]
    inputs = f" [inputs: {', '.join(check['inputs'])}]" if check.get("inputs") else ""
    bar = f" [bar: {check['bar']}]" if check.get("bar") else ""
    return f"{check['name']}: {check['run']}{inputs}{bar}"
