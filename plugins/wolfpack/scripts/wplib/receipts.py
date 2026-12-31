"""Evidence receipts: append-only, hash-chained, bound to a work fingerprint.

Verdicts: CLEAR (passed), BLOCK (failed), INCONCLUSIVE (could not decide: missing tool,
timeout, needs the user's device), WAIVED (the user accepted the gap, in their words).
Only CLEAR and WAIVED satisfy a check. Missing evidence never passes.
"""
import hashlib
import json
import os
import re
import uuid

from . import store

SATISFIED = {"CLEAR", "WAIVED"}
# A CLEAR lens review stays valid across later edits this small that touch none of the
# discipline's path triggers: a fix for another lens should not buy every review again.
CARRY_LINES = 40
# These lenses judge what the product does, so later edits to tests and project docs do not count for them.
# A document that is itself a promise to users (a privacy notice, terms) always counts.
PRODUCT_LENSES = {"security", "privacy", "accessibility", "performance"}
TEST_FILE = re.compile(r"(^|/)(tests?|__tests__|__snapshots__)/|(^|/)test_[^/]*\.py$|_test\.(py|go)$"
                       r"|\.(test|spec)\.[cm]?[jt]sx?$")
DOC_FILE = re.compile(r"^(docs/.+|[^/]+)\.(md|rst|adoc)$")
PROMISE = re.compile(r"privacy|terms|legal|licen[cs]e|security|cookie|consent|gdpr|kvkk", re.I)
VERDICTS = {"CLEAR", "BLOCK", "INCONCLUSIVE", "WAIVED"}


def _line_hash(line):
    return hashlib.sha256(line.encode("utf-8")).hexdigest()


def read(project):
    """The receipts as they count now. After `wp renumber`, those of the renumbered slice carry its new number (the
    signed lines keep the old one). Where a repair left an edited copy next to its original, the original counts."""
    changes = [e for e in store.read_jsonl(project.events) if e.get("event") == "renumber"]
    seen = set()
    for record in store.read_jsonl(project.receipts):
        run = record.get("run_id")
        if run in seen:
            continue
        seen.add(run)
        for change in changes:
            if run in change.get("runs", []):
                record = json.loads(re.sub(rf"\b{re.escape(change['old'])}\b", change["new"], json.dumps(record)))
        yield record


