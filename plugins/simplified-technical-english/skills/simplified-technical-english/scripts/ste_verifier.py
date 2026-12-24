#!/usr/bin/env python3
"""Deterministic ASD-STE100 text linter and Claude Code plugin validator.

Zero third-party dependencies (Python 3.11+ standard library only).

Usage:
  python3 ste_verifier.py <file_or_dir> [--mode procedural|descriptive] [--tn "term1,term2"] [--tv "verb1,verb2"] [--json]
  cat draft.md | python3 ste_verifier.py --stdin [--mode procedural] [--json]
  python3 ste_verifier.py --validate-plugin <plugin_root_dir>
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

if sys.version_info < (3, 11):
    sys.exit(f"ste_verifier.py needs Python 3.11 or newer, but this is {sys.version_info[0]}.{sys.version_info[1]}.")

__version__ = "0.1.2"

UNAPPROVED_PATTERNS: list[tuple[str, str]] = [
    (r"\butiliz(?:e|es|ed|ing)\b", "use"),
    (r"\bemploy(?:s|ed|ing)?\b", "use"),
    (r"\bmake\s+use\s+of\b", "use"),
    (r"\bcommenc(?:e|es|ed|ing)\b", "start"),
    (r"\biniti(?:ate|ates|ated|ating)\b", "start"),
    (r"\bterminat(?:e|es|ed|ing)\b", "stop / finish"),
    (r"\bceas(?:e|es|ed|ing)\b", "stop"),
    (r"\bfinaliz(?:e|es|ed|ing)\b", "finish"),
    (r"\bprior\s+to\b", "before"),
    (r"\bsubsequent\s+to\b", "after"),
    (r"\bin\s+order\s+to\b", "to"),
    (r"\bso\s+as\s+to\b", "to"),
    (r"\b(?:sufficient|adequate)(?:ly)?\b", "enough"),
    (r"\bensur(?:e|es|ed|ing)\b", "make sure"),
    (r"\bverif(?:y|ies|ied|ying)\b", "check / make sure"),
    (r"\bassist(?:s|ed|ing)?\b", "help"),
    (r"\bfacilitat(?:e|es|ed|ing)\b", "help"),
    (r"\battempt(?:s|ed|ing)?\b", "try"),
    (r"\bendeavor(?:s|ed|ing)?\b", "try"),
    (r"\bmodif(?:y|ies|ied|ying|ication|ications)\b", "change"),
    (r"\baccomplish(?:es|ed|ing)?\b", "do / complete"),
    (r"\bobtain(?:s|ed|ing)?\b", "get"),
    (r"\bclose\s+to\b", "near"),
    (r"\babout\s+(?=\d)", "approximately "),
    (r"\b(?:may|might)\b", "can (possibility) or explicit warning/condition"),
    (r"\bshould\b", "imperative verb (procedure) or must"),
    (
        r"\bfollow(?:s|ed|ing)?\s+(?:the\s+|all\s+|these\s+|local\s+|standard\s+|safety\s+)*"
        r"(?:instructions?|procedures?|precautions?|rules?|protocols?|steps?)\b",
        "obey (in STE, 'follow' means come/move after)",
    ),
    (
        r"(?:^\s*(?:\d+[\.\)]\s+)?|\bto\s+)test\s+(?:the|a|an|this|these|all)\b",
        "do a test on / check (in STE, 'test' is approved only as a noun)",
    ),
    (
        r"(?:^\s*(?:\d+[\.\)]\s+)?|\bto\s+)(?:oil|grease)\s+(?:the|a|an|this|these|all)\b",
        "lubricate ... with oil/grease (substance words are locked as nouns)",
    ),
]

SAFE_ING: set[str] = {
    "during", "ring", "rings", "spring", "springs", "string", "strings",
    "thing", "things", "wing", "wings", "bring", "brings", "o-ring", "o-rings",
}

STOPWORDS: set[str] = {
    "a", "an", "the", "this", "these", "that", "those", "and", "or", "but", "if",
    "when", "while", "before", "after", "to", "of", "in", "on", "at", "by", "for",
    "from", "with", "into", "onto", "near", "under", "over", "above", "below",
    "between", "through", "across", "is", "are", "was", "were", "be", "will", "can",
    "must", "do", "does", "did", "not", "no", "has", "have", "had", "make", "makes",
    "sure", "use", "uses", "start", "starts", "stop", "stops", "open", "opens",
    "close", "closes", "turn", "turns", "set", "sets", "check", "checks", "read",
    "reads", "remove", "removes", "install", "installs", "connect", "connects",
    "disconnect", "disconnects", "obey", "wait", "hold", "pull", "push", "release",
    "replace", "clean", "lubricate", "put", "keep", "keeps", "prevent", "prevents",
    "cause", "causes", "supply", "supplies", "send", "sends", "show", "shows",
    "operate", "operates", "reach", "reaches", "exceed", "exceeds", "drop", "drops",
    "remain", "remains", "measure", "measures", "record", "records", "bleed", "bleeds",
    "stays", "stay", "comes", "come", "look", "looks", "touch", "energized", "electric",
    "severe", "serious", "calibrated", "uncalibrated", "damaged", "connected",
    "disconnected", "closed", "opened", "locked", "unlocked", "high", "low", "hot",
    "cold", "green", "red", "yellow", "off", "new", "old", "enough", "more", "less",
    "than", "until", "then", "there", "it", "its", "you", "your", "all", "each",
    "both", "one", "two", "three", "four", "five", "six", "zero", "only", "normal",
    "dual", "reliable", "active", "redundant", "detect", "detects", "runs", "run",
    "monitors", "monitor", "restores", "restore", "ensures", "ensure", "facilitates",
    "facilitate", "transmits", "transmit", "loses", "lose", "located", "sufficient",
    "view", "views", "penetrate", "standard", "local",
}

PASSIVE_RE = re.compile(
    r"\b(?:is|are|was|were|be|been|being)\s+(?:\w+ly\s+)?"
    r"(?:\w+ed|done|set|made|put|taken|given|held|kept|left|built|found|sent|shown|"
    r"known|worn|torn|drawn|broken|chosen|driven|fallen|frozen|hidden|spoken|written)\b",
    re.IGNORECASE,
)

ALLOWED_SKILL_FRONTMATTER = {
    "name",
    "description",
    "license",
    "compatibility",
    "allowed-tools",
    "metadata",
}

ALLOWED_PLUGIN_MANIFEST_KEYS = {
    "icon",
    "name",
    "displayName",
    "version",
    "homepage",
    "repository",
    "keywords",
    "description",
    "author",
    "license",
}

ALLOWED_AGENT_FRONTMATTER = {
    "name",
    "description",
    "tools",
    "disallowedTools",
    "model",
    "maxTurns",
    "skills",
    "mcpServers",
    "hooks",
    "memory",
    "background",
    "isolation",
}


def _strip_frontmatter_and_fences(raw_text: str) -> tuple[str, list[str]]:
    """Strip YAML frontmatter, fenced code blocks, and auto-extract declared TNs/TVs."""
    auto_terms: list[str] = []
    text = re.sub(r"^---\n.*?\n---\n", "", raw_text, flags=re.DOTALL)
    text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)

    # Auto-extract Technical Names (TN) / Technical Verbs (TV) from template sections if present
    for line in text.splitlines():
        m = re.search(r"Technical\s+(?:Names|Verbs)\s*\(`?T[NV]`?\)\s*:\*\*\s*(.+)$", line, re.IGNORECASE)
        if not m:
            m = re.search(r"Technical\s+(?:Names|Verbs)\s*\(`?T[NV]`?\)\s*:\s*(.+)$", line, re.IGNORECASE)
        if m:
            raw_items = m.group(1).strip().strip("`")
            for item in raw_items.split(","):
                cleaned = item.strip().strip("`").strip("*").strip()
                if cleaned and cleaned.lower() != "none" and not cleaned.startswith("["):
                    auto_terms.append(cleaned)

    # If the file is a full STE Output Package, isolate Section 3 (ASD-STE100 Technical Text)
    sec_match = re.search(
        r"^#{2,3}\s*(?:3\.\s*)?ASD-STE100 Technical Text\s*$(.*?)(?=^#{2,3}\s|\Z)",
        text,
        flags=re.MULTILINE | re.DOTALL,
    )
    if sec_match:
        text = sec_match.group(1).strip()

    return text, auto_terms


def _mask_terms(text: str, terms: list[str]) -> str:
    out = text
    for term in sorted(set(terms), key=len, reverse=True):
        if term.strip():
            out = re.sub(re.escape(term.strip()), "TECH_NAME", out, flags=re.IGNORECASE)
    return out


def _words(sentence: str) -> list[str]:
    s = re.sub(r"^\s*(?:\d+[\.\)]|[-*•])\s+", "", sentence.strip())
    s = re.sub(r"^(?:WARNING|CAUTION|NOTE)\s*[:\-—]\s*", "", s)
    return re.findall(r"[A-Za-z0-9]+(?:[-.,/][A-Za-z0-9]+)*", s)


def _sentences(block: str) -> list[str]:
    prot = re.sub(r"^\s*(\d+)\.\s+", r"\1<LISTDOT> ", block.strip())
    prot = re.sub(r"(\d)\.(\d)", r"\1<DOT>\2", prot)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[])", prot)
    return [p.replace("<LISTDOT>", ".").replace("<DOT>", ".").strip() for p in parts if p.strip()]


def _noun_clusters(masked: str) -> list[str]:
    s = re.sub(r"^(?:\d+[\.\)]|[-*•])\s+|^(?:WARNING|CAUTION|NOTE)\s*[:\-—]\s*", "", masked)
    found: list[str] = []
    for clause in re.split(r"[,:;()\[\].!?]", s):
        run: list[str] = []
        for tok in clause.strip().split():
            if tok == "TECH_NAME":
                run.append(tok)
                continue
            low = tok.lower().strip("\"'`")
            if (
                "-" in tok
                or any(c.isdigit() for c in tok)
                or not low.isalpha()
                or low in STOPWORDS
                or low.endswith("ly")
            ):
                if len(run) >= 4:
                    found.append(" ".join(run))
                run = []
            else:
                run.append(tok)
        if len(run) >= 4:
            found.append(" ".join(run))
    return [c for c in found if not all(t == "TECH_NAME" for t in c.split())]


def verify_ste_text(
    raw_text: str,
    default_mode: str = "procedural",
    technical_names: list[str] | None = None,
    technical_verbs: list[str] | None = None,
) -> dict:
    """Audit STE text for structural, lexical, noun-cluster, and safety-ordering violations."""
    text, auto_terms = _strip_frontmatter_and_fences(raw_text)
    declared_terms = list(technical_names or []) + list(technical_verbs or []) + auto_terms

    issues: list[dict[str, str]] = []
    stats: list[dict[str, object]] = []
    mode = default_mode.lower()

    body_lines = [
        ln.strip()
        for ln in text.strip().splitlines()
        if ln.strip() and not ln.strip().startswith(("#", "|"))
    ]
    if body_lines and re.match(r"^(?:WARNING|CAUTION)\b", body_lines[-1]):
        issues.append({
            "severity": "MAJOR",
            "rule": "Pre-Step Safety Alert",
            "detail": f"Trailing alert placed after steps instead of before: '{body_lines[-1][:80]}'",
        })

    blocks = [b for b in re.split(r"\n\s*\n", text.strip()) if b.strip()]
    for b_idx, block in enumerate(blocks, 1):
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue

        if len(lines) == 1 and lines[0].startswith("#"):
            hdr = lines[0].lower()
            if any(k in hdr for k in ("descript", "overview", "theory", "architecture")):
                mode = "descriptive"
            elif any(k in hdr for k in ("procedur", "step", "task", "install", "remov", "mainten")):
                mode = "procedural"
            continue

        if all(ln.startswith("|") for ln in lines):
            continue

        is_list = all(
            re.match(r"^(?:\d+[\.\)]|[-*•]|(?:WARNING|CAUTION|NOTE)\b)", ln)
            for ln in lines
        )

        for ln in lines:
            if (
                re.match(r"^\d+[\.\)]\s+", ln)
                and re.search(r"\b(?:WARNING|CAUTION)\s*:", ln)
                and not re.match(r"^\d+[\.\)]\s*(?:WARNING|CAUTION)\s*:", ln)
            ):
                issues.append({
                    "severity": "MAJOR",
                    "rule": "Pre-Step Safety Alert",
                    "detail": f"Block {b_idx}: inline post-action alert ('{ln[:80]}')",
                })
            if re.match(r"^NOTE\s*[:\-—]", ln, re.IGNORECASE) and re.search(
                r"\b(?:injury|death|lethal|electrocution|burn|do not|must not|damage|arcing)\b",
                ln,
                re.IGNORECASE,
            ):
                issues.append({
                    "severity": "MAJOR",
                    "rule": "NOTE Misuse",
                    "detail": f"Block {b_idx}: hazard or prohibition placed inside NOTE ('{ln[:80]}')",
                })

        if is_list and len(lines) > 1 and re.match(r"^(?:WARNING|CAUTION)\b", lines[-1]):
            prev_has_step = any(re.match(r"^\d+[\.\)]\s+", x) for x in lines[:-1])
            if prev_has_step:
                issues.append({
                    "severity": "MAJOR",
                    "rule": "Pre-Step Safety Alert",
                    "detail": f"Block {b_idx}: WARNING/CAUTION follows numbered step ('{lines[-1][:80]}')",
                })

        units = lines if is_list else [" ".join(ln for ln in lines if not ln.startswith("#"))]
        for unit in [u for u in units if u and not u.startswith("#")]:
            is_proc = (
                mode == "procedural"
                or bool(re.match(r"^(?:\d+[\.\)]\s+|(?:WARNING|CAUTION)\b)", unit))
            ) and not bool(re.match(r"^NOTE\b", unit))

            sents = _sentences(unit)
            if not is_list and len(sents) > 6:
                issues.append({
                    "severity": "MINOR",
                    "rule": "Paragraph Length (<=6 sentences)",
                    "detail": f"Block {b_idx} has {len(sents)} sentences (limit 6).",
                })

            for s in sents:
                if re.match(r"^(?:WARNING|CAUTION|NOTE)\s*:?$", s):
                    continue
                wc = len(_words(s))
                lim = 20 if is_proc else 25
                stats.append({"words": wc, "mode": "procedural" if is_proc else "descriptive"})
                if wc > lim:
                    issues.append({
                        "severity": "MINOR",
                        "rule": f"Sentence Length (<={lim} words)",
                        "detail": f"{wc} words (limit {lim}): '{s}'",
                    })

                masked = _mask_terms(s, declared_terms)
                for pat, rep in UNAPPROVED_PATTERNS:
                    m = re.search(pat, masked, re.IGNORECASE)
                    if m:
                        issues.append({
                            "severity": "MINOR",
                            "rule": "Controlled Vocabulary / POS",
                            "detail": f"'{m.group(0)}' -> prefer '{rep}' in '{s}'",
                        })

                if is_proc and not re.match(r"^(?:WARNING|CAUTION)\b", s):
                    pm = PASSIVE_RE.search(masked)
                    if pm:
                        issues.append({
                            "severity": "MAJOR",
                            "rule": "Active/Imperative Procedure",
                            "detail": f"Passive form '{pm.group(0)}' in procedural sentence '{s}'",
                        })

                for tok in re.findall(r"\b[A-Za-z]+ing\b", masked):
                    if tok.lower() not in SAFE_ING:
                        issues.append({
                            "severity": "MINOR",
                            "rule": "No Unapproved -ing Form",
                            "detail": f"'-ing' word '{tok}' outside declared Technical Names in '{s}'",
                        })

                for cl in _noun_clusters(masked):
                    issues.append({
                        "severity": "MINOR",
                        "rule": "Noun Cluster (<=3 words)",
                        "detail": f"4+ word cluster '{cl}' in '{s}'",
                    })

    uniq = list({(i["severity"], i["rule"], i["detail"]): i for i in issues}.values())
    return {
        "passed": len(uniq) == 0,
        "major_issues": sum(1 for i in uniq if i["severity"] == "MAJOR"),
        "minor_issues": sum(1 for i in uniq if i["severity"] == "MINOR"),
        "sentence_count": len(stats),
        "max_procedural_words": max((int(x["words"]) for x in stats if x["mode"] == "procedural"), default=0),
        "max_descriptive_words": max((int(x["words"]) for x in stats if x["mode"] == "descriptive"), default=0),
        "declared_terms_used": sorted(set(declared_terms)),
        "issues": uniq,
    }


def _parse_simple_frontmatter(md_text: str) -> tuple[dict[str, str], str] | None:
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", md_text, flags=re.DOTALL)
    if not m:
        return None
    fm_raw, body = m.group(1), m.group(2)
    keys: dict[str, str] = {}
    current_key: str | None = None
    for line in fm_raw.splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        if not line.startswith((" ", "\t")) and ":" in line:
            k, v = line.split(":", 1)
            current_key = k.strip()
            keys[current_key] = v.strip()
        elif current_key is not None:
            keys[current_key] = (keys[current_key] + "\n" + line.strip()).strip()
    return keys, body


def validate_plugin_directory(plugin_root: Path) -> dict:
    """Validate Claude Code plugin structure, manifest, skills, agents, and evals (--strict equivalent)."""
    errors: list[str] = []
    warnings: list[str] = []
    version = ""

    manifest_path = plugin_root / ".claude-plugin" / "plugin.json"
    if not manifest_path.is_file():
        errors.append("Missing .claude-plugin/plugin.json")
    else:
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"Invalid JSON in plugin.json: {exc}")
            manifest = {}

        name = manifest.get("name", "")
        if not re.match(r"^[a-z0-9]+(?:-[a-z0-9]+)*$", str(name)):
            errors.append(f"Manifest 'name' must be kebab-case, got: {name!r}")
        version = str(manifest.get("version", ""))
        if not re.match(r"^\d+\.\d+\.\d+$", version):
            errors.append(f"Manifest 'version' must be MAJOR.MINOR.PATCH, got: {version!r}")
        if not manifest.get("description"):
            warnings.append("Manifest missing 'description'")
        author = manifest.get("author")
        if not isinstance(author, dict) or not author.get("name"):
            warnings.append("Manifest missing 'author.name'")
        unknown_manifest = set(manifest.keys()) - ALLOWED_PLUGIN_MANIFEST_KEYS
        if unknown_manifest:
            warnings.append(f"Non-universal manifest keys under --strict: {sorted(unknown_manifest)}")

    # Ensure components are NOT nested inside .claude-plugin/
    for misplaced in ("skills", "agents", "commands", "hooks", "evals"):
        if (plugin_root / ".claude-plugin" / misplaced).exists():
            errors.append(f"Component folder '{misplaced}' must be at plugin root, not inside .claude-plugin/")

    # Validate skills/*/SKILL.md
    skill_files = sorted((plugin_root / "skills").glob("*/SKILL.md"))
    if not skill_files:
        errors.append("No skills/*/SKILL.md found")
    for sf in skill_files:
        raw = sf.read_text(encoding="utf-8")
        parsed = _parse_simple_frontmatter(raw)
        if not parsed:
            errors.append(f"{sf}: missing YAML frontmatter")
            continue
        fm, body = parsed
        unknown_fm = set(fm.keys()) - ALLOWED_SKILL_FRONTMATTER
        if unknown_fm:
            errors.append(f"{sf}: disallowed frontmatter keys {sorted(unknown_fm)}")
        if fm.get("name") != sf.parent.name:
            errors.append(f"{sf}: frontmatter name {fm.get('name')!r} != directory {sf.parent.name!r}")
        if not fm.get("description") or len(fm["description"].split()) < 20:
            warnings.append(f"{sf}: description too short for reliable triggering")
        if f'version: "{version}"' not in fm.get("metadata", "") and f"version: {version}" not in fm.get("metadata", ""):
            errors.append(f"{sf}: metadata.version must match the manifest version {version}")
        if len(raw.splitlines()) >= 500:
            warnings.append(f"{sf}: {len(raw.splitlines())} lines exceeds <500 line Progressive Disclosure target")

        # Verify all ${CLAUDE_SKILL_DIR}/... paths referenced in SKILL.md actually exist
        for rel_ref in re.findall(r"\$\{CLAUDE_SKILL_DIR\}/([A-Za-z0-9_./-]+)", body):
            target = sf.parent / rel_ref
            if not target.exists():
                errors.append(f"{sf}: broken ${{CLAUDE_SKILL_DIR}} reference '{rel_ref}'")

        # Verify skill-creator evals/evals.json if present
        evals_json = sf.parent / "evals" / "evals.json"
        if evals_json.is_file():
            data = json.loads(evals_json.read_text(encoding="utf-8"))
            if data.get("skill_name") != sf.parent.name:
                errors.append(f"{evals_json}: skill_name mismatch")
            for ev in data.get("evals", []):
                for fpath in ev.get("files", []):
                    if not (sf.parent / fpath).is_file():
                        errors.append(f"{evals_json}: missing fixture file '{fpath}'")

    # Validate agents/*.md
    for af in sorted((plugin_root / "agents").glob("*.md")):
        parsed = _parse_simple_frontmatter(af.read_text(encoding="utf-8"))
        if not parsed:
            errors.append(f"{af}: missing YAML frontmatter")
            continue
        fm, _ = parsed
        if not fm.get("name") or not fm.get("description"):
            errors.append(f"{af}: agent requires 'name' and 'description'")
        unknown_af = set(fm.keys()) - ALLOWED_AGENT_FRONTMATTER
        if unknown_af:
            errors.append(f"{af}: unknown agent frontmatter keys {sorted(unknown_af)}")

    # Validate native `claude plugin eval` case directories under <plugin_root>/evals/
    plugin_eval_dir = plugin_root / "evals"
    if plugin_eval_dir.is_dir():
        case_dirs = [d for d in sorted(plugin_eval_dir.iterdir()) if d.is_dir()]
        if not case_dirs:
            warnings.append("evals/ directory exists at plugin root but contains no case folders")
        for cdir in case_dirs:
            prompt_md = cdir / "prompt.md"
            if not prompt_md.is_file():
                errors.append(f"{cdir}: missing prompt.md")
            else:
                if not _parse_simple_frontmatter(prompt_md.read_text(encoding="utf-8")):
                    errors.append(f"{prompt_md}: missing YAML frontmatter")
            graders = sorted((cdir / "graders").glob("*.md"))
            if not graders:
                errors.append(f"{cdir}: missing graders/*.md")
            for gf in graders:
                g_parsed = _parse_simple_frontmatter(gf.read_text(encoding="utf-8"))
                if not g_parsed or "type" not in g_parsed[0]:
                    errors.append(f"{gf}: grader missing YAML frontmatter with 'type'")

    # Scan all files for secret or template placeholder leaks
    leak_pats = (
        "sk-" + r"[A-Za-z0-9]{20,}",
        "API_" + r"KEY\s*=",
        r"\bTO" + r"DO\b",
        r"\bFIX" + r"ME\b",
        "<IN" + "SERT_",
    )
    for file_path in plugin_root.rglob("*"):
        if file_path.is_file() and file_path.suffix in {".md", ".json", ".py", ".yaml", ".yml", ".txt"}:
            content = file_path.read_text(encoding="utf-8")
            for pat in leak_pats:
                if re.search(pat, content):
                    errors.append(f"{file_path.relative_to(plugin_root)}: matched leak pattern {pat}")

    return {
        "passed": len(errors) == 0 and len(warnings) == 0,
        "plugin_root": str(plugin_root),
        "version_checked": version,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ASD-STE100 text verifier and Claude plugin validator.")
    parser.add_argument("target", nargs="?", help="Markdown/text file or directory to audit")
    parser.add_argument("--stdin", action="store_true", help="Read text to audit from stdin")
    parser.add_argument("--mode", choices=["procedural", "descriptive"], default="procedural")
    parser.add_argument("--tn", default="", help="Comma-separated declared Technical Names")
    parser.add_argument("--tv", default="", help="Comma-separated declared Technical Verbs")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    parser.add_argument("--validate-plugin", metavar="PLUGIN_DIR", help="Validate a Claude Code plugin directory")
    args = parser.parse_args(argv)

    if args.validate_plugin:
        res = validate_plugin_directory(Path(args.validate_plugin))
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1

    tns = [x.strip() for x in args.tn.split(",") if x.strip()]
    tvs = [x.strip() for x in args.tv.split(",") if x.strip()]

    if args.stdin:
        res = verify_ste_text(sys.stdin.read(), default_mode=args.mode, technical_names=tns, technical_verbs=tvs)
        print(json.dumps(res, indent=2))
        return 0 if res["passed"] else 1

    if not args.target:
        parser.print_help()
        return 2

    target_path = Path(args.target)
    files = sorted(target_path.rglob("*.md")) if target_path.is_dir() else [target_path]
    overall_passed = True
    results = {}
    for fp in files:
        r = verify_ste_text(fp.read_text(encoding="utf-8"), default_mode=args.mode, technical_names=tns, technical_verbs=tvs)
        results[str(fp)] = r
        if not r["passed"]:
            overall_passed = False

    output = results[str(files[0])] if len(files) == 1 else {"passed": overall_passed, "files": results}
    if args.json or True:
        print(json.dumps(output, indent=2))
    return 0 if overall_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
