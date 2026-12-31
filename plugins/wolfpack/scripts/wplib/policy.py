"""Policy as data: policy/default-policy.json, merged with an optional .wolfpack/policy.json.

evaluate() returns the strongest decision for one tool call: deny > ask > warn > allow. `warn` lets the
call run and adds a note (rules that will become `deny` once a pilot shows they do not block wrongly). Safety rules cannot be
disabled or loosened by the project file; convention rules can be disabled there, and are off when
profile.md sets the git discipline to `none`.
"""
import copy
import fnmatch
import json
import os
import re
import subprocess
from pathlib import Path

from . import gitfp, paths, profile, shell

WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
RANK = {"allow": 0, "warn": 1, "ask": 2, "deny": 3}
DEFAULT_FILE = paths.PLUGIN_ROOT / "policy" / "default-policy.json"
PROJECT_FILE = "policy.json"
FILE_WRITERS = {"rm", "mv", "cp", "tee", "truncate", "touch", "ln", "chmod", "install", "rsync"}


class Hit:
    __slots__ = ("rule", "decision", "reason")

    def __init__(self, rule, decision, reason):
        self.rule, self.decision, self.reason = rule, decision, reason

    def __repr__(self):
        return f"Hit({self.rule}, {self.decision})"


class Context:
    """Everything a rule may look at for one tool call."""

    def __init__(self, tool, tool_input, project=None, ledger=None, cwd=None, agent_id=None,
                 agent_type=None, merge="auto"):
        self.tool = tool
        self.input = tool_input or {}
        self.project = project            # paths.Project when inside a Wolfpack project, else None
        self.ledger = ledger or {}
        self.cwd = Path(cwd or os.getcwd())
        self.agent_id = agent_id
        self.agent_type = agent_type
        self.merge = merge
        self._commands = None

    @property
    def tainted(self):
        return bool(self.ledger.get("tainted"))

    @property
    def suspicious(self):
        """Web content in this session held text that addresses an AI assistant."""
        return bool(self.ledger.get("suspicious"))

    @property
    def command(self):
        return self.input.get("command", "") if self.tool == "Bash" else ""

    @property
    def commands(self):
        if self._commands is None:
            self._commands = shell.parse(self.command) if self.command else ([], [])
        return self._commands

    @property
    def target(self):
        """Absolute, resolved path a file tool writes to, or None."""
        raw = self.input.get("file_path") or self.input.get("notebook_path")
        if self.tool not in WRITE_TOOLS or not raw:
            return None
        return Path(os.path.realpath(os.path.join(str(self.cwd), os.path.expanduser(raw))))

    def rel(self, path):
        """Path relative to the project root, or None when outside it."""
        if not self.project or path is None:
            return None
        try:
            return path.relative_to(Path(os.path.realpath(self.project.root))).as_posix()
        except ValueError:
            return None

    def written_text(self):
        i = self.input
        if self.tool == "Write":
            return i.get("content", "")
        if self.tool == "Edit":
            return i.get("new_string", "")
        if self.tool == "MultiEdit":
            return "\n".join(e.get("new_string", "") for e in i.get("edits", []))
        if self.tool == "NotebookEdit":
            return i.get("new_source", "")
        return ""


# --- loading -------------------------------------------------------------------------

def load(project=None, issues=None):
    """The merged policy. Problems with the project file are appended to `issues` (a list of str)."""
    policy = json.loads(DEFAULT_FILE.read_text(encoding="utf-8"))
    if project is None:
        return policy
    override_path = project.wp / PROJECT_FILE
    if override_path.exists():
        try:
            override = json.loads(override_path.read_text(encoding="utf-8"))
            policy = merge(policy, override, issues)
        except (OSError, ValueError) as exc:
            if issues is not None:
                issues.append(f".wolfpack/policy.json ignored: {exc}")
    if git_depth(project) == "none":
        policy["rules"] = [r for r in policy["rules"] if not r["id"].startswith("git-")]
    return policy