def _last_line(path):
    try:
        lines = [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    except OSError:
        return None
    return lines[-1] if lines else None


def _open_ends(path):
    """The hashes of the lines that no later receipt names yet: one, or more after a merge of two branches."""
    ends = {}
    try:
        lines = [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    except OSError:
        return []
    for line in lines:
        try:
            record = json.loads(line)
        except ValueError:
            continue
        for named in (record.get("prev"), *record.get("merges", [])):
            ends.pop(named, None)
        ends[_line_hash(line)] = True
    return list(ends)


def append(project, slice_id, check, verdict, fingerprint, plugin_version, **extra):
    if verdict not in VERDICTS:
        raise ValueError(f"unknown verdict {verdict}")
    with store.locked(project):
        last = _last_line(project.receipts)
        # A pinned clock (WOLFPACK_NOW, used to build eval fixtures) also pins the id.
        seed = f"{last}|{slice_id}|{check}|{fingerprint}" if os.environ.get("WOLFPACK_NOW") else uuid.uuid4().hex
        record = {"run_id": hashlib.sha256(seed.encode()).hexdigest()[:12], "slice": slice_id, "check": check, "verdict": verdict,
                  "fingerprint": fingerprint, "plugin_version": plugin_version, "ts": store.now(),
                  "prev": _line_hash(last) if last else None, **extra}
        others = [h for h in _open_ends(project.receipts) if h != record["prev"]]
        # The first receipt after a merge closes the ends of both branches. Not in a broken chain: an edited line is
        # an open end too, and to name it would make its repair harder.
        if others and verify_chain(project)[0]:
            record["merges"] = others
        store.append_jsonl(project.receipts, record)
    return record


def verify_chain(project):
    """Return (ok, problem). Each receipt names an earlier line. Not always the one before it: after a merge the
    receipts of two branches follow each other. Lazily called: at ship and in status, never per tool call."""
    try:
        lines = [l for l in project.receipts.read_text(encoding="utf-8").splitlines() if l.strip()]
    except OSError:
        return True, None
    seen = {None}
    for i, line in enumerate(lines, 1):
        try:
            record = json.loads(line)
        except ValueError:
            return False, f"line {i} is not JSON"
        if not {record.get("prev"), *record.get("merges", [])} <= seen:
            return False, f"line {i}: chain broken (edited, removed or reordered receipt)"
        seen.add(_line_hash(line))
    return True, None


def latest(project, slice_id, fingerprint):
    """Latest receipt per check for this slice. Receipts for another fingerprint are stale,
    except WAIVED, which the user gave for the check, not for one version of the code."""
    found = {}
    for record in read(project):
        if record.get("slice") != slice_id:
            continue
        if record.get("verdict") != "WAIVED" and record.get("fingerprint") != fingerprint:
            continue
        found[record["check"]] = record
    return found


def _counts(lens, path):
    """Whether a changed file counts toward CARRY_LINES for a lens."""
    if lens not in PRODUCT_LENSES:
        return True
    return not (TEST_FILE.search(path) or (DOC_FILE.search(path) and not PROMISE.search(path)))


def carried(project, slice_id, checks, fingerprint):
    """Lens checks whose last receipt is a CLEAR review of slightly older code: {check: lines that count}."""
    from . import gitfp, profile
    have = latest(project, slice_id, fingerprint)
    last = {}
    for record in read(project):
        if record.get("slice") == slice_id:
            last[record["check"]] = record
    out, prof = {}, None
    for check in checks:
        lens = check.get("lens")
        record = last.get(check["name"])
        if not lens or check["name"] in have or not record or record.get("verdict") != "CLEAR" \
                or not record.get("tree"):
            continue
        change = gitfp.changed_files(project.root, record["tree"])
        if change is None:
            continue
        lines = sum(n for n, paths in change if any(_counts(lens, p) for p in paths))
        if lines > CARRY_LINES:
            continue
        prof = prof if prof is not None else (profile.read(project) or {"triggers": []})
        if profile.triggered({"triggers": [t for t in prof["triggers"] if t[0] == lens]},
                             [p for _, paths in change for p in paths]):
            continue
        out[check["name"]] = lines
    return out


def inputs_of(check):
    """The files a check's receipt binds to: its `inputs`, or for an artifact check its own path (it reads
    nothing else, so a change elsewhere, such as a README or a pinned design, must not make it stale)."""
    if check.get("inputs"):
        return check["inputs"]
    if check.get("artifact"):
        path = check["artifact"].rstrip("/")
        return [path, path + "/**"]
    return None


def check_fingerprint(project, check, fingerprint):
    """The fingerprint a check's receipt binds to: its inputs when it has them, else the whole work."""
    inputs = inputs_of(check)
    if not inputs:
        return fingerprint
    from . import gitfp
    return "inputs:" + gitfp.files_digest(project.root, inputs)


def changed_since(project, record, check):
    """Files changed since a receipt was earned (its snapshot tree), limited to the check's inputs; None if unknown."""
    from . import gitfp
    if not record or not record.get("tree"):
        return None
    change = gitfp.changed_files(project.root, record["tree"])
    if change is None:
        return None
    files = [paths[-1] for _, paths in change]
    inputs = inputs_of(check)
    if inputs:
        files = [f for f in files if any(gitfp._match(f, g) for g in inputs)]
    return files


def label(o):
    """`unit (STALE: src/a.css, src/b.js changed)`: an outstanding check as people read it."""
    changed = o.get("changed")
    why = f": {', '.join(changed[:3])}{' and more' if len(changed) > 3 else ''} changed" if changed else ""
    return f"{o['check']} ({o['verdict']}{why})"


def outstanding(project, slice_id, checks, fingerprint):
    """Checks without a satisfying receipt on the current code, with the latest verdict if any.
    A STALE check names the files changed since its last receipt, when the receipt has a snapshot."""
    mine = [r for r in read(project) if r.get("slice") == slice_id]
    out, carry = [], None
    for check in checks:
        fp = check_fingerprint(project, check, fingerprint)
        record = None
        for r in mine:
            if r.get("check") == check["name"] and (r.get("verdict") == "WAIVED" or r.get("fingerprint") == fp):
                record = r
        if not record or record["verdict"] not in SATISFIED:
            if check.get("lens"):
                carry = carry if carry is not None else carried(project, slice_id, checks, fingerprint)
                if check["name"] in carry:
                    continue
            last = next((r for r in reversed(mine) if r.get("check") == check["name"]), None)
            item = {"check": check["name"],
                    "verdict": record["verdict"] if record else ("STALE" if last else "MISSING")}
            if item["verdict"] == "STALE":
                changed = changed_since(project, last, check)
                if changed:
                    item["changed"] = changed
            out.append(item)
    return out
