#!/usr/bin/env python3
"""Validate both DevFlow host packages and their shared portable payload."""

import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = os.path.join(ROOT, "plugins", "devflow")
errors = []
NO_VERSION = ("a committed version stops installs updating until it is changed; add a "
              "changes/<slug>.md fragment instead (docs/releasing.md)")


def err(message):
    errors.append(message)


def load_json(rel):
    path = os.path.join(ROOT, rel)
    if not os.path.isfile(path):
        err(f"{rel}: missing")
        return None
    try:
        with open(path, encoding="utf-8") as stream:
            return json.load(stream)
    except json.JSONDecodeError as exc:
        err(f"{rel}: invalid JSON — {exc}")
        return None


def plain_scalar_errors(rel, fm):
    """Values are read one line at a time, so each must be one line, and strict YAML (Codex
    parses frontmatter that way) must read it back unchanged: an unquoted ': ', ':<tab>' or
    trailing ':' and a leading indicator are rejected there, and ' #' cuts the value short.
    Quoting is not offered: the length budget and site/build.py read values raw."""
    for key, value in fm.items():
        if value.startswith((">", "|")):
            err(f"{rel}: frontmatter `{key}` must be on one line (no `>`/`|` block)")
        elif (": " in value or ":\t" in value or value.endswith(":") or " #" in value
              or value[:1] in "`[]{}#&*!%@,?'\"" or value.startswith(("- ", ": "))):
            err(f"{rel}: frontmatter `{key}` is not a plain YAML scalar (no ': ', trailing ':', "
                "' #', quotes or leading YAML indicator) — write it unquoted, ' - ' for a colon")


def frontmatter(path):
    with open(path, encoding="utf-8") as stream:
        text = stream.read()
    if not text.startswith("---"):
        return None
    end = text.find("\n---", 3)
    if end == -1:
        return None
    values = {}
    for line in text[3:end].strip("\n").splitlines():
        if line and not line.startswith((" ", "\t", "#")) and ":" in line:
            key, _, value = line.partition(":")
            values[key.strip()] = value.strip()
    return values


claude = load_json("plugins/devflow/.claude-plugin/plugin.json")
codex = load_json("plugins/devflow/.codex-plugin/plugin.json")
for host, manifest in (("Claude", claude), ("Codex", codex)):
    if manifest:
        for key in ("name", "description"):
            if not manifest.get(key):
                err(f"{host} manifest: missing {key}")
        if manifest.get("name") != "devflow":
            err(f"{host} manifest: name must be devflow")
        if "version" in manifest:
            err(f"{host} manifest: remove `version` — {NO_VERSION}")
if codex and codex.get("skills") != "./skills/":
    err("Codex manifest: skills must point to ./skills/")
if claude and any(key in claude for key in ("skills", "agents")):
    err("Claude manifest: default skills/agents directories must not be redeclared")

claude_market = load_json(".claude-plugin/marketplace.json")
codex_market = load_json(".agents/plugins/marketplace.json")
if claude_market:
    entries = claude_market.get("plugins") or []
    if len(entries) != 1 or entries[0].get("source") != "./plugins/devflow":
        err("Claude marketplace must point to ./plugins/devflow")
    elif "version" in entries[0]:
        err(f"Claude marketplace entry: remove `version` — {NO_VERSION}")
if codex_market:
    entries = codex_market.get("plugins") or []
    source = entries[0].get("source", {}) if len(entries) == 1 else {}
    policy = entries[0].get("policy", {}) if len(entries) == 1 else {}
    if source != {"source": "local", "path": "./plugins/devflow"}:
        err("Codex marketplace must point to local ./plugins/devflow")
    if not {"installation", "authentication"}.issubset(policy):
        err("Codex marketplace entry is missing policy fields")

skills = sorted(glob.glob(os.path.join(PLUGIN, "skills", "*", "SKILL.md")))
agents = sorted(glob.glob(os.path.join(PLUGIN, "agents", "*.md")))
if len(skills) != 26:
    err(f"expected 26 skills, found {len(skills)}")
if len(agents) != 13:
    err(f"expected 13 Claude role agents, found {len(agents)}")
# Claude Code lists every skill's description (+ when_to_use) in one shared budget, 1% of the
# context window by default (~8,000 chars at 200K), and drops the least-used descriptions when
# over it. 6,000 leaves room for the user's other skills.
DESC_MAX, DESC_TOTAL_MAX = 300, 6000
desc_total = 0
for path in skills:
    name = os.path.basename(os.path.dirname(path))
    fm = frontmatter(path)
    rel = os.path.relpath(path, ROOT)
    if not fm or fm.get("name") != name or not fm.get("description"):
        err(f"{rel}: invalid name/description frontmatter")
        continue
    plain_scalar_errors(rel, fm)
    n = len(fm.get("description", "")) + len(fm.get("when_to_use", ""))
    desc_total += n
    if n > DESC_MAX:
        err(f"{rel}: description is {n} chars, max {DESC_MAX} — lead with the use case, "
            "move flag detail into the body")
