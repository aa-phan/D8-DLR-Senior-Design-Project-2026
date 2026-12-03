# Deferred items (out of scope, found during Phase 2 execution)

## From plan 02-01

1. **Phase 1 templates print multi-line comments as page text.** `_forecast.html`, `_about.html`,
   `_drivers.html`, `_technical.html` and `_note_slot.html` open with a multi-line comment written
   in the single-brace form. Django treats that form as a comment only on one line, so the comment
   text appears in the rendered page body. Fix by switching each to a comment block tag. Not
   touched by plan 02-01 (the new `_history.html` uses a comment block tag).
   **Resolved 2026-12-03 (Aaron):** all six templates (the five above plus `detail.html`) now use
   a comment block tag; `citydetail/tests/test_template_comments.py` fails on any multi-line
   single-brace comment and on any comment text in the page or endpoint fragments, in every state.
2. **`dlrcore.tests.test_no_secret_in_output.NoSecretInStaticFilesTests`** fails on Windows: the
   static file listing uses backslash keys, so the lookup for `css/style.css` misses. Foundation
   test (Aaron).
3. **`dlrcore.tests.test_supabase.WireErrorTests.test_closed_port_is_a_connection_error`** sees
   `timeout` instead of `connection` on this machine. Foundation test (Aaron).

## From plan 02-07

6. **Loading shell: Technical details is Phase 1's unavailable sentence, so the Day-ahead group is
   not reachable while loading.** The E6 backstop expects placeholder bars in the Day-ahead group
   when opened; the loading screenshot
   (`02-screenshots/loading-shell-technical-opened-1366.png`) shows "Details unavailable right now"
   in place of the Technical disclosure (the history and outlook sections do show their placeholder
   bars). Recorded for `/gsd-ui-review`. The multi-line comment text from item 1 is visible in every
   screenshot.
   **Resolved 2026-12-03 (Aaron):** while the card is loading, the four Phase 1 sections show a
   placeholder bar (`_section_loading.html`) and Technical details is a disclosure that opens onto
   one; the unavailable sentence is kept for a detail read that really failed. Guarded by
   `citydetail/tests/test_loading_shell.py` and the loading-shell browser test.

7. **Outlook table at 390 px hid its last column behind a sideways scroll.** **Resolved 2026-12-03
   (Aaron):** below 768 px each row stacks as labelled lines (`data-label` on each cell); guarded by
   `test_the_outlook_rows_stack_and_nothing_scrolls_sideways_at_390`.

## From plan 02-02

4. **The live `value_match` management command cannot reach the one-card page.**
   `frontend/dlrcore/management/commands/value_match.py` serves pages with the production URLconf
   (`frontend.urls`), where `/one-card/` is now a 404 and `/history/` redirects to the detail
   page. `valuematch.run_value_match` (changed in plan 02-02, as the plan directs) now visits
   `/one-card/`, so the command's panel checks would fail against a production URLconf. The
   command is not in plan 02-02's file list. One line fixes it (enable
   `override_settings(ROOT_URLCONF="frontend.testing")` beside its existing `modify_settings`),
   but whether a management command may use the test URLconf is Aaron's call. Listed in the 02-03
   hand-off. `run_value_match` still accepts `day_ahead_rows` and `day_ahead_read_window` (ignored)
   so this command and the twin tests keep calling it unchanged.
5. **`dlrcore/tests/test_valuematch.py` browser twin tests still assert Forecast pages.**
   `ValueMatchTwinTests` (tagged browser, not run by this plan's verify) expects
   `forecast (<city>)` result pages, which `run_value_match` no longer produces. Plan 02-03 owns
   the browser shared tests.
