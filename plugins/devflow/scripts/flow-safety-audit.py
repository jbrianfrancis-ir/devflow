#!/usr/bin/env python3
"""Heuristic safety checks over a repo's tree. Backs `/flow-audit --safety`.

    python3 flow-safety-audit.py [--root DIR] [--strict]

One finding per line, `file:line  CHECK-ID  message`, then a count line. Checks
(guard patterns and fixes: references/safety-checks.md):
  S1-TESTDB      test config whose DB host is not local or a container (or, on the SP
                 SQL host, whose database is not run-named)
  S2-RM-GUARD    recursive delete on a variable target without ${VAR:?}
  S2-SET-U       shell script that does that without `set -u`
  S2-REALPATH    recursive delete on a variable with no realpath / inside-root check
  S4-CI-AGENT    workflow runs an AI agent on an untrusted trigger with secrets or write token
  S5-NO-WARNING  script that drops/destroys/resets/deploys and prints no `WARNING:` line
S3 (prose-only rules) needs judgment and lives in the skill.

Heuristics, not proof: a hit is a lead to read, a miss proves nothing. Reports DB
host and database names only, never a connection string. `.env*` files are never
opened and nothing here looks for secrets. Read-only. Exit 0 (advisory); with
--strict, 1 when anything was found; 2 when the root is not a directory. Stdlib only.
"""

import argparse
import os
import re
import sys

SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".tox", "bin", "obj", "dist"}
MAX_BYTES = 1_000_000

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1", "0.0.0.0", "host.docker.internal", "(localdb)", "(local)", "."}
SP_SQL_HOST = "special-projects.database.windows.net"  # SP apps only: per-run DBs on the shared SP instance
ADO_DB = re.compile(r"(?:^|[;'\"\s])(?:Initial Catalog|Database)\s*=\s*([^;'\"]*)", re.I)
DENIED_DB_TOKENS = {"prod", "production", "prd", "live", "shared"}
RUNY_DB_TOKENS = {"test", "tests", "tmp", "temp", "scratch", "ephemeral", "e2e", "ci", "run"}
PLACEHOLDER_CHARS = set("${%<")
URL_HOST = re.compile(r"\b(?:postgres(?:ql)?|mysql|mariadb|mongodb(?:\+srv)?|redis|sqlserver|mssql|cockroachdb)"
                      r"://(?:[^/\s'\"]*@)?(\[[^\]]+\]|[^@:/?\s'\",;]+)", re.I)
# ADO.NET-style keys only inside a string (after a quote or `;`), so `host = os.environ[...]` is not read.
ADO_HOST = re.compile(r"[;'\"]\s*(?:Server|Host|Data Source|Address|Addr)\s*=\s*(?:tcp:)?([^;,'\"\s]+)", re.I)
TEST_CONFIG = re.compile(r"(^|/)(appsettings\.Test\w*\.json|conftest\.py|pytest\.ini|"
                         r"(jest|vitest)\.(config|setup)\.\w+|(docker-)?compose[\w.-]*test[\w.-]*\.ya?ml|"
                         r"[\w.-]*(setup|global-setup|fixtures?)[\w.-]*\.(py|[cm]?[jt]s|json|ya?ml))$", re.I)
TEST_DIR = re.compile(r"(^|/)(tests?|__tests__|spec|fixtures?)/", re.I)

SHELL_EXT = (".sh", ".bash", ".zsh")
RM_SHELL = re.compile(r"\brm\s+(?:-[a-zA-Z]*[rR][a-zA-Z]*|--recursive)\b[^\n;&|]*")
SHELL_VAR = re.compile(r"\$\{(\w+)(:\?)?[^}]*\}|\$(\w+)")
RM_OTHER = re.compile(r"\b(?:rmtree|rimraf|rimraf\.sync)\(\s*(?!['\"`])([^)\n]+)|Remove-Item\b[^\n]*-Recurse[^\n]*\$\w+", re.I)
# Value names in a delete's argument: `sys.argv[1]` -> argv, `os.path.join(root, n)` -> root, n.
ARG_NAME = re.compile(r"\b[A-Za-z_]\w*\b(?!\s*[.(])")
SET_U = re.compile(r"^[ \t]*set[ \t]+(?:[^\n#]*[ \t])?(?:-[a-zA-Z]*u[a-zA-Z]*|-o[ \t]+nounset)\b", re.M)
GUARD_WINDOW = 15  # lines before a delete that may hold its inside-root check
INSIDE_ROOT = re.compile(r"realpath|readlink -f|is_relative_to|commonpath|\.resolve\(|Resolve-Path|GetFullPath|path\.resolve")

