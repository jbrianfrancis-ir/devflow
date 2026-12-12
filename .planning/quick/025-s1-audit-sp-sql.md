<!-- .planning/quick/025-s1-audit-sp-sql.md -->
---
phase: quick-025
plan: 01
wave: 1
depends_on: []
files_modified:
  - plugins/devflow/scripts/flow-safety-audit.py
  - tests/test_flow_safety_audit.py
  - plugins/devflow/references/safety-checks.md
  - site/public/** (only if site/build.py --check asks)
  - changes/s1-audit-sp-sql.md
files_new:
  - changes/s1-audit-sp-sql.md
autonomous: true
requirements: [SA-01 check_testdb accepts an isolated per-run database on the SP SQL host and flags every other remote host or non-isolated database, SA-02 safety-checks.md S1 says what the script accepts, SA-03 patch change fragment]
must_haves:
  truths:
    - "SP host special-projects.database.windows.net + AppDb_test_3f9c2a1b (ADO), it_run_20261212123456 (URL), Test_{RunId} / t_$DB_RUN (placeholder) -> no S1-TESTDB"
    - "SP host + AppDb, Production, AppDb_Test, missing database, Prod_test_20261212123456 -> S1-TESTDB on the right line, in ADO and URL forms"
    - "prod-sql.example.com, other.database.windows.net, x.rds.amazonaws.com, special-projects.database.windows.net.evil.example (with an isolated-looking DB) -> S1-TESTDB"
    - "no password / user value ever appears in the audit output"
    - "existing assertions in tests/test_flow_safety_audit.py unchanged; python3 -m unittest discover -s tests OK"
  artifacts: [changes/s1-audit-sp-sql.md]
  key_links: ["check_testdb -> is_isolated_db for host == SP_SQL_HOST", "safety-checks.md S1 -> scripts/flow-safety-audit.py acceptance sentence"]
---

<!-- Prose for people follows the writing rule in references/conventions.md (about 80% of ASD-STE100). -->
<objective>
Align `flow-safety-audit.py` S1-TESTDB with `safety-checks.md` S1 (PR #105): for an SP app, an
isolated per-run database on the shared SP Azure SQL host is a test DB. Today the script flags that
host like any remote host.
</objective>

<context>
.planning/STATE.md
plugins/devflow/scripts/flow-safety-audit.py (is_local, check_testdb, module docstring)
tests/test_flow_safety_audit.py (make_repo / run_main / found helpers; existing S1 test)
plugins/devflow/references/safety-checks.md (## S1 Test-DB guard)
changes/safety-checks-followups.md (fragment style), changes/README.md
</context>

<tasks>
<task type="auto">
  <name>Task 1: tests first for the SP host cases</name>
  <files>tests/test_flow_safety_audit.py</files>
  <action>
  Add new test methods to SafetyAuditTests (do NOT touch existing ones). Fixtures go in a test-config path
  the audit scans, e.g. `tests/appsettings.Testing.json`, ONE connection string per line so line numbers are
  asserted exactly (`file:N  S1-TESTDB  ...` via run_main, or the (rel, line, check, msg) tuples from MODULE.scan).
  Include a password value (e.g. `Password=hunter2`, URL `u:s3cretpw@`) in every SP string.
  1. `test_sp_sql_host_with_isolated_per_run_database_is_not_flagged` (the positive case): zero S1-TESTDB for
     ADO `Server=special-projects.database.windows.net,1433;Database=AppDb_test_3f9c2a1b;User Id=u;Password=hunter2`,
     ADO `Server=tcp:SPECIAL-PROJECTS.database.windows.net;Initial Catalog=e2e_9b2f4c1d-...` style or a UUID name,
     URL `sqlserver://u:s3cretpw@special-projects.database.windows.net/it_run_20261212123456`,
     placeholder forms `Database=Test_{RunId}` and URL path `/t_$DB_RUN`, and a URL `?database=ci_20261212123456` form.
  2. `test_sp_sql_host_with_shared_or_static_database_is_flagged`: each of AppDb, Production, AppDb_Test,
     missing database, Prod_test_20261212123456 in ADO form AND URL form -> one S1-TESTDB each on its line;
     the message contains `database 'AppDb' is not an isolated per-run database` (name printed) and the missing
     case says `has no database name`.
  3. `test_other_remote_hosts_are_flagged_even_with_a_run_named_database`: prod-sql.example.com,
     other.database.windows.net, x.rds.amazonaws.com, special-projects.database.windows.net.evil.example —
     each with Database=AppDb_test_3f9c2a1b — each flagged with the existing "is not local or a container" message.
  4. In every new test: assertNotIn for hunter2, s3cretpw, `Password=`, and the full connection string.
  Run them: tests 1 and 2 FAIL on the current script (record the output).
  </action>
  <verify>python3 -m unittest tests.test_flow_safety_audit -v shows the new positive/negative SP tests failing before Task 2</verify>
  <done>New tests exist and fail for the right reason.</done>
</task>

<task type="auto">
  <name>Task 2: SP host exception in check_testdb</name>
  <files>plugins/devflow/scripts/flow-safety-audit.py</files>
  <action>
  Stdlib only, no new files. Add `SP_SQL_HOST = "special-projects.database.windows.net"` next to LOCAL_HOSTS.
  - Host compare: same normalisation as is_local (`host.split("\\")[0].strip("[]").lower() == SP_SQL_HOST`); exact,
    so `special-projects.database.windows.net.evil.example` and `other.database.windows.net` are not the SP host.
  - Database name, from the same connection string only: take the line holding the host match and narrow it to
    the quoted string around the host (last `'`/`"` before m.start(1) to the next `'`/`"` after it, else line bounds),
    so another string on the same line is never read. ADO match: `(?:Initial Catalog|Database)\s*=\s*([^;'"]*)` (case-insensitive,
    key preceded by start/`;`/quote/space), stripped. URL match: after the host, skip an optional `:port`; the first
    path segment `/([^/?#;\s'"]*)` if non-empty, else a `[?&;]database=([^&;#\s'"]+)` param.
  - `is_isolated_db(name)`: tokens = split on camelCase boundaries (`([a-z0-9])([A-Z])` and `([A-Z]+)([A-Z][a-z])`)
    and on `_ - . ` and whitespace, lowercased. Denied if any token in {prod, production, prd, live, shared} -> False.
    Else True if any char of `${%<` is in the name (run-time placeholder, the convention is_local uses), or if a token
    is in {test, tests, tmp, temp, scratch, ephemeral, e2e, ci, run} AND the name has a run-unique part: a UUID
    (8-4-4-4-12 hex), a run of 8+ hex chars that contains a digit, or a run of 6+ digits. Else False.
    Required results: AppDb, Production, AppDb_Test, AppDb_20261212123456, Prod_test_20261212123456 -> False;
    AppDb_test_3f9c2a1b, it_run_20261212123456, Test_{RunId}, t_$DB_RUN -> True.
  - check_testdb: local -> pass (unchanged); host != SP host -> existing finding and message unchanged; SP host ->
    no db: `test DB host '{host}' has no database name; use a run-named database on the SP instance or a local/container DB`;
    db not isolated: `test DB host '{host}' database '{db}' is not an isolated per-run database; use a run-named database
    on the SP instance or a local/container DB`; isolated -> nothing. Never print the connection string.
  - Docstring: S1 line mentions the SP exception (e.g. `test config whose DB host is not local or a container
    (or, on the SP SQL host, whose database is not run-named)`); "Reports DB host names only" -> "Reports DB host and
    database names only, never a connection string".
  </action>
  <verify>python3 -m unittest tests.test_flow_safety_audit -v OK (all, old and new)</verify>
  <falsify>stash only the script (`git stash push -m <tag> -- plugins/devflow/scripts/flow-safety-audit.py`, apply back by SHA, drop by tag) -> the new positive SP test fails; record names + summary line</falsify>
  <done>New and old safety-audit tests pass.</done>
</task>

<task type="auto">
  <name>Task 3: doc sentence, site, fragment</name>
  <files>plugins/devflow/references/safety-checks.md, site/public/**, changes/s1-audit-sp-sql.md</files>
  <action>
  - safety-checks.md S1: one short sentence right after the line "The same shape works in C# ... never the connection string."
    e.g. "For the SP SQL host, `scripts/flow-safety-audit.py` accepts only a run-named test database: a test-ish token
    (`test`, `tmp`, `ci`, `run`, ...) plus a unique run id, or a run-time placeholder, and never a prod-, live- or shared-named one."
  - `python3 site/build.py --check`; if it fails, run `python3 site/build.py` and include the regenerated files.
  - changes/s1-audit-sp-sql.md: first line `bump: patch`, then one plain-prose paragraph in the style of
    changes/safety-checks-followups.md describing the alignment.
  </action>
  <verify>python3 scripts/validate-plugin.py; python3 -m unittest discover -s tests; python3 scripts/check-links.py; python3 site/build.py --check; bash scripts/budget-count.sh --check; python3 scripts/check-change-fragment.py origin/main — all exit 0</verify>
  <done>All repo checks green.</done>
</task>
</tasks>