if desc_total > DESC_TOTAL_MAX:
    err(f"skill descriptions total {desc_total} chars, max {DESC_TOTAL_MAX}")

# Outward or mutating skills that /flow-next never routes to are explicit-only: the host
# refuses to let the model invoke them, so only a human typing the command runs them.
# flow-undo is destructive git and a human gate every time, so it is on the list too.
# The skills flow-next chains to must stay model-invocable, or /goal and /loop stop at
# every step: flow-plan (rules 3, 5, 6), flow-execute (4), flow-harden (7), flow-pr (8),
# flow-ci (9), and flow-uat (rule 11 emits CONTINUE with next: /flow-uat). Pin both
# lists so a flag added or dropped on either side fails here, not in a stalled run.
EXPLICIT_ONLY = {"flow-release", "flow-workstream", "flow-migrate", "flow-hooks",
                 "flow-security-audit", "flow-undo", "flow-prod-readiness"}
CHAINED_MUST_STAY_INVOCABLE = {"flow-plan", "flow-execute", "flow-harden", "flow-pr",
                               "flow-ci", "flow-uat"}
for name in sorted(EXPLICIT_ONLY | CHAINED_MUST_STAY_INVOCABLE):
    path = os.path.join(PLUGIN, "skills", name, "SKILL.md")
    rel = os.path.relpath(path, ROOT)
    if not os.path.isfile(path):
        err(f"{rel}: missing")
        continue
    flagged = (frontmatter(path) or {}).get("disable-model-invocation") == "true"
    if name in EXPLICIT_ONLY and not flagged:
        err(f"{rel}: explicit-only skill must set disable-model-invocation: true")
    if name in CHAINED_MUST_STAY_INVOCABLE and flagged:
        err(f"{rel}: /flow-next chains to this skill, so it must stay model-invocable "
            "(no disable-model-invocation)")
MODELS = {"opus", "sonnet", "haiku", "inherit"}
# Judgment roles run on the top tier, bounded roles a tier down (hosts.md → Model tiers).
# Pinned here, not listed in prose, so a tier change is a reviewed diff to this table.
MODEL_TIERS = {"opus": {"adjudicator", "consultant", "migrator", "plan-checker", "plan-reviewer",
                        "planner", "reviewer", "triager", "verifier"},
               "sonnet": {"executor", "mapper", "prober", "researcher"}}
for path in agents:
    name = os.path.splitext(os.path.basename(path))[0]
    fm = frontmatter(path)
    rel = os.path.relpath(path, ROOT)
    if not fm or fm.get("name") != name or not fm.get("description") or not fm.get("tools"):
        err(f"{rel}: invalid agent frontmatter")
        continue
    plain_scalar_errors(rel, fm)
    if fm.get("model") not in MODELS:
        err(f"{rel}: model must be one of {'/'.join(sorted(MODELS))}, got {fm.get('model')!r}")
    else:
        role = name.removeprefix("flow-")
        expected = next((tier for tier, roles in MODEL_TIERS.items() if role in roles), None)
        if expected is None:
            err(f"{rel}: role not in MODEL_TIERS")
        elif fm.get("model") != expected:
            err(f"{rel}: model must be {expected} (MODEL_TIERS)")