def merge(policy, override, issues=None):
    policy = copy.deepcopy(policy)
    by_id = {r["id"]: r for r in policy["rules"]}
    for rid in override.get("disable", []):
        rule = by_id.get(rid)
        if rule and rule.get("kind") == "convention":
            policy["rules"].remove(rule)
        elif issues is not None:
            issues.append(f"policy.json: cannot disable '{rid}' (unknown or a safety rule)")
    for rule in override.get("rules", []):
        if rule.get("id") in by_id:
            base = by_id[rule["id"]]
            if RANK.get(_plain(rule.get("decision")), -1) >= RANK.get(_plain(base["decision"]), 0):
                base["decision"] = rule["decision"]
            elif issues is not None:
                issues.append(f"policy.json: cannot loosen '{rule['id']}'")
            continue
        policy["rules"].append(rule)
    policy["secrets"] = policy["secrets"] + list(override.get("secrets", []))
    return policy


def git_depth(project):
    return profile.depth(project, "git")


def _plain(decision):
    if not decision:
        return None
    return "ask" if decision.startswith("ask") else decision


# --- helpers -----------------------------------------------------------------------------

def match_glob(rel, pattern):
    if pattern.endswith("/**"):
        base = pattern[:-3]
        return rel == base or rel.startswith(base + "/")
    return fnmatch.fnmatchcase(rel, pattern)


def _git(ctx, *args):
    return _git_in(ctx.cwd, *args)