SQL_NAME = r"(?:\w+|\"[^\"\n]+\"|\[[^\]\n]+\]|`[^`\n]+`)"  # users, "Order Items", [dbo], `db`
# TRUNCATE: any case with TABLE; bare TRUNCATE only in upper case, so prose like "truncate long lines" stays quiet.
TRUNCATE = rf"(?:(?-i:TRUNCATE)\s+(?:TABLE\s+)?|TRUNCATE\s+TABLE\s+){SQL_NAME}(?:\.{SQL_NAME})*"
HAZARD = re.compile(r"\b(DROP\s+(TABLE|DATABASE|SCHEMA)|dropdb|terraform\s+destroy|"
                    r"(az|azd)\s+(group\s+delete|down)|migrate\s+reset|db\s+reset|database\s+drop|"
                    rf"kubectl\s+delete|helm\s+uninstall|flushall)\b|\b{TRUNCATE}", re.I)
HAZARD_NAME = re.compile(r"(deploy|reset|teardown|destroy|drop|nuke)[\w.-]*\.(sh|bash|ps1|py)$", re.I)
SCRIPT_EXT = SHELL_EXT + (".ps1", ".py")

UNTRUSTED = ("pull_request_target", "issue_comment", "pull_request_review_comment", "issues",
             "discussion", "discussion_comment", "workflow_run")
AGENT = re.compile(r"uses:\s*['\"]?(anthropics/|openai/codex|[\w.-]+/[\w.-]*(claude|codex|copilot|aider|cursor))"
                   r"|\bclaude\s+(-p|--print)\b|\bcodex\s+exec\b|\baider\s+--", re.I)
WRITE_PERM = re.compile(r"write-all|^\s*[\w-]+:\s*write\b", re.M)
SECRET_EXPR = re.compile(r"secrets\.(\w+)")


def lineno(text, pos):
    return text.count("\n", 0, pos) + 1


def compose_services(files):
    names = set()
    for rel, text in files:
        if re.search(r"(^|/)(docker-)?compose[\w.-]*\.ya?ml$", rel):
            block = re.search(r"^services:\s*\n((?:[ \t]+.*\n|\s*\n)*)", text, re.M)
            if block:
                names |= set(re.findall(r"^ {2}([\w.-]+):", block.group(1), re.M))
    return names


def normalize_host(host):
    return host.split("\\")[0].strip("[]").lower()  # SQL Server `host\INSTANCE` (JSON `\\`): judge the host part


def is_local(host, services):
    h = normalize_host(host)
    return (h in LOCAL_HOSTS or h.startswith("127.") or h in services
            or "testcontainers" in h or h.startswith(("$", "{", "%")) or "memory" in h
            or h.endswith((".db", ".sqlite", ".sqlite3")))


def quoted_segment(text, pos):
    """The connection string around `pos`: between the nearest quotes on its line, else the whole line."""
    line_start = text.rfind("\n", 0, pos) + 1
    line_end = text.find("\n", pos)
    if line_end == -1:
        line_end = len(text)
    before = max(text.rfind("'", line_start, pos), text.rfind('"', line_start, pos))
    after = [i for i in (text.find("'", pos, line_end), text.find('"', pos, line_end)) if i != -1]
    start = before + 1 if before != -1 else line_start
    end = min(after) if after else line_end
    return text[start:end]


def ado_db_names(text, host_start):
    # Every Database / Initial Catalog key: SqlClient treats them as synonyms and uses the last one.
    # An empty or quoted value reads as "" and is judged (not isolated), never dropped.
    return [m.group(1).strip() for m in ADO_DB.finditer(quoted_segment(text, host_start))]


