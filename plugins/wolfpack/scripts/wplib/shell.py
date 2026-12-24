"""A small, quote-aware reader for Bash commands, enough for policy checks.

It splits a command line into simple commands (at ; && || | & newlines, subshells, $( ) and backticks),
strips leading VAR=value assignments and wrappers (sudo, env, command, nohup, time, exec), and keeps
redirections apart. Heredoc bodies are cut out first and kept by index, so a commit message written
with a heredoc can still be read. It is best-effort: what it cannot read, it leaves alone.
"""
import re

HEREDOC = re.compile(r"<<-?[ \t]*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1([^\n]*)\n(.*?)\n[ \t]*\2[ \t]*(?=\n|$)", re.S)
SEPARATORS = {";", "&&", "||", "|", "|&", "&", "(", ")", "$(", "`"}
WRAPPERS = {"sudo", "env", "command", "nohup", "time", "exec", "builtin", "nice"}
ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
SUBST = re.compile(r"\$\(([^()]*)\)|`([^`]*)`")


class Command:
    __slots__ = ("argv", "redirects")

    def __init__(self, argv, redirects):
        self.argv = argv
        self.redirects = redirects  # [(operator, target)]

    @property
    def text(self):
        return " ".join(self.argv)

    def __repr__(self):
        return f"Command({self.argv!r}, {self.redirects!r})"


def strip_heredocs(cmd):
    bodies = []

    def cut(match):
        bodies.append(match.group(4))
        return f"__HEREDOC_{len(bodies) - 1}__{match.group(3)}"

    return HEREDOC.sub(cut, cmd), bodies


def tokenize(cmd):
    """Tokens as (kind, value): kind is word, op or redir."""
    tokens, buf, started = [], [], False
    i, n = 0, len(cmd)

    def flush():
        nonlocal buf, started
        if buf or started:
            tokens.append(("word", "".join(buf)))
        buf, started = [], False

    while i < n:
        c = cmd[i]
        if c == "\\" and i + 1 < n:
            if cmd[i + 1] != "\n":
                buf.append(cmd[i + 1])
                started = True
            i += 2
            continue
        if c == "'":
            j = cmd.find("'", i + 1)
            j = n if j < 0 else j
            buf.append(cmd[i + 1:j])
            started, i = True, j + 1
            continue
        if c == '"':
            j = i + 1
            while j < n and cmd[j] != '"':
                if cmd[j] == "\\" and j + 1 < n and cmd[j + 1] in '"\\$`':
                    buf.append(cmd[j + 1])
                    j += 2
                    continue
                buf.append(cmd[j])
                j += 1
            started, i = True, j + 1
            continue
        if c == "#" and not buf and not started:
            j = cmd.find("\n", i)
            i = n if j < 0 else j
            continue
        if c in " \t":
            flush()
            i += 1
            continue
        if c in "\n;":
            flush()
            tokens.append(("op", ";"))
            i += 1
            continue
        if c == "$" and cmd[i + 1:i + 2] == "(":
            flush()
            tokens.append(("op", "$("))
            i += 2
            continue
        if c in "()`":
            flush()
            tokens.append(("op", c))
            i += 1
            continue
        if c in "|&":
            two = cmd[i:i + 2]
            if c == "&" and cmd[i + 1:i + 2] == ">":
                flush()
                op = "&>>" if cmd[i:i + 3] == "&>>" else "&>"
                tokens.append(("redir", op))
                i += len(op)
                continue
            op = two if two in ("||", "&&", "|&") else c
            flush()
            tokens.append(("op", op))
            i += len(op)
            continue
        if c in "<>":
            if buf and "".join(buf).isdigit():
                buf = []
                started = False
            flush()
            m = re.match(r"<<<|<<|>>|>\||>&|<&|<>|>|<", cmd[i:])
            op = m.group(0)
            tokens.append(("redir", op))
            i += len(op)
            continue
        buf.append(c)
        started = True
        i += 1
    flush()
    return tokens


def _commands_from_tokens(tokens):
    out, argv, redirects = [], [], []
    pending_redir = None

    def close():
        nonlocal argv, redirects
        while argv and (ASSIGNMENT.match(argv[0]) or argv[0] in WRAPPERS):
            head = argv.pop(0)
            if head in ("sudo", "env", "nice"):
                while argv and argv[0].startswith("-"):
                    argv.pop(0)
        if argv or redirects:
            out.append(Command(argv, redirects))
        argv, redirects = [], []

    for kind, value in tokens:
        if kind == "op":
            pending_redir = None
            close()
        elif kind == "redir":
            pending_redir = value
        elif pending_redir:
            redirects.append((pending_redir, value))
            pending_redir = None
        else:
            argv.append(value)
    close()
    return out


def parse(cmd, depth=0):
    """Return (commands, heredoc_bodies)."""
    text, bodies = strip_heredocs(cmd or "")
    commands = _commands_from_tokens(tokenize(text))
    if depth < 2:
        # Command substitutions inside double quotes stay in one word; read them as commands too.
        for command in list(commands):
            for word in command.argv:
                for m in SUBST.finditer(word):
                    inner, _ = parse(m.group(1) or m.group(2) or "", depth + 1)
                    commands.extend(inner)
    return commands, bodies


def heredoc_text(value, bodies):
    """The heredoc body a word refers to (`$(cat __HEREDOC_0__)`), else the word itself."""
    m = re.search(r"__HEREDOC_(\d+)__", value or "")
    if m and int(m.group(1)) < len(bodies):
        return bodies[int(m.group(1))]
    return value


def git_args(argv):
    """For a git command, the subcommand and its arguments, skipping global options (-C dir, -c k=v)."""
    if not argv or argv[0] != "git":
        return None, []
    i = 1
    while i < len(argv) and argv[i].startswith("-"):
        i += 2 if argv[i] in ("-C", "-c", "--git-dir", "--work-tree", "--namespace") else 1
    if i >= len(argv):
        return None, []
    return argv[i], argv[i + 1:]
