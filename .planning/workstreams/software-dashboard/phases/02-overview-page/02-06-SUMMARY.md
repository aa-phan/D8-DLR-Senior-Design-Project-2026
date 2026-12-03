---
phase: 02-overview-page
plan: 06
subsystem: testing
tags: [django, ui-18, page-time-bound, secret-scan, extreme-values, readme, handoff, overview]

requires:
  - phase: 02-overview-page
    provides: plan 02-04 overview and city_redirect views, card selectors, overview_responses in every_page_response
provides:
  - UI-18 tests on the overview and the three redirect kinds
  - secret scan over the redirect responses
  - OverviewExtremeTests over the whole extreme matrix
  - README Pages table with Overview and /city/<slug>/, and the dashboard-detail handoff step 5 URLs
affects: [02-07, dashboard-detail]

actuals:
  tokens: 9000
  tasks: 3
  commits: 3

plan_head_before: be071c1e5ea45d6a59eb87eba6ff47fb71fea3f0
plan_head_after: e91373aee447f8b7355c27a67c65c941e1bc8d43

tech-stack:
  added: []
  patterns:
    - "Overview guards reuse the Phase 1 helpers (use_slow_database, rows_with_bad_midland, extreme_cases, leaks_in); no new helper module"
    - "A cached-card test compares the cards' states after a trickling read with the states of the first fresh read, so it does not hard-code fixture states"

key-files:
  created: []
  modified:
    - frontend/dlrcore/tests/test_page_time_bound.py
    - frontend/dlrcore/tests/test_no_secret_in_output.py
    - frontend/dlrcore/tests/test_extreme_values.py
    - frontend/README.md
    - .planning/workstreams/dashboard-detail/HANDOFF.md

key-decisions:
  - "The cached-cards UI-18 test asserts the second render's states equal the first fresh render's states (not literal state names)"
  - "HANDOFF.md changed on two lines only: step 5's URL line and the one sentence after it that described what the page shows"

patterns-established:
  - "assert_overview_loading(response) on _TimedPageCase: four section.city-card, each data-state loading with the label Loading"

requirements-completed: [OVR-01, OVR-03, UI-08]
# OVR-03 and UI-08 are listed in the plan frontmatter. OVR-03's live-update half is plan 02-05; the
# README row for it is documented here, the remaining probe items are covered by 02-07.

status: complete
---

# Phase 2 Plan 06: Page-wide guards on the overview Summary

**UI-18's 5-second bound, the key-and-host scan and the extreme-value matrix now cover the overview and its redirects, and the README and the dashboard-detail handoff point at `/` and `/history/?category=Austin`.**

## Accomplishments

- **Tracer (4c82c59):** `assert_overview_loading` and four new UI-18 tests. The overview answers in under 5 s with four Loading cards when the database trickles its body or stays silent for 7 s; with a cached answer and a trickling database it answers in under 2 s with the cached cards under the database banner; `/?category=Austin`, `/city/austin/` and `/city/atlantis/` answer 302 in under 1 s with zero requests seen by the slow database.
- **Secret scan and extremes (6373138):** `test_the_redirects_carry_neither_the_key_nor_the_host` scans the three redirect kinds (Location and every other header, cookies, body). `OverviewExtremeTests` runs every case of `extreme_cases()` on `/`: 200, four cards, Midland's state as expected, the other three keep their state and headline, no "None", no 0 amps value (a missing value shows the dash), and the summary count line adds up to 4 (summed in the test).
- **Documents (e91373a):** README Pages table now lists Overview at `/`, the `/city/<slug>/` row (temporary redirect to History, four slugs, unknown goes to the overview) and a History row for the one-city card; the run paragraph opens `/` and gives `/history/?category=Austin`. HANDOFF.md step 5 opens `/` and names the one-city URL.

## Verification

- `manage.py test dlrcore.tests.test_page_time_bound`: 15 tests OK. `test_no_secret_in_output` and `test_extreme_values`: 34 tests OK. `test_interface_doc`: 21 tests OK.
- Full suite `manage.py test`: 530 tests OK (baseline 524 plus 6 new).
- `rg "8000/\?category="` over the README and HANDOFF.md: no match. `rg -c "/city/"` README: 1; `rg -c "/history/\?category=Austin"` README: 2.
- Tracer gate: the tracer's verify ran green end to end before any later task started.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Plan-head ledger file could not be written**
- **Found during:** Task 1 commit
- **Issue:** The session refuses writes to the shared `.git/worktrees/...` path, so the per-plan ledger file of protocol 0c could not be persisted.
- **Fix:** Recorded the base commit (`be071c1`, HEAD before the first task commit) from `git rev-parse HEAD` and measured `commits` with `git rev-list --count be071c1..HEAD` (3).
- **Files modified:** none
- **Commit:** n/a

**2. [Rule 2 - Missing coverage] HANDOFF.md sentence after step 5**
- **Found during:** Task 3
- **Issue:** The sentence after step 5 said "The home page should show a thermal limit and an age for Austin", which no longer matches the overview.
- **Fix:** Changed that one line to describe four cards, as the plan's task text allows ("same number of lines"). The History-crash sentence on the same line is unchanged.
- **Files modified:** .planning/workstreams/dashboard-detail/HANDOFF.md
- **Commit:** e91373a

## Known Stubs

None.

## Threat Flags

None beyond the plan's threat model; T-02-13, T-02-14 and T-02-15 are mitigated by the new tests.

## Issues Encountered

None.

## Self-Check: PASSED

- Files modified exist: test_page_time_bound.py, test_no_secret_in_output.py, test_extreme_values.py, README.md, HANDOFF.md.
- Commits 4c82c59, 6373138 and e91373a are ancestors of HEAD.
