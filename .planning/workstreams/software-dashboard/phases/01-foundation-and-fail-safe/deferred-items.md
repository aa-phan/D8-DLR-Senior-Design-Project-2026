# Deferred items (phase 01-foundation-and-fail-safe)

## Found during plan 01-10

- **test_traceability.TraceabilityListTests.test_approved_gaps_are_on_the_roadmap_requirements_line_of_their_phase (requirement UI-18)** fails with `4 != 1`: `ROADMAP.md` now mentions `UI-18` four times, and the test requires exactly one mention. It was not caused by plan 01-10: it reads only `ROADMAP.md`, and the extra mentions came in with the gap-closure planning commit `8cff5c4` (plans 01-10..01-12). Plan 01-10 changes no planning document. Whoever closes gap 2 (UI-18, plan 01-11) or documents the gap-closure set (plan 01-12) should either reduce the `ROADMAP.md` mentions or relax the test's "exactly once" rule.
- Plan 01-10 asked for a quick suite that prints "OK" in every task verify. It prints "FAILED (failures=1)" for this one test only; all 360 quick-suite tests and the 388-test full suite (browser tests run) otherwise pass.
