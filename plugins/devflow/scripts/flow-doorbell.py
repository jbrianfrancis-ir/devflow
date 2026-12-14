#!/usr/bin/env python3
"""The doorbell: an explicit DevFlow step (not a hook) that POSTs one JSON event to a
configured webhook so a receiver (an Engineering agent) wakes when a PR opens or goes
green. Opt-in: silent unless the user creates the two config files below. ALWAYS exits 0 —
it never fails or blocks the skill that calls it.

CLI: flow-doorbell.py <kind> <owner/repo> <pr> <head_sha>
  kind      pr_ready | ci_green (sent); ci_red (filed, never sent); anything else rejected
  owner     one of InformativeResearch, jbrianfrancis-ir
  repo      the name half matches ^(SpecialProjects|AutomationHub)\\.[A-Za-z0-9._-]+$
  pr        a positive integer
  head_sha  40 lowercase hex characters

Payload POSTed as JSON, Authorization: Bearer <sender-key>:
  v=1, kind, repo, pr (int), pr_url ("https://github.com/<repo>/pull/<pr>"), head_sha,
  idem ("<repo>#<pr>@<head_sha>:<kind>"), hop=1, sent_at (ISO-8601, America/New_York,
  seconds precision). Nothing else — no logs, diffs, prompts or secrets.

Config (Path.home(), so HOME points tests at a fixture):
  ~/.config/grok-doorbell/url          the webhook URL (not group/other writable: 600, 644)
  ~/.config/grok-doorbell/sender-key   the bearer key (mode 600)
  the directory itself must be mode 700
Missing or empty (after strip) -> decision error, reason "not configured", quiet (no
stderr). Dir or sender-key with any group/other bit, or url writable by group/other
(checked only on posix) -> no send, one stderr warning (never the key), decision error,
reason "config permissions too loose". The URL must be https, except http is allowed for
a loopback host (127.0.0.1 or localhost) so tests can run a local stub.

Checks, in order, first failure decides (one log line per invocation, always):
  0. DOORBELL_NOW (a test-only clock override, parsed with datetime.fromisoformat and
     required to be offset-aware) set but unparseable -> error "bad DOORBELL_NOW".
  1. wrong argument count -> rejected "usage".
  2. kind == ci_red -> filed "ci_red is filed, not sent"; kind not in
     {pr_ready, ci_green} -> rejected "unknown kind".
  3. owner/repo does not split into exactly two non-empty parts, or the owner half is not
     allowed -> rejected "owner not allowed".
  4. the repo-name half does not match the pattern above -> rejected "repo not allowed".
  5. pr is not a positive integer -> rejected "bad pr".
  6. head_sha is not 40 lowercase hex characters -> rejected "bad head_sha".
  7. idem already recorded as sent -> dup "already sent".
  8. ci_green only: 10 already sent today (ET) -> capped "day cap 10"; 3 already sent for
     this repo#pr -> capped "pr cap 3".
  9. config missing/loose/url-scheme, as above.
  10. one POST attempt, 5s timeout, redirects refused (so the bearer header never follows a
      3xx; a loopback URL also bypasses *_proxy). 2xx -> sent. Otherwise -> error
      "http error" (http = the status) or "network error" (http = null) and nothing is
      recorded, so a later rerun can still send.

Caps count only *sent* ci_green rows; pr_ready is deduped by idem but never capped and
never counts toward a cap.

The log is also the state — no second file: ~/.local/state/grok-doorbell/doorbell.jsonl
(dir created mode 700), one JSON line per invocation, written even when unconfigured,
keys exactly: ts, side ("sender"), decision (sent|filed|dup|capped|rejected|error),
reason, kind, repo, pr (int when valid, else the raw argument truncated to 100 chars, or
null when absent), head_sha, idem (null until every piece validates), day_count (int;
sent ci_green today ET, after this event),
pr_count (int, or null when repo/pr is invalid; sent ci_green for this repo#pr, after this
event), http (int or null). When reading, bytes that are not UTF-8 are replaced, and a
line that is not a JSON object, or whose idem is neither a string nor null, is skipped:
a bad line never crashes the script. The key, the URL, the Authorization header, and any
exception text are never written to the log, stdout or stderr.

stdout is exactly one line: "doorbell: <kind> <decision>", plus " (<reason>)" when not
sent. Any exception anywhere -> stdout "doorbell: internal error" (no exception text), a
best-effort log line (decision error, reason "internal error"), exit 0 regardless.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

ET = None  # ZoneInfo("America/New_York"), set in main() so a missing tz database still exits 0
ALLOWED_OWNERS = {"InformativeResearch", "jbrianfrancis-ir"}
REPO_RE = re.compile(r"^(SpecialProjects|AutomationHub)\.[A-Za-z0-9._-]+$")
PR_RE = re.compile(r"^[0-9]+$")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
VALID_KINDS = {"pr_ready", "ci_green"}
DAY_CAP = 10
PR_CAP = 3
TIMEOUT = 5
TRUNCATE = 100


def truncate(value: str | None) -> str | None:
    if value is None:
        return None
    return value[:TRUNCATE]


def compute_now() -> tuple[datetime, bool]:
    """(effective "now" in ET, bad_clock). Falls back to the real clock whenever
    DOORBELL_NOW is absent or malformed; bad_clock is True only in the latter case."""
    raw = os.environ.get("DOORBELL_NOW")
    if raw is None:
        return datetime.now(ET), False
    try:
        parsed = datetime.fromisoformat(raw)
        if parsed.tzinfo is None:
            raise ValueError("DOORBELL_NOW must be offset-aware")
        return parsed.astimezone(ET), False
    except ValueError:
        return datetime.now(ET), True


def read_stripped(path: Path) -> str | None:
    try:
        if not path.is_file():
            return None
        content = path.read_text(encoding="utf-8").strip()
        return content or None
    except OSError:
        return None


def read_log(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    rows = []
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    for line in lines:
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict) and isinstance(value.get("idem", ""), (str, type(None))):
            rows.append(value)
    return rows


def append_log(home: Path, record: dict) -> None:
    state_dir = home / ".local/state/grok-doorbell"
    try:
        state_dir.mkdir(parents=True, exist_ok=True)
        os.chmod(state_dir, 0o700)
        with (state_dir / "doorbell.jsonl").open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record) + "\n")
    except OSError:
        pass  # best effort — logging must never raise


def ts_on(row: dict, now: datetime) -> bool:
    """Whether a sent row's ts falls on now's ET calendar date."""
    try:
        parsed = datetime.fromisoformat(str(row.get("ts")))
        if parsed.tzinfo is None:
            return False
    except ValueError:
        return False
    return parsed.astimezone(ET).date() == now.date()


def post(url: str, key: str, payload: dict, loopback: bool) -> tuple[str, str | None, int | None]:
    """(decision, reason, http) for one POST attempt. Never raises. A loopback URL bypasses
    any *_proxy setting, so a plain-http bearer header never reaches a proxy."""
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None

    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url, data=body, method="POST",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                 "User-Agent": "devflow-doorbell/1"})
    handlers = [NoRedirect] + ([urllib.request.ProxyHandler({})] if loopback else [])
    opener = urllib.request.build_opener(*handlers)
    try:
        with opener.open(request, timeout=TIMEOUT) as response:
            status = response.status
    except urllib.error.HTTPError as exc:
        return "error", "http error", exc.code
    except Exception:
        return "error", "network error", None
    if 200 <= status < 300:
        return "sent", None, status
    return "error", "http error", status


def decide(home: Path, argv: list[str]) -> dict:
    """The full decision for one invocation: the log record to write, plus (if sending)
    the url/key/payload needed to POST, and any stderr warning to print."""
    now, bad_clock = compute_now()
    kind_arg = argv[0] if len(argv) > 0 else None
    repo_arg = argv[1] if len(argv) > 1 else None
    pr_arg = argv[2] if len(argv) > 2 else None
    sha_arg = argv[3] if len(argv) > 3 else None

    parts = repo_arg.split("/") if repo_arg is not None else []
    owner, name = (parts[0], parts[1]) if len(parts) == 2 and parts[0] and parts[1] \
        else (None, None)
    owner_ok = owner in ALLOWED_OWNERS if owner is not None else False
    name_ok = owner_ok and name is not None and bool(REPO_RE.fullmatch(name))
    pr_valid = (pr_arg is not None and bool(PR_RE.fullmatch(pr_arg))
                and int(pr_arg) > 0)
    pr_int = int(pr_arg) if pr_valid else None
    sha_valid = sha_arg is not None and bool(SHA_RE.fullmatch(sha_arg))
    repo_and_pr_valid = owner_ok and name_ok and pr_valid

    sent_rows = [r for r in read_log(home / ".local/state/grok-doorbell/doorbell.jsonl")
                 if r.get("side") == "sender" and r.get("decision") == "sent"]
    sent_green = [r for r in sent_rows if r.get("kind") == "ci_green"]
    prior_day_count = sum(1 for r in sent_green if ts_on(r, now))
    prior_pr_count = sum(1 for r in sent_green
                          if r.get("repo") == repo_arg and r.get("pr") == pr_int) \
        if repo_and_pr_valid else None

    decision = reason = idem = stderr_warning = None
    http = None
    url_val = key_val = payload = None

    if bad_clock:
        decision, reason = "error", "bad DOORBELL_NOW"
    elif len(argv) != 4:
        decision, reason = "rejected", "usage"
    elif kind_arg == "ci_red":
        decision, reason = "filed", "ci_red is filed, not sent"
    elif kind_arg not in VALID_KINDS:
        decision, reason = "rejected", "unknown kind"
    elif not owner_ok:
        decision, reason = "rejected", "owner not allowed"
    elif not name_ok:
        decision, reason = "rejected", "repo not allowed"
    elif not pr_valid:
        decision, reason = "rejected", "bad pr"
    elif not sha_valid:
        decision, reason = "rejected", "bad head_sha"
    else:
        idem = f"{repo_arg}#{pr_int}@{sha_arg}:{kind_arg}"
        if idem in {r.get("idem") for r in sent_rows}:
            decision, reason = "dup", "already sent"
        elif kind_arg == "ci_green" and prior_day_count >= DAY_CAP:
            decision, reason = "capped", "day cap 10"
        elif kind_arg == "ci_green" and prior_pr_count >= PR_CAP:
            decision, reason = "capped", "pr cap 3"
        else:
            conf = home / ".config/grok-doorbell"
            url_val = read_stripped(conf / "url")
            key_val = read_stripped(conf / "sender-key")
            if url_val is None or key_val is None:
                decision, reason = "error", "not configured"
            elif os.name == "posix" and (
                    (conf.stat().st_mode & 0o777 & 0o077)
                    or ((conf / "sender-key").stat().st_mode & 0o777 & 0o077)
                    or ((conf / "url").stat().st_mode & 0o022)):
                decision, reason = "error", "config permissions too loose"
                stderr_warning = ("doorbell: ~/.config/grok-doorbell permissions too "
                                   "loose (dir 700, sender-key 600, url not group/other "
                                   "writable); not sent")
            else:
                split = urlsplit(url_val)
                loopback = split.hostname in ("127.0.0.1", "localhost")
                if split.scheme == "https" or (split.scheme == "http" and loopback):
                    payload = {"v": 1, "kind": kind_arg, "repo": repo_arg, "pr": pr_int,
                               "pr_url": f"https://github.com/{repo_arg}/pull/{pr_int}",
                               "head_sha": sha_arg, "idem": idem, "hop": 1,
                               "sent_at": now.isoformat(timespec="seconds")}
                    decision, reason, http = post(url_val, key_val, payload, loopback)
                else:
                    decision, reason = "error", "url must be https"

    sent_this = decision == "sent" and kind_arg == "ci_green"
    day_count = prior_day_count + (1 if sent_this else 0)
    pr_count = (prior_pr_count + (1 if sent_this else 0)) \
        if prior_pr_count is not None else None

    record = {"ts": now.isoformat(timespec="seconds"), "side": "sender",
              "decision": decision, "reason": reason, "kind": kind_arg,
              "repo": repo_arg if repo_and_pr_valid else truncate(repo_arg),
              "pr": pr_int if pr_valid else truncate(pr_arg),
              "head_sha": truncate(sha_arg), "idem": idem, "day_count": day_count,
              "pr_count": pr_count, "http": http}
    return {"record": record, "decision": decision, "reason": reason,
            "kind": kind_arg, "stderr_warning": stderr_warning}


def run(home: Path, argv: list[str]) -> int:
    outcome = decide(home, argv)
    append_log(home, outcome["record"])
    if outcome["stderr_warning"]:
        print(outcome["stderr_warning"], file=sys.stderr)
    tail = "" if outcome["decision"] == "sent" else f" ({outcome['reason']})"
    print(f"doorbell: {outcome['kind'] or 'unknown'} {outcome['decision']}{tail}")
    return 0


def main() -> int:
    global ET
    try:
        from zoneinfo import ZoneInfo
        ET = ZoneInfo("America/New_York")
        return run(Path.home(), sys.argv[1:])
    except Exception:
        print("doorbell: internal error")
        try:
            # ET may be what failed; then the ts carries the host's local offset.
            append_log(Path.home(), {"ts": datetime.now(ET).astimezone(ET).isoformat(timespec="seconds"),
                                      "side": "sender", "decision": "error",
                                      "reason": "internal error", "kind": None,
                                      "repo": None, "pr": None, "head_sha": None,
                                      "idem": None, "day_count": 0, "pr_count": None,
                                      "http": None})
        except Exception:
            pass
        return 0


if __name__ == "__main__":
    sys.exit(main())