def url_db_names(text, host_end):
    rest = text[host_end:]
    stop = re.search(r"[\s'\"]", rest)
    if stop:
        rest = rest[:stop.start()]
    m = re.match(r":\d+", rest)
    if m:
        rest = rest[m.end():]
    # Judge all: in a `sqlserver://` URL the path can be an instance and `database=` the real database;
    # the driver uses the last `database`/`databaseName` key.
    path = re.match(r"/([^/?#;\s'\"]+)", rest)
    params = re.finditer(r"[?&;]database(?:Name)?=([^&;#\s'\"]+)", rest, re.I)
    return [m.group(1) for m in ([path] if path else []) + list(params)]


def tokenize_db_name(name):
    s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
    s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", s)
    coarse = [t.lower() for t in re.split(r"[^A-Za-z0-9]+", s) if t]  # also splits at `$ { % <` placeholders
    return coarse + [f for t in coarse for f in re.findall(r"[a-z]+|\d+", t)]  # `prod2` -> prod; `e2e` kept above


def has_run_unique_part(name):
    if re.search(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}", name):
        return True
    for m in re.finditer(r"[0-9a-fA-F]{8,}", name):
        if re.search(r"\d", m.group(0)):
            return True
    return bool(re.search(r"\d{6,}", name))


def is_isolated_db(name):
    tokens = tokenize_db_name(name)
    if any(t in DENIED_DB_TOKENS for t in tokens):
        return False
    if any(c in PLACEHOLDER_CHARS for c in name):
        return True
    return any(t in RUNY_DB_TOKENS for t in tokens) and has_run_unique_part(name)


def check_testdb(rel, text, services, out):
    if not (TEST_CONFIG.search(rel) or (TEST_DIR.search(rel) and rel.endswith((".json", ".yml", ".yaml", ".ini", ".toml")))):
        return
    for rx in (URL_HOST, ADO_HOST):
        for m in rx.finditer(text):
            host = m.group(1)
            if is_local(host, services):
                continue
            if normalize_host(host) == SP_SQL_HOST:
                names = url_db_names(text, m.end(1)) if rx is URL_HOST else ado_db_names(text, m.start(1))
                db = next((n for n in names if not is_isolated_db(n)), None)
                if not names or db == "":
                    out.append((rel, lineno(text, m.start()), "S1-TESTDB",
                                f"test DB host '{host}' has no database name; use a run-named database on the "
                                "SP instance or a local/container DB"))
                elif db is not None:
                    out.append((rel, lineno(text, m.start()), "S1-TESTDB",
                                f"test DB host '{host}' database '{db}' is not an isolated per-run database; "
                                "use a run-named database on the SP instance or a local/container DB"))
                continue
            out.append((rel, lineno(text, m.start()), "S1-TESTDB",
                        f"test DB host '{host}' is not local or a container; point tests at a local/"
                        "container DB and abort test setup when the host is not local"))


def check_rm(rel, text, out):
    shell = rel.endswith(SHELL_EXT) or text.startswith(("#!/bin/sh", "#!/bin/bash", "#!/usr/bin/env bash", "#!/usr/bin/env sh"))
    hits = []  # (offset, names in the delete target)
    if shell:
        for m in RM_SHELL.finditer(text):
            names = [braced or bare for braced, _guard, bare in SHELL_VAR.findall(m.group(0))]
            unguarded = [braced or bare for braced, guard, bare in SHELL_VAR.findall(m.group(0)) if not guard]
            if names:
                hits.append((m.start(), names))
            if unguarded:
                out.append((rel, lineno(text, m.start()), "S2-RM-GUARD",
                            f"recursive rm on ${unguarded[0]} without ${{{unguarded[0]}:?}}; an empty value deletes the parent"))
        if hits and not SET_U.search(text):
            out.append((rel, lineno(text, hits[0][0]), "S2-SET-U", "recursive delete on a variable without `set -euo pipefail` (at least -u)"))
    elif rel.endswith((".py", ".js", ".mjs", ".cjs", ".ts", ".ps1")):
        hits = [(m.start(), ARG_NAME.findall(m.group(1)) if m.group(1) else re.findall(r"\$(\w+)", m.group(0)))
                for m in RM_OTHER.finditer(text)]
    for pos, names in hits:
        # Guarded: a realpath/resolve/inside-root line naming a target variable shortly before the delete.
        window = text[:pos].split("\n")[-GUARD_WINDOW - 1:]
        if not any(INSIDE_ROOT.search(line) and re.search(rf"\b{re.escape(n)}\b", line) for line in window for n in names):
            out.append((rel, lineno(text, pos), "S2-REALPATH",
                        "recursive delete on a variable target with no realpath check that it stays inside the repo root"))


