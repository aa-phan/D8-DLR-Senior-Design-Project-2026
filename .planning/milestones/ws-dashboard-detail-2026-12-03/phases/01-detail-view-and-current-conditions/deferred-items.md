# Deferred items (phase 01, found during plan 01-03)

Out of scope for this workstream. Both remaining failures fail identically with `citydetail`
removed from INSTALLED_APPS (checked earlier with a scratchpad settings module), so they predate
plan 01-03 and are Windows-environmental. Both are in `dlrcore` (software-dashboard / Aaron).
No `citydetail` or `homepage` test fails.

Latest run, merged branch `b3dae0c` (includes Aaron's `23141e9`):
`python manage.py test citydetail homepage dlrcore --exclude-tag browser` -> 957 tests,
2 failures, 0 errors. `python manage.py test citydetail --exclude-tag browser` -> 113 tests, OK.

| Test | Likely cause |
|------|--------------|
| dlrcore.tests.test_no_secret_in_output.NoSecretInStaticFilesTests.test_no_served_static_file_carries_the_key_or_the_host | Windows path separators: key is `css\style.css`, assertion looks for `css/style.css` |
| dlrcore.tests.test_supabase.WireErrorTests.test_closed_port_is_a_connection_error | Windows closed port reports `timeout`, test expects `connection` |

## Earlier entries that no longer apply

An earlier full-suite run on this machine (before the merge) also listed `test_live_commands`
(5) and `SessionBrowserTests` (3) as environmental failures or errors. They are not in the
`--exclude-tag browser` run above and were not re-run here; re-check them with a full
`python manage.py test` if they matter.

## Optional, not a failure

Hand-off item 6 (shared panel badge/labels, `base.html` head and scripts blocks) is open;
see `01-03-HANDOFF.md`.
