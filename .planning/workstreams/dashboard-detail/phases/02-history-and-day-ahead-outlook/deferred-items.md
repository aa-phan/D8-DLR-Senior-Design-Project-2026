# Deferred items (out of scope, found during Phase 2 execution)

## From plan 02-01

1. **Phase 1 templates print multi-line comments as page text.** `_forecast.html`, `_about.html`,
   `_drivers.html`, `_technical.html` and `_note_slot.html` open with a multi-line comment written
   in the single-brace form. Django treats that form as a comment only on one line, so the comment
   text appears in the rendered page body. Fix by switching each to a comment block tag. Not
   touched by plan 02-01 (the new `_history.html` uses a comment block tag).
2. **`dlrcore.tests.test_no_secret_in_output.NoSecretInStaticFilesTests`** fails on Windows: the
   static file listing uses backslash keys, so the lookup for `css/style.css` misses. Foundation
   test (Aaron).
3. **`dlrcore.tests.test_supabase.WireErrorTests.test_closed_port_is_a_connection_error`** sees
   `timeout` instead of `connection` on this machine. Foundation test (Aaron).