def check_hazard(rel, text, out):
    if not rel.endswith(SCRIPT_EXT) or "WARNING:" in text:
        return
    m = HAZARD.search(text)
    if m or HAZARD_NAME.search(rel):
        what = m.group(0) if m else os.path.basename(rel)
        out.append((rel, lineno(text, m.start()) if m else 1, "S5-NO-WARNING",
                    f"'{what}' runs with no `WARNING:` line naming the target and what gets destroyed"))


def top_block(text, key):
    m = re.search(rf"^['\"]?{key}['\"]?:(.*)\n((?:[ \t]+.*\n|\s*\n)*)", text, re.M)
    return (m.group(1) + "\n" + m.group(2), m.start()) if m else ("", -1)


def check_ci(rel, text, out):
    on, _ = top_block(text, "on")
    if not on:
        on, _ = top_block(text, "true")  # YAML 1.1 reads a bare `on` key as true
    triggers = [t for t in UNTRUSTED if re.search(rf"(^|[\s\[,]){t}\s*(:|,|\]|$)", on, re.M)]
    if not triggers:
        return
    top_perms, _ = top_block(text, "permissions")
    jobs, start = top_block(text, "jobs")
    for m in re.finditer(r"^ {2}([\w-]+):[ \t]*\n((?:(?: {3,}|\t).*\n|\s*\n)*)", jobs, re.M):
        body = m.group(2)
        if not AGENT.search(body):
            continue
        reach = sorted({f"secrets.{s}" for s in SECRET_EXPR.findall(body + top_block(text, "env")[0])})
        perms = body if re.search(r"^\s+permissions:", body, re.M) else top_perms
        if WRITE_PERM.search(perms):
            reach.append("write permissions")
        elif not perms.strip():
            reach.append("default token (no permissions block)")
        if reach:
            out.append((rel, lineno(text, start) + lineno(jobs, m.start()) - 1, "S4-CI-AGENT",
                        f"job '{m.group(1)}' runs an AI agent on {', '.join(triggers)} and can reach {', '.join(reach)}; "
                        "use least-privilege permissions, no secrets in agent jobs, no pull_request_target"))


def scan(root):
    files = []
    for base, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(names):
            if name.startswith(".env"):
                continue
            path = os.path.join(base, name)
            try:
                if os.path.islink(path) or os.path.getsize(path) > MAX_BYTES:
                    continue
                with open(path, encoding="utf-8") as fh:
                    files.append((os.path.relpath(path, root).replace(os.sep, "/"), fh.read()))
            except (OSError, UnicodeDecodeError):
                continue
    services, out = compose_services(files), []
    for rel, text in files:
        check_testdb(rel, text, services, out)
        check_rm(rel, text, out)
        check_hazard(rel, text, out)
        if re.match(r"\.github/workflows/[^/]+\.ya?ml$", rel):
            check_ci(rel, text, out)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=".")
    ap.add_argument("--strict", action="store_true", help="exit 1 when anything was found")
    args = ap.parse_args(argv)
    if not os.path.isdir(args.root):
        print(f"flow-safety-audit: {args.root}: not a directory", file=sys.stderr)
        return 2
    findings = scan(args.root)
    for rel, line, check, msg in findings:
        print(f"{rel}:{line}  {check}  {msg}")
    print(f"{len(findings)} finding(s)")
    return 1 if args.strict and findings else 0


if __name__ == "__main__":
    sys.exit(main())
