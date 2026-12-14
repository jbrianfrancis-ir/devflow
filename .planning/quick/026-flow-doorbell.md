<!-- .planning/quick/026-flow-doorbell.md -->
---
phase: quick-026
plan: 01
wave: 1
depends_on: []
files_modified:
  - plugins/devflow/scripts/flow-doorbell.py
  - tests/test_flow_doorbell.py
  - plugins/devflow/skills/flow-pr/SKILL.md
  - plugins/devflow/skills/flow-ci/SKILL.md
  - README.md
  - changes/flow-pr-doorbell.md
  - site/public/** (only if site/build.py --check asks)
files_new:
  - plugins/devflow/scripts/flow-doorbell.py
  - tests/test_flow_doorbell.py
  - changes/flow-pr-doorbell.md
autonomous: true
requirements: [DB-01 stdlib sender flow-doorbell.py always exits 0, DB-02 local checks dup and caps before any POST, DB-03 key and URL never leave the config files except as the request, DB-04 flow-pr sends pr_ready (and ci_green when already green) and flow-ci sends ci_green, DB-05 README Doorbell section, DB-06 minor change fragment]
must_haves:
  truths:
    - "valid ci_green -> exactly one POST to the stub, payload keys exactly {v,kind,repo,pr,pr_url,head_sha,idem,hop,sent_at}, Authorization: Bearer <key>, log decision sent, day_count 1, pr_count 1"
    - "same idem twice -> second logged dup, one POST total"
    - "10 ci_green on 10 PRs in one ET day sent, 11th capped (no POST); 3 ci_green on one PR sent, 4th capped; next ET day -> day_count 1"
    - "12 pr_ready sent, then ci_green sent with day_count 1"
    - "bad owner / repo / head_sha / kind / pr -> rejected, no POST, exit 0; ci_red -> filed, no POST"
    - "missing url or sender-key -> exit 0, error 'not configured', no POST, empty stderr"
    - "key 644 or dir 755 -> no POST, error logged, warning on stderr, exit 0"
    - "stub 500 -> error with http 500, nothing recorded; rerun after recovery sends"
    - "key and URL strings never in log, stdout or stderr"
    - "flow-pr and flow-ci SKILL.md name flow-doorbell.py pr_ready / ci_green; removing that text fails a test"
    - "the 7 lint.yml-mirror commands are green"
  artifacts: [plugins/devflow/scripts/flow-doorbell.py, tests/test_flow_doorbell.py, changes/flow-pr-doorbell.md]
  key_links: ["flow-pr step 8 -> scripts/flow-doorbell.py pr_ready", "flow-ci step 5 -> scripts/flow-doorbell.py ci_green", "doorbell.jsonl is both the log and the dedup/cap state"]
---

<!-- Prose for people follows the writing rule in references/conventions.md (about 80% of ASD-STE100). -->
<objective>
Add a "doorbell": an explicit DevFlow step (not a hook) that POSTs a tiny JSON event to a
configured webhook when /flow-pr opens a PR (`pr_ready`) and when /flow-ci sees it green
(`ci_green`), so the Engineering agent wakes on green. Opt-in: silent unless the user creates
`~/.config/grok-doorbell/{url,sender-key}`. Full spec (authoritative where this plan is silent):
/home/brianf/dev/_packs/devflow-doorbell/PACK.md sections 1-4.
</objective>

<context>
.planning/STATE.md, .planning/ARCHITECTURE.md (stdlib only; scripts under plugins/devflow/scripts/)
/home/brianf/dev/_packs/devflow-doorbell/PACK.md (the spec; read sections 1-3 fully)
plugins/devflow/skills/flow-pr/SKILL.md (steps 6-7, end status line)
plugins/devflow/skills/flow-ci/SKILL.md (step 5, loop etiquette)
plugins/devflow/scripts/flow-usage.py (module-docstring style), tests/test_usage_report.py (subprocess test style)
changes/README.md, changes/s1-audit-sp-sql.md (fragment style), README.md (## Configuration)
</context>

<tasks>
<task type="auto">
  <name>Task 1: tests first — tests/test_flow_doorbell.py</name>
  <files>tests/test_flow_doorbell.py</files>
  <action>
  unittest, stdlib only, module docstring with a `protects:` line (user-visible behaviour through the
  real entry point; a secret must never leak). Run the script as a subprocess:
  `[sys.executable, SCRIPT, kind, repo, pr, sha]` with env = os.environ copy minus every *_proxy /
  *_PROXY var, plus HOME=<tmp home>, plus DOORBELL_NOW when a test needs a fixed clock.
  Stub: http.server.ThreadingHTTPServer on ("127.0.0.1", 0) in a daemon thread; handler records
  (path, headers dict, parsed JSON body) into a list and answers with a settable status (200 default,
  500 on demand); silence log_message. Fixture home: `~/.config/grok-doorbell/` chmod 700,
  `url` = `http://127.0.0.1:<port>/hook/URLMARK-7f3e` (644), `sender-key` = `KEYMARK-doorbell-test-9c1d2e`
  (600). Helper reads `~/.local/state/grok-doorbell/doorbell.jsonl` lines. Valid inputs:
  repo `jbrianfrancis-ir/SpecialProjects.Demo`, sha = 40 lowercase hex.
  Cases (PACK.md section 3; each must fail if the script or wiring were reverted):
  1. ci_green sent once: one request; body keys exactly the 9 keys; v==1, hop==1, pr int, pr_url
     `https://github.com/<repo>/pull/<pr>`, idem `<repo>#<pr>@<sha>:ci_green`, sent_at matches
     `^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d-0[45]:00$`; with DOORBELL_NOW=2026-12-13T12:00:00-05:00 sent_at
     ends -05:00 and with 2026-07-01T12:00:00-04:00 ends -04:00. Authorization header == `Bearer KEYMARK-...`.
     Log line keys exactly {ts,side,decision,reason,kind,repo,pr,head_sha,idem,day_count,pr_count,http},
     side sender, decision sent, day_count 1, pr_count 1, http 200. stdout is one line.
  2. dedup: same args twice -> second line decision dup, 1 request total.
  3. caps (fixed DOORBELL_NOW): 10 PRs -> 10 sent, 11th capped + 10 requests; new home: one PR, 3 SHAs sent,
     4th capped; day reset: after 10 on 2026-12-13, DOORBELL_NOW 2026-12-14T09:00:00-05:00 -> sent, day_count 1.
     Also `2026-12-14T03:00:00+00:00` (still 2026-12-13 ET) counts as the same ET day (capped after 10).
  4. pr_ready: 12 pr_ready (12 PRs) all sent, then ci_green sent with day_count 1.
  5. rejected (exit 0, no request, decision rejected): owner `someone-else`, repo `jbrianfrancis-ir/devflow`,
     sha short / uppercase / non-hex, kind `ci_blue`, pr `abc` and `0`, wrong arg count. ci_red -> filed, no request.
  6. not configured: no url file; separately no sender-key -> exit 0, decision error, reason `not configured`,
     no request, stderr == "".
  7. loose perms (skipUnless os.name == "posix"): key 644; separately dir 755 -> no request, decision error,
     non-empty stderr, exit 0.
  8. stub 500: decision error, http 500, exit 0; set stub back to 200, rerun same args -> sent (proves nothing recorded).
  9. leak: across a run of cases 1, 2, 6, 7, 8 assert `KEYMARK` and `URLMARK` and `127.0.0.1:<port>` absent
     from the log file text, stdout and stderr.
  10. wiring: flow-pr SKILL.md contains `flow-doorbell.py pr_ready` and `flow-doorbell.py ci_green`;
      flow-ci SKILL.md contains `flow-doorbell.py ci_green`.
  Run: all fail (script missing) before Task 2.
  </action>
  <verify>python3 -m unittest tests.test_flow_doorbell -v fails before Task 2 (record the summary line)</verify>
  <done>Tests exist and fail for the right reason.</done>
</task>

<task type="auto">
  <name>Task 2: sender — plugins/devflow/scripts/flow-doorbell.py</name>
  <files>plugins/devflow/scripts/flow-doorbell.py</files>
  <action>
  Python 3 stdlib only (urllib.request, json, zoneinfo, re, os, stat, sys, pathlib, datetime). Executable bit
  like the sibling scripts. Module docstring: what it is, CLI, payload, config paths + required modes, checks
  in order, caps, log path/keys, "always exits 0". CLI: `flow-doorbell.py <kind> <owner/repo> <pr> <head_sha>`.
  - Clock: ET = ZoneInfo("America/New_York"). now() = DOORBELL_NOW parsed with datetime.fromisoformat (must
    be offset-aware) and converted to ET, else datetime.now(ET). DOORBELL_NOW is a test hook; malformed ->
    decision error reason "bad DOORBELL_NOW", no POST. All timestamps `isoformat(timespec="seconds")`.
  - Paths from Path.home(): CONF = ~/.config/grok-doorbell, STATE = ~/.local/state/grok-doorbell,
    LOG = STATE/doorbell.jsonl. Create STATE with mode 0o700 (parents ok) when logging.
  - The log is also the state (no second file): read every line, json.loads in try, skip any line that is not
    a dict or fails; "sent" rows = side sender + decision sent.
  - Order (first failure decides; one log line per invocation, always):
    1. argc != 4 -> rejected "usage". 2. kind == ci_red -> filed "ci_red is filed, not sent"; kind not in
    {pr_ready, ci_green} -> rejected "unknown kind". 3. owner/repo split on "/" into exactly 2; owner in
    {InformativeResearch, jbrianfrancis-ir} else rejected "owner not allowed". 4. name matches
    `^(SpecialProjects|AutomationHub)\.[A-Za-z0-9._-]+$` else rejected "repo not allowed". 5. pr matches
    `^[0-9]+$` and int > 0 else rejected "bad pr". 6. sha `^[0-9a-f]{40}$` (re.fullmatch) else rejected
    "bad head_sha". 7. idem in sent rows -> dup "already sent". 8. kind ci_green only: day_count (sent
    ci_green whose ts parses to the same ET date as now) >= 10 -> capped "day cap 10"; pr_count (sent
    ci_green with same repo and pr) >= 3 -> capped "pr cap 3". 9. Config: url or sender-key file missing
    or empty after strip -> error "not configured" (no stderr). On posix: dir mode & 0o077 or key mode &
    0o077 -> stderr one line "doorbell: ~/.config/grok-doorbell permissions too loose (dir must be 700,
    sender-key 600); not sent" and error "config permissions too loose". URL: urlsplit; scheme https, or
    http with hostname in {127.0.0.1, localhost}; else error "url must be https". 10. POST once:
    Request(url, data=json bytes, method POST, headers Authorization Bearer, Content-Type
    application/json, User-Agent devflow-doorbell/1), timeout 5, via build_opener with a redirect handler
    that refuses redirects (redirect_request returns None) so the bearer header never follows a 3xx.
    2xx -> sent. HTTPError -> error "http error", http = code. Any other exception -> error
    "network error", http null. Never put exception text, URL, key or body anywhere.
  - Log line keys exactly: ts, side "sender", decision, reason, kind, repo, pr (int when valid else the raw
    arg, truncated to 100 chars, or null when absent), head_sha, idem (null until computed), day_count (sent
    ci_green today ET after this event; int), pr_count (sent ci_green for repo#pr after this event; null
    when repo/pr invalid), http (int or null). Raw string args truncated to 100 chars.
  - stdout: exactly one line `doorbell: <kind> <decision>` plus ` (<reason>)` when not sent.
  - main() wrapped so ANY Exception -> stdout `doorbell: internal error` (no exception text), best-effort
    log error "internal error", exit 0. Every path exits 0.
  </action>
  <verify>python3 -m unittest tests.test_flow_doorbell -v -> OK</verify>
  <done>All doorbell tests pass.</done>
</task>

<task type="auto">
  <name>Task 3: wiring in flow-pr and flow-ci (prompt-line budget)</name>
  <files>plugins/devflow/skills/flow-pr/SKILL.md, plugins/devflow/skills/flow-ci/SKILL.md</files>
  <action>
  Keep each addition to one numbered step / one paragraph; do not edit other text.
  flow-pr: after step 7 add
  `8. **Doorbell** (best effort, never a gate): run `python3 {devflow_root}/scripts/flow-doorbell.py pr_ready <owner/repo> <pr> <sha>` — owner/repo and number from the PR URL, `<sha>` = `git rev-parse HEAD` after the push. If every required check is already green on that SHA (for example PR CI is off and `ci/local-ci.sh` just passed on it), also send `ci_green` the same way (`flow-doorbell.py ci_green ...`). It always exits 0 and is silent when `~/.config/grok-doorbell/` is not set up; its result never changes the FLOW status line.`
  (Exact wording may be tightened, but the strings `flow-doorbell.py pr_ready` and `flow-doorbell.py ci_green` must appear.)
  flow-ci: in step 5 (Close the pass) add one sentence/paragraph: when every required check is green on the PR
  head SHA (`gh pr view <n> --json headRefOid`), or with PR CI off the recorded `ci/local-ci.sh` pass on that
  SHA, run `python3 {devflow_root}/scripts/flow-doorbell.py ci_green <owner/repo> <n> <head sha>` once (the
  sender dedups); red or pending sends nothing; best effort, silent when unconfigured, never a gate, never
  changes the status line.
  </action>
  <verify>bash scripts/budget-count.sh --check exits 0; python3 -m unittest tests.test_flow_doorbell OK</verify>
  <done>Wiring test passes; budget green.</done>
</task>

<task type="auto">
  <name>Task 4: README section, change fragment, full CI mirror, revert proof</name>
  <files>README.md, changes/flow-pr-doorbell.md, site/public/** (only if asked)</files>
  <action>
  README: add `## Doorbell (optional)` after `## Configuration` with: one paragraph (what: /flow-pr sends
  pr_ready, /flow-ci sends ci_green on the green head SHA, to wake the Engineering agent; explicit step, not a
  hook); setup (mkdir -m 700 ~/.config/grok-doorbell; webhook URL in `url`, key in `sender-key`, both mode 600,
  copied from the Grok Bot routine panel for the routine named "Claude Code doorbell (ci_green)"; placeholders
  `<webhook-url>` / `<sender-key>` only); what is sent (the 9 payload field names; nothing else: no logs, diffs,
  prompts or secrets); caps (10 ci_green per ET day, 3 per PR; overflow logged only, pr_ready never capped);
  log `~/.local/state/grok-doorbell/doorbell.jsonl`; silent when unconfigured; pr_ready is sent but the receiver
  only logs it. Keep it short.
  Fragment changes/flow-pr-doorbell.md: `bump: minor` then one bullet sentence naming the opt-in doorbell.
  Run all seven: python3 scripts/validate-plugin.py; python3 -m unittest discover -s tests -v;
  python3 scripts/check-links.py; python3 site/build.py --check (stale -> run python3 site/build.py and
  commit site/public); bash scripts/budget-count.sh --check; python3 scripts/check-change-fragment.py origin/main;
  python3 scripts/next-release.py. All green.
  Revert proof (record exact summary lines in SUMMARY): (a) replace flow-doorbell.py with a two-line stub
  that exits 0, run python3 -m unittest tests.test_flow_doorbell, record failures, restore with
  `git checkout -- plugins/devflow/scripts/flow-doorbell.py`; (b) delete the doorbell sentence from both
  SKILL.md files, run the wiring test, record the failure, restore with git checkout. Working tree clean after.
  Never create real files under the real ~/.config/grok-doorbell or ~/.local/state/grok-doorbell.
  </action>
  <verify>all seven commands exit 0; git status clean; SUMMARY quotes the revert-proof failure lines</verify>
  <done>Feature complete, CI mirror green, revert sensitivity recorded.</done>
</task>
</tasks>