def _git_in(folder, *args):
    try:
        return subprocess.run([gitfp.GIT, *args], cwd=folder, capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None


def git_ignored(ctx, path):
    run = _git(ctx, "check-ignore", "-q", str(path))
    return run is not None and run.returncode == 0


def current_branch(ctx):
    run = _git(ctx, "rev-parse", "--abbrev-ref", "HEAD")
    return run.stdout.strip() if run is not None and run.returncode == 0 else None


def commit_message(argv, bodies):
    """First line of the message in `git commit` arguments, or None when it comes from elsewhere."""
    for i, arg in enumerate(argv):
        value = None
        if arg in ("-m", "--message") and i + 1 < len(argv):
            value = argv[i + 1]
        elif arg.startswith("--message="):
            value = arg.split("=", 1)[1]
        elif re.match(r"^-[a-zA-Z]*m$", arg) and i + 1 < len(argv):   # -am "msg"
            value = argv[i + 1]
        elif re.match(r"^-m.", arg):
            value = arg[2:]
        if value is not None:
            text = shell.heredoc_text(value, bodies)
            text = re.sub(r"^\$\(cat\s+", "", text.strip()).strip()
            return text.splitlines()[0].strip() if text.strip() else ""
    return None


def new_branches(argv):
    """Branch names a git command would create or rename to."""
    sub, args = shell.git_args(argv)
    if sub in ("checkout", "switch"):
        for i, a in enumerate(args):
            if a in ("-b", "-B", "-c", "-C", "--create", "--force-create") and i + 1 < len(args):
                return [args[i + 1]]
        return []
    if sub == "branch":
        if any(a in ("-m", "-M", "--move") for a in args):
            pos = [a for a in args if not a.startswith("-")]
            return pos[-1:] if pos else []
        listing = {"-d", "-D", "--delete", "-l", "--list", "-a", "-r", "--all", "-v", "-vv", "--show-current",
                   "--contains", "--merged", "--no-merged", "-u", "--set-upstream-to", "--unset-upstream",
                   "--edit-description", "-c", "-C", "--copy"}
        if any(a in listing or a.startswith("--set-upstream") or a.startswith("--format") for a in args):
            return []
        pos = [a for a in args if not a.startswith("-")]
        return pos[:1]
    if sub == "worktree" and args[:1] == ["add"]:
        for i, a in enumerate(args):
            if a in ("-b", "-B") and i + 1 < len(args):
                return [args[i + 1]]
    return []


def installed_copy(root):
    """True for a plugin installed under ~/.claude/plugins/; a --plugin-dir checkout is the developer's to edit."""
    parts = Path(root).parts
    return any(parts[i] == ".claude" and parts[i + 1] == "plugins" for i in range(len(parts) - 1))


def _under(path, root):
    try:
        Path(path).relative_to(root)
        return True
    except ValueError:
        return False


# --- checks: each returns a detail string when the rule applies, else None -------------------

def check_write_path(rule, ctx):
    target = ctx.target
    if target is None:
        return None
    for pattern in rule.get("paths", []):
        if pattern.startswith("${PLUGIN_ROOT}"):
            root = Path(os.path.realpath(paths.PLUGIN_ROOT))
            if installed_copy(root) and _under(target, root):
                return str(target)
            continue
        rel = ctx.rel(target)
        if rel is not None and match_glob(rel, pattern):
            return rel
    return None


def check_bash_writes(rule, ctx):
    commands, _ = ctx.commands
    for cmd in commands:
        if any("wolfpack.py" in a for a in cmd.argv):
            continue
        targets = [t for op, t in cmd.redirects if op.startswith(">") or op in ("&>", "&>>", "<>")]
        name = cmd.argv[0] if cmd.argv else ""
        if name in FILE_WRITERS or (name == "sed" and any(a.startswith("-i") for a in cmd.argv)) or name == "dd":
            targets += cmd.argv[1:]
        for target in targets:
            for pattern in rule.get("paths", []):
                if pattern in target:
                    return f"{name or 'redirect'} → {target}"
    return None


def check_greenfield(rule, ctx):
    if ctx.ledger.get("mode") != "discover":
        return None
    rel = ctx.rel(ctx.target)
    if rel is None:
        return None
    if rel.startswith(".wolfpack/") or rel.startswith("prototypes/"):
        return None
    return rel


def check_subagent_scope(rule, ctx):
    if not ctx.agent_id:
        return None
    rel = ctx.rel(ctx.target)
    if rel is None:
        return None
    own = rule.get("agents", {}).get(ctx.agent_type)
    if own:
        return None if rel.startswith(own) else f"{ctx.agent_type} may write only under {own} (tried {rel})"
    if rel.startswith(".wolfpack/") and not rel.startswith((".wolfpack/research/", ".wolfpack/reviews/",
                                                             ".wolfpack/reports/")):
        return rel
    return None


def check_task_scope(rule, ctx):
    """The builder writes outside its task's `Write only` globs (spec §6.3; a warning first)."""
    if ctx.agent_type != "wolfpack:builder":
        return None
    rel = ctx.rel(ctx.target)
    globs = (ctx.ledger.get("builder_task") or {}).get("write") or []
    if rel is None or not globs or rel.startswith(".wolfpack/reports/"):
        return None
    if any(match_glob(rel, g) for g in globs):
        return None
    return f"{rel}; task {ctx.ledger['builder_task'].get('task')} allows {', '.join(globs)}"


def check_frozen_tests(rule, ctx):
    """A write to the active slice's approved acceptance tests (a warning until the pilot; `wp next` sends any
    change to them back to the user in any case)."""
    rel = ctx.rel(ctx.target)
    if rel is None:
        return None
    for sid in [ctx.ledger.get("active_slice"), *(ctx.ledger.get("parallel") or [])]:
        frozen = ((ctx.ledger.get("slices") or {}).get(sid) or {}).get("frozen") if sid else None
        if frozen and any(match_glob(rel, g) for g in frozen.get("globs", [])):
            return rel
    return None


def outside_sandbox(project):
    """The profile's `outside-sandbox` commands (prefixes), or []."""
    value = (profile.read(project) or {"commands": {}})["commands"].get("outside-sandbox") or ""
    return [c.strip().strip("`") for c in value.split(",") if c.strip()]


def check_outside_sandbox(rule, ctx):
    """The builder runs a command the profile says only works outside the sandbox: it would fail and cost a turn."""
    if ctx.agent_type != "wolfpack:builder" or not ctx.project:
        return None
    prefixes = outside_sandbox(ctx.project)
    commands, _ = ctx.commands
    for cmd in commands:
        if any(cmd.text == p or cmd.text.startswith(p + " ") for p in prefixes):
            return cmd.text[:120]
    return None


def check_lead_scope(rule, ctx):
    """The main thread (no agent_id) writes outside .wolfpack/ (spec §3.1; a warning until the pilot)."""
    if ctx.agent_id:
        return None
    rel = ctx.rel(ctx.target)
    if rel is None or rel.startswith(".wolfpack/") or any(match_glob(rel, g) for g in rule.get("except", [])):
        return None
    return rel


def check_secrets(rule, ctx, policy):
    text = ctx.written_text()
    if not text:
        return None
    for pattern in policy.get("secrets", []):
        m = re.search(pattern, text)
        if m:
            if ctx.target is not None and git_ignored(ctx, ctx.target):
                return None
            return f"pattern {pattern[:24]}… in {ctx.rel(ctx.target) or ctx.target}"
    return None


def check_git_commit(rule, ctx, policy):
    commands, bodies = ctx.commands
    conf = policy.get("commit", {})
    types = "|".join(conf.get("types", []))
    good = re.compile(rf"^(?:{types})(?:\([^()\s][^()]*\))?!?: \S")
    skip = re.compile(conf.get("skip", "^$"))
    for cmd in commands:
        sub, args = shell.git_args(cmd.argv)
        if sub != "commit":
            continue
        first = commit_message(args, bodies)
        if not first or skip.match(first):
            continue
        if not good.match(first):
            return f"message: {first[:80]!r}"
    return None


def check_git_branch(rule, ctx, policy):
    commands, _ = ctx.commands
    pattern = re.compile(policy.get("branch", ".*"))
    for cmd in commands:
        for name in new_branches(cmd.argv):
            if not pattern.match(name):
                return f"branch: {name!r}"
    return None


def check_push_main(rule, ctx, policy):
    commands, _ = ctx.commands
    mains = set(policy.get("main_branches", ["main", "master"]))
    for cmd in commands:
        sub, args = shell.git_args(cmd.argv)
        if sub != "push":
            continue
        if any(a in ("--all", "--mirror") for a in args):
            return "push --all/--mirror"
        positional = [a for a in args if not a.startswith("-")]
        refspecs = positional[1:]
        if refspecs:
            for spec in refspecs:
                dest = spec.lstrip("+").split(":")[-1].replace("refs/heads/", "")
                if dest in mains or (dest == "HEAD" and current_branch(ctx) in mains):
                    return f"push to {dest}"
        elif current_branch(ctx) in mains:
            return f"push from {current_branch(ctx)}"
    return None


def _short_flags(args):
    return "".join(a[1:] for a in args if a.startswith("-") and not a.startswith("--"))


def _git_calls(ctx):
    """(command, subcommand, arguments, folder) of each git call, following `cd` and `git -C`. The folder is None
    when the command does not show it."""
    cwd = str(ctx.cwd)
    for cmd in ctx.commands[0]:
        if cmd.argv[:1] == ["cd"]:
            target = _expand(cmd.argv[1]) if len(cmd.argv) > 1 else os.path.expanduser("~")
            cwd = None if target is None or cwd is None or target == "-" else os.path.join(cwd, target)
            continue
        sub, args = shell.git_args(cmd.argv)
        if sub is None:
            continue
        where = cwd
        head = cmd.argv[1:len(cmd.argv) - len(args) - 1]
        for i, arg in enumerate(head):
            if arg.startswith(("--git-dir", "--work-tree")):
                where = None
            elif arg == "-C" and i + 1 < len(head):
                folder = _expand(head[i + 1])
                where = None if folder is None or where is None else os.path.join(where, folder)
        yield cmd, sub, args, where


def check_broken_chain(rule, ctx):
    """A push of a receipt chain that is broken and that `wp chain --repair` can repair."""
    if not any(sub == "push" for _, sub, _, _ in _git_calls(ctx)):
        return None
    from . import merging, receipts
    ok, problem = receipts.verify_chain(ctx.project)
    return None if ok or merging.plan_repair(ctx.project)[2] else problem


def check_discard(rule, ctx):
    """git commands that throw away uncommitted work, which no commit can bring back. When git says that there
    is no such work, nothing can be lost and the command passes."""
    popped = False
    for cmd, sub, args, where in _git_calls(ctx):
        hit = False
        if sub == "reset":
            hit = "--hard" in args
        elif sub == "checkout":
            hit = "--" in args or "." in args or "-f" in args or "--force" in args
        elif sub == "restore":
            staged_only = ("--staged" in args or "-S" in args) and not ("--worktree" in args or "-W" in args)
            hit = not staged_only
        elif sub == "clean":
            dry = "--dry-run" in args or "n" in _short_flags(args)
            hit = not dry and ("--force" in args or "f" in _short_flags(args))
        elif sub == "stash":
            hit = args[:1] in (["drop"], ["clear"])
            popped = popped or args[:1] in (["pop"], ["apply"])  # the tree is not what git shows now
        elif sub == "switch":
            hit = any(a in ("--discard-changes", "-f", "--force") for a in args)
        if "--ours" in args or "--theirs" in args:  # a choice between the two sides of a conflict
            hit = False
        if hit and (popped or not _nothing_to_lose(sub, args, where)):
            return cmd.text[:120]
    return None


def _nothing_to_lose(sub, args, where):
    """True when git confirms that this command removes no uncommitted work."""
    if where is None:
        return False
    if sub in ("clean", "stash"):
        run = _git_in(where, "clean", "-n", *args) if sub == "clean" else _git_in(where, "stash", "list")
        return run is not None and run.returncode == 0 and not run.stdout.strip()
    named = [a for a in args if not a.startswith("-")]
    source = any(a.startswith(("-s", "--source")) for a in args)
    scope = []
    if sub == "reset":
        keeps_untracked = named in ([], ["HEAD"])
    elif sub == "restore":
        keeps_untracked, scope = not source, [] if source else named
    elif sub == "checkout" and not ("-f" in args or "--force" in args):
        before = args[:args.index("--")] if "--" in args else []
        scope = args[args.index("--") + 1:] if "--" in args else ["."]
        keeps_untracked = not before and (named == ["."] or "--" in args)
    else:
        keeps_untracked = False  # another commit's files can replace untracked ones
    run = _git_in(where, "--no-optional-locks", "status", "--porcelain", *(["--", *scope] if scope else []))
    if run is None or run.returncode != 0:
        return False
    return not [line for line in run.stdout.splitlines() if not (keeps_untracked and line.startswith("??"))]


def check_force_push(rule, ctx, policy):
    """A force-push, unless it cannot lose work: `--force-with-lease` to a named branch other than main, whose
    commits on the remote are already part of main (its pull request was merged, also as a squash)."""
    fetched = False
    for _, sub, args, where in _git_calls(ctx):
        fetched = fetched or sub in ("fetch", "pull", "remote")
        if sub != "push":
            continue
        lease = [a for a in args if a.startswith("--force-with-lease")]
        named = [a for a in args if not a.startswith("-")]
        plain = "--force" in args or "f" in _short_flags(args) or any(a.startswith("+") for a in named)
        if not lease and not plain:
            continue
        problem = _force_push_problem(plain, lease, named, fetched, where, policy.get("main_branches", ["main"]))
        if problem:
            return problem
    return None


def _force_push_problem(plain, lease, named, fetched, where, mains):
    if plain:
        return "plain force overwrites also what you have not seen"
    if len(named) < 2 or where is None:
        return "the command does not name the remote and the branch"
    if fetched:  # the lease compares with the last fetch, so a fetch in the same command makes it worthless
        return "run the fetch as its own command first"
    remote, *specs = named
    for spec in specs:
        branch = spec.split(":")[-1].removeprefix("refs/heads/")
        if branch in mains or branch == "HEAD":
            return f"the target is {branch}"
        if any(a.startswith("--force-with-lease=") and a != f"--force-with-lease={branch}" for a in lease):
            return "use the plain form of --force-with-lease"
        tip = f"refs/remotes/{remote}/{branch}"
        if not any(_contained(where, tip, f"refs/remotes/{remote}/{main}") for main in mains):
            return f"{remote}/{branch} is not fetched, or has work that is not in main"
    return None


def _contained(where, tip, main):
    """True when a merge of `tip` into `main` would change nothing."""
    tree = _git_in(where, "rev-parse", "--verify", "-q", f"{main}^{{tree}}")
    if tree is None or tree.returncode != 0:
        return False
    merged = _git_in(where, "merge-tree", "--write-tree", main, tip)
    return merged is not None and merged.returncode == 0 and merged.stdout.split() == tree.stdout.split()


def check_ci_merge(rule, ctx, policy):
    """A merge or a push to main that brings a change to the files that decide CI."""
    folder = str(ctx.cwd)
    if not re.search(r"^mcp__.*merge_pull_request$", ctx.tool):
        merges = [c for c in ctx.commands[0] if re.search(r"^(gh pr|glab mr) merge\b", c.text)]
        if not merges and not check_push_main(rule, ctx, policy):
            return None
        folder = next((w for _, _, _, w in _git_calls(ctx) if w), folder)
    for main in policy.get("main_branches", ["main"]):
        run = _git_in(folder, "diff", "--name-only", f"refs/remotes/origin/{main}...HEAD")
        if run is not None and run.returncode == 0:
            return next((f for f in run.stdout.splitlines()
                         if any(match_glob(f, p) for p in rule.get("paths", []))), None)
    return None


def check_discard_state(rule, ctx):
    """git commands that throw away Wolfpack's own records by path. In a conflict, --ours and --theirs are a
    choice between two versions, so they pass."""
    commands, _ = ctx.commands
    for cmd in commands:
        sub, args = shell.git_args(cmd.argv)
        if sub == "restore":
            hit = not ("--staged" in args or "-S" in args) or "--worktree" in args or "-W" in args
        elif sub == "clean":
            hit = "--force" in args or "f" in _short_flags(args)
            hit = hit and not ("--dry-run" in args or "n" in _short_flags(args))
        else:
            hit = sub == "checkout"
        if not hit or "--ours" in args or "--theirs" in args:
            continue
        for arg in args:
            if not arg.startswith("-") and any(p in arg for p in rule.get("paths", [])):
                return cmd.text[:120]
    return None


ENV_READERS = {"cat", "head", "tail", "less", "more", "grep", "egrep", "rg", "awk", "cut", "sort",
               "strings", "xxd", "od", "base64", "bat", "nl", "tac", "sed", "jq", "env", "cp", "scp", "curl"}
_ENV_FILE = re.compile(r"(^|/)\.env(\.[A-Za-z0-9_-]+)?\*?$")
_ENV_SAFE = re.compile(r"\.(example|sample|template|dist|defaults)$")


def check_env_read(rule, ctx):
    """A shell command prints or sends a .env file: Read deny rules do not see `cat .env`. What prints no value
    passes: `source .env`, `cut -d= -f1 .env` (the names), `grep -q`, and a copy to another .env file."""
    commands, _ = ctx.commands
    for cmd in commands:
        if not cmd.argv or cmd.argv[0] not in ENV_READERS:
            continue
        if cmd.argv[0] == "sed" and any(a.startswith("-i") for a in cmd.argv):
            continue  # an edit, not a read; the secrets rule covers what it writes
        flags = [a for a in cmd.argv[1:] if a.startswith("-")]
        if cmd.argv[0] == "cut" and flags == ["-d=", "-f1"] or cmd.argv[0] in ("grep", "egrep") and "-q" in flags:
            continue
        if cmd.argv[0] == "cp" and _ENV_FILE.search(cmd.argv[-1]):
            continue
        targets = [a.split("=", 1)[1] if a.startswith("-") else a for a in cmd.argv[1:]
                   if not a.startswith("-") or "=" in a]
        targets += [t for op, t in cmd.redirects if op == "<"]
        for target in targets:
            if "@" in target and cmd.argv[0] == "curl":
                target = target.split("@", 1)[1]  # curl -d @.env
            if _ENV_FILE.search(target) and not _ENV_SAFE.search(target):
                return f"{cmd.argv[0]} {target}"
    return None


_KNOWN_VARS = re.compile(r"\$(?:\{(TMPDIR|HOME)\}|(TMPDIR|HOME)\b)")


def _expand(word):
    """A path word with $TMPDIR, $HOME and ~ expanded from this environment; None when it cannot be resolved
    (another variable, a command substitution, or $TMPDIR unset: the shell would make it `/…`)."""
    def var(m):
        name = m.group(1) or m.group(2)
        if not os.environ.get(name):
            raise KeyError(name)
        return os.environ[name]
    try:
        word = _KNOWN_VARS.sub(var, word)
    except KeyError:
        return None
    if "$" in word or "`" in word:
        return None
    return os.path.expanduser(word)


def temp_roots():
    """The system temp folders. A recursive delete strictly inside one cannot touch the user's work."""
    import tempfile
    roots = {"/tmp", tempfile.gettempdir()} | ({os.environ["TMPDIR"]} if os.environ.get("TMPDIR") else set())
    return {Path(os.path.realpath(r)) for r in roots}


def _in_temp(full):
    return any(full != r and _under(full, r) for r in temp_roots())


def _rm_targets(ctx):
    """[(word, absolute path)] of each `rm -r` in the command, following `cd`. The path is None when it cannot be
    told from the command alone (a variable, a substitution, an unknown `cd`)."""
    out = []
    commands, _ = ctx.commands
    cwd = str(ctx.cwd)
    for cmd in commands:
        if not cmd.argv:
            continue
        if cmd.argv[0] == "cd":
            target = _expand(cmd.argv[1]) if len(cmd.argv) > 1 else os.path.expanduser("~")
            cwd = None if target is None or cwd is None or target == "-" else os.path.join(cwd, target)
            continue
        if cmd.argv[0] != "rm":
            continue
        flags = [a for a in cmd.argv[1:] if a.startswith("-") and a != "-"]
        recursive = any(a == "--recursive" or (not a.startswith("--") and ("r" in a or "R" in a)) for a in flags)
        if not recursive:
            continue
        for arg in (a for a in cmd.argv[1:] if not a.startswith("-")):
            path = _expand(arg)
            if path is None or cwd is None and not os.path.isabs(path):
                out.append((arg, None))
            else:
                out.append((arg, Path(os.path.realpath(os.path.join(cwd or "/", path)))))
    return out


def check_rm_outside(rule, ctx):
    """`rm -r` outside the project; with `allow_temp`, temp folders are fine."""
    root = Path(os.path.realpath(ctx.project.root))
    temp_ok = rule.get("allow_temp") and not _in_temp(root)  # a project inside temp: its neighbours are work
    for arg, full in _rm_targets(ctx):
        if full is None or temp_ok and _in_temp(full):
            continue
        if full == root or not _under(full, root):
            return f"rm -r {arg}"
    return None


def check_rm_unclear(rule, ctx):
    """`rm -r` of a place the command does not show. Claude can write the path out, so nobody has to be asked."""
    return next((f"rm -r {arg}" for arg, full in _rm_targets(ctx) if full is None), None)


def shape(ctx):
    """A call's form without its arguments, for the feedback report: `curl -s · python3 -c`, `rm -rf temp/…`.
    Paths become a place (project, temp, home, a top folder); no file name, URL or value is kept."""
    if ctx.tool != "Bash":
        return ctx.tool
    root = Path(os.path.realpath(ctx.project.root)) if ctx.project else None
    words = []
    for cmd in ctx.commands[0][:6]:
        if not cmd.argv:
            continue
        flags = [a for a in cmd.argv[1:] if re.fullmatch(r"-[A-Za-z]{1,4}", a)][:2]
        word = " ".join([os.path.basename(cmd.argv[0])[:20], *flags])
        if cmd.argv[0] == "rm":
            target = next((a for a in cmd.argv[1:] if not a.startswith("-")), "")
            word += " " + _place(target, root, ctx.cwd)
        words.append(word)
    return " · ".join(words)[:120]


def _place(word, root, cwd):
    m = re.match(r"\$\{?(\w+)", word)
    if m:
        return f"${m.group(1)}/…"
    full = Path(os.path.realpath(os.path.join(str(cwd), os.path.expanduser(word))))
    if root and _under(full, root):
        return "project/…"
    if _in_temp(full):
        return "temp/…"
    if _under(full, Path(os.path.realpath(os.path.expanduser("~")))):
        return "~/…"
    return "/" + (full.parts[1] if len(full.parts) > 1 else "") + "/…"


_LOCAL_URL = re.compile(r"^(https?://)?(localhost|127\.0\.0\.1|\[::1\])(:\d+)?([/?]|$)")
_OTHER_HOST = re.compile(r"://|^[\w-]+(\.[\w-]+)+(:\d+)?(/|$)")


def _only_local(argv):
    """The request goes to this machine: a local URL, and nothing that could be another host, proxy or config."""
    if any(a.startswith(("-x", "--proxy", "--preproxy", "-K", "--config", "--connect-to", "--resolve", "-L", "--location"))
           for a in argv):
        return False
    rest = [a for a in argv[1:] if not _LOCAL_URL.search(a)]
    return len(rest) < len(argv) - 1 and not any(_OTHER_HOST.search(a) for a in rest)


def check_bash_regex(rule, ctx):
    for pattern in rule.get("tools", []):
        if re.search(pattern, ctx.tool):
            return ctx.tool
    commands, _ = ctx.commands
    for cmd in commands:
        text = cmd.text
        if rule.get("allow_local") and _only_local(cmd.argv):
            continue
        for pattern in rule.get("patterns", []):
            if re.search(pattern, text):
                return text[:120]
    return None


def check_raw_regex(rule, ctx):
    hay = ctx.command or ctx.input.get("url", "")
    for pattern in rule.get("patterns", []):
        if re.search(pattern, hay):
            return hay[:120]
    return None


CHECKS = {
    "write-path": check_write_path,
    "bash-writes": check_bash_writes,
    "greenfield": check_greenfield,
    "subagent-scope": check_subagent_scope,
    "task-scope": check_task_scope,
    "lead-scope": check_lead_scope,
    "outside-sandbox": check_outside_sandbox,
    "frozen-tests": check_frozen_tests,
    "secrets": check_secrets,
    "git-commit": check_git_commit,
    "git-branch": check_git_branch,
    "push-main": check_push_main,
    "rm-outside": check_rm_outside,
    "rm-unclear": check_rm_unclear,
    "force-push": check_force_push,
    "ci-merge": check_ci_merge,
    "broken-chain": check_broken_chain,
    "discard": check_discard,
    "discard-state": check_discard_state,
    "env-read": check_env_read,
    "bash-regex": check_bash_regex,
    "raw-regex": check_raw_regex,
}
NEEDS_POLICY = {"secrets", "git-commit", "git-branch", "push-main", "force-push", "ci-merge"}


def resolve(rule, ctx):
    """The rule's decision for this context, or None when it does not apply."""
    decision = rule.get("decision", "deny")
    if decision == "ask-unless-merge-auto":
        return "ask" if ctx.merge != "auto" or ctx.suspicious else None
    if decision == "ask-when-tainted":
        return "ask" if ctx.tainted else None
    return decision


ASK_CHARS = 200  # about six lines on a phone; the app cuts a longer command


def hides_its_risk(ctx):
    """True for a long command of several parts: the user who is asked about it may not see the risky one."""
    parts = [c for c in ctx.commands[0] if c.argv[:1] != ["cd"]]
    return len(parts) > 1 and len(ctx.command) > ASK_CHARS


def evaluate(policy, ctx):
    """All hits for this call, strongest first."""
    hits = []
    for rule in policy["rules"]:
        if rule.get("scope") != "global" and ctx.project is None:
            continue
        fn = CHECKS.get(rule.get("check"))
        if fn is None:
            continue
        detail = fn(rule, ctx, policy) if rule["check"] in NEEDS_POLICY else fn(rule, ctx)
        if detail is None:
            continue
        decision = resolve(rule, ctx)
        if decision is None or decision == "allow":
            continue
        hits.append(Hit(rule["id"], decision, f"{rule['reason']} ({detail})"))
    hits.sort(key=lambda h: -RANK[h.decision])
    return hits