# The bridge dispatches the same roles the agent files define; a rename on either
# side silently breaks cross-provider dispatch, so pin them together. Parse the two
# sets SEPARATELY: unioning them would let a role move from read-only to write
# without tripping anything, which is exactly the change most worth catching.
bridge = os.path.join(PLUGIN, "scripts", "flow-agent.py")
role_sets = {}
if os.path.isfile(bridge):
    with open(bridge, encoding="utf-8") as stream:
        source = stream.read()
    # Match the whole brace literal, not the first line of it: these sets wrap as they
    # grow, and a line-based read would silently see a truncated set. SCRATCH_ROLES parses
    # here too now, one way for all three sets, instead of a copy-pasted regex below.
    for key in ("READ_ONLY_ROLES", "WRITE_ROLES", "SCRATCH_ROLES"):
        m = re.search(rf"^{key}\s*=\s*\{{([^}}]*)\}}", source, re.M | re.S)
        if m:
            role_sets[key] = {chunk.strip().strip('"\'') for chunk in m.group(1).split(",")
                              if chunk.strip()}
    # roles/expected intentionally union only READ_ONLY_ROLES and WRITE_ROLES: SCRATCH_ROLES
    # is not a third role category, it is a subset marker checked below.
    roles = role_sets.get("READ_ONLY_ROLES", set()) | role_sets.get("WRITE_ROLES", set())
    expected = {os.path.splitext(os.path.basename(p))[0].removeprefix("flow-") for p in agents}
    if roles != expected:
        err(f"bridge roles {sorted(roles)} do not match agent files {sorted(expected)}")
    overlap = role_sets.get("READ_ONLY_ROLES", set()) & role_sets.get("WRITE_ROLES", set())
    if overlap:
        err(f"roles in both READ_ONLY_ROLES and WRITE_ROLES: {sorted(overlap)}")

    # SCRATCH_ROLES is a subset of WRITE_ROLES that runs rooted outside the repo. A scratch
    # role missing from WRITE_ROLES would be handed a read-only sandbox and could not build
    # the throwaway project it exists to build — failing as a permissions error nobody reads
    # as a registration bug. Pin the subset relation rather than trusting the two literals.
    # Unlike READ_ONLY_ROLES/WRITE_ROLES above, a miss here has no `roles != expected`
    # mismatch to surface it: falling back to an empty set would make the subset check
    # vacuously true and report clean while having checked nothing, so a missing or
    # unparseable literal is its own error instead of a silent empty default.
    if "SCRATCH_ROLES" not in role_sets:
        err("flow-agent.py: SCRATCH_ROLES not found, or its literal could not be parsed")
    else:
        stray = sorted(role_sets["SCRATCH_ROLES"] - role_sets.get("WRITE_ROLES", set()))
        if stray:
            err(f"SCRATCH_ROLES not also in WRITE_ROLES: {stray}")

    # A read-only role that can Write or Edit is read-only in name only. The bridge
    # sandboxes it on the cross-provider path (`--sandbox read-only`), but a natively
    # spawned agent gets exactly the tools its frontmatter lists — so the frontmatter
    # is the only thing enforcing this, and nothing was checking the frontmatter.
    WRITE_TOOLS = {"write", "edit", "notebookedit", "multiedit"}
    for path in agents:
        role = os.path.splitext(os.path.basename(path))[0].removeprefix("flow-")
        if role not in role_sets.get("READ_ONLY_ROLES", set()):
            continue
        tools = {t.strip().lower() for t in (frontmatter(path).get("tools") or "").split(",")}
        offenders = sorted(tools & WRITE_TOOLS)
        if offenders:
            err(f"{os.path.relpath(path, ROOT)}: read-only role declares write tools {offenders}")

    # references/hosts.md restates both lists in prose — a third copy that drifts silently.
    hosts = os.path.join(PLUGIN, "references", "hosts.md")
    if os.path.isfile(hosts) and role_sets:
        with open(hosts, encoding="utf-8") as stream:
            hosts_text = stream.read()
        # The prose wraps, so "Write\nroles:" is one phrase across two lines.
        for key, label, pattern in (
            ("READ_ONLY_ROLES", "Read-only roles", r"Read-only\s+roles"),
            ("WRITE_ROLES", "Write roles", r"Write\s+roles"),
        ):
            m = re.search(rf"{pattern}:\s*([^.]+)", hosts_text)
            if not m:
                err(f"references/hosts.md: missing the '{label}' list")
            else:
                listed = {c.strip().strip("`") for c in m.group(1).split(",") if c.strip()}
                if listed != role_sets.get(key, set()):
                    err(f"references/hosts.md '{label}' {sorted(listed)} "
                        f"does not match {key} {sorted(role_sets.get(key, set()))}")

for path in glob.glob(os.path.join(PLUGIN, "**", "*"), recursive=True):
    if not os.path.isfile(path):
        continue
    try:
        with open(path, encoding="utf-8") as stream:
            text = stream.read()
    except UnicodeDecodeError:
        continue
    if "${CLAUDE_PLUGIN_ROOT}" in text:
        err(f"{os.path.relpath(path, ROOT)}: contains Claude-only plugin root")
    # Skills and agents load doctrine by {devflow_root}-relative path. A pointer to a
    # file that does not exist fails at runtime inside a subagent, where it reads as
    # the agent being unhelpful rather than as a broken link — so resolve them here.
    # `*` and a bare directory are legitimate (glob placeholders, directory references).
    for ref in re.findall(r"\{devflow_root\}/([A-Za-z0-9_./*-]+)", text):
        if "*" in ref or ref.endswith("/"):
            continue
        if not os.path.exists(os.path.join(PLUGIN, ref)):
            err(f"{os.path.relpath(path, ROOT)}: dangling reference {{devflow_root}}/{ref}")
if not os.path.isfile(os.path.join(PLUGIN, "references", "hosts.md")):
    err("portable host contract is missing")
if not os.path.isfile(os.path.join(PLUGIN, "scripts", "flow-agent.py")):
    err("cross-provider bridge is missing")

if errors:
    print("Plugin validation FAILED:")
    for message in errors:
        print(f"  - {message}")
    sys.exit(1)
print(f"Plugin OK: {len(skills)} shared skills, {len(agents)} Claude agents, both hosts valid.")
