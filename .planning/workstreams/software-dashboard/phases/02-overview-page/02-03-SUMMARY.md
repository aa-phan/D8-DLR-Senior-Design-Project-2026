---
phase: 02-overview-page
plan: 03
subsystem: api
tags: [django, payload, schema-1, summary, headline-split, city-slugs, template-partial, d-01, d-08, d-14, d-17]

requires:
  - phase: 01-foundation-and-fail-safe
    provides: the schema 1 payload, the state function, the shared city panel and the interface document with its doc-to-code tests
  - phase: 02-overview-page
    provides: plan 02-01 relaxed the homepage UnavailablePayloadTests so a new top-level payload key does not break it
provides:
  - split_headline in dlrcore.formatting, and headline_figure and headline_words in every city entry and late variant (D-08)
  - the summary block in the payload (count and named orders as data, D-14, D-17) and the SUMMARY constant
  - summary_lines(summary, cards) and SUMMARY_SEPARATOR in dlrcore.payload, tested against eight shared vectors
  - CITY_SLUGS, slug_for_key and key_for_slug in dlrcore.states (D-01)
  - _state_badge.html, the one badge the panel includes and the overview card will include
  - rows_all_states fixture
affects: [02-04, 02-05, 02-06, 02-07, dashboard-detail]

actuals:
  tokens: 9000
  tasks: 3
  commits: 3

plan_head_before: a9972d9338ad5bfda78cfb5a5589958dd584328c
plan_head_after: 20ff6dccf67b6e660e1c3b3ea4ea7fe146ce8b1c

tech-stack:
  added: []
  patterns:
    - "Payload orders and label words live as data in payload.py (SUMMARY) and reach every consumer through the payload, so an order change is a one-line edit"
    - "Cross-language composers are pinned by one shared vectors JSON (summary_vectors.json, as age_phrase_vectors.json is)"
    - "A partial moved out of a template is proven by rendering before and after and comparing bytes"

key-files:
  created:
    - frontend/dlrcore/templates/dlrcore/_state_badge.html
    - frontend/dlrcore/tests/summary_vectors.json
    - frontend/dlrcore/tests/test_summary.py
  modified:
    - frontend/dlrcore/formatting.py
    - frontend/dlrcore/payload.py
    - frontend/dlrcore/states.py
    - frontend/dlrcore/templates/dlrcore/_city_panel.html
    - frontend/dlrcore/tests/test_api.py
    - frontend/dlrcore/tests/fixtures.py
    - frontend/dlrcore/tests/test_interface_doc.py
    - .planning/workstreams/software-dashboard/docs/FOUNDATION-INTERFACE.md

key-decisions:
  - "SUMMARY is a dict of tuples of (state, label) pairs, so the constant cannot be mutated; build_payload turns it into fresh lists of {state, label} objects on every call (tested)"
  - "summary_lines validates the block's shape and returns two empty lines for any malformed summary; an unknown state code is simply not in the block, so it is not counted"
  - "key_for_slug and slug_for_key test isinstance(str) before the dict lookup, so an unhashable value such as a list gives None instead of a TypeError"

patterns-established:
  - "The partial has no trailing newline and the include sits on its own line, so the include adds no whitespace and the panel HTML stays byte-identical"

requirements-completed: []
# HEAD-01, OVR-02, OVR-03 and STA-01 are listed by the plan, but their Done-when text covers the
# overview page itself (headline layout, summary line, card order, badge on the card). The overview
# does not exist until plan 02-04, so all four stay unchecked in REQUIREMENTS.md (same handling as
# 02-01 for OVR-01 and 02-02 for UI-05 and UI-16).

coverage:
  - id: D1
    description: "HEAD-01 and D-08: GET /api/ratings/ gives every entry and every late variant headline_figure and headline_words, split by the server; word-only headlines give the whole headline and null; 0% is word-only, +1% and -1% split"
    requirement: "HEAD-01"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_api.py#OverviewContractThroughTheEndpointTests"
        status: pass
      - kind: unit
        ref: "frontend/dlrcore/tests/test_summary.py#SplitHeadlineTests"
        status: pass
    human_judgment: false
  - id: D2
    description: "D-14 and D-17: the payload's summary block carries both orders as data with no number, schema stays 1, keys are only added; the document's field tables and the exact key sets name every new key"
    requirement: "OVR-02"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_api.py#ApiTracerTests.test_payload_has_every_schema_1_key"
        status: pass
      - kind: unit
        ref: "frontend/dlrcore/tests/test_interface_doc.py#JsonContractDocumentTests"
        status: pass
    human_judgment: false
  - id: D3
    description: "OVR-02 and OVR-03 (composer half): summary_lines passes all eight shared vectors, counts with Counter and names late before below normal, gives two empty lines for no cards or a malformed summary, and reads no rating value"
    requirement: "OVR-02"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_summary.py#SummaryVectorTests"
        status: pass
      - kind: unit
        ref: "frontend/dlrcore/tests/test_no_cross_city.py"
        status: pass
    human_judgment: false
  - id: D4
    description: "D-01: CITY_SLUGS, slug_for_key and key_for_slug are the one exact, case-sensitive map between the city keys and austin, corpus-christi, midland, el-paso; unknown and non-string values give None"
    requirement: "OVR-03"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_summary.py#CitySlugTests"
        status: pass
    human_judgment: false
  - id: D5
    description: "STA-01 and ISO 9241 Consistency: _state_badge.html is the one badge (four icons and the label); the panel includes it and renders byte-identically to before; every Phase 1 panel and live-browser test passes unchanged"
    requirement: "STA-01"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_interface_doc.py#InterfaceCoverageTests.test_the_panel_includes_the_shared_badge"
        status: pass
      - kind: automated_ui
        ref: "frontend/dlrcore/tests/test_live_browser.py"
        status: pass
    human_judgment: false

duration: about 25 min
completed: 2026-11-29
status: complete
---

# Phase 2 Plan 03: Overview contract in the foundation Summary

**The schema 1 payload now carries the server-split headline (`headline_figure`, `headline_words`) and a `summary` block with both D-17 orders as data; `summary_lines` composes the two summary lines from shared vectors, `CITY_SLUGS` ties city keys to `/city/<slug>/`, and `_state_badge.html` is the one badge the panel and the overview card share.**

## Accomplishments

- **Headline split (D-08).** `split_headline` cuts a headline only when its first token ends in `%` and words follow; otherwise the whole headline comes back with `None`. `_entry` adds `headline_figure` and `headline_words` to the entry and to `late`. `headline_for_percent` is untouched and stays the one writer of the wording. 0% gives `Same as normal` word-only, +1% gives `+1%` and `above normal`, -1% gives `1%` and `below normal`.
- **Summary block (D-14, D-17).** `SUMMARY` in `payload.py` holds the count order (weather-based, below normal, normal rating in use, data late, data unavailable) and the named order (Data late, Below normal). `build_payload` adds `summary` as fresh lists on every call, so a caller that mutates its payload cannot change the constant. The block contains no digit (tested). Schema stays 1; `build_unavailable_payload` carries everything because it calls `build_payload`.
- **Composer.** `summary_lines(summary, cards)` counts with `collections.Counter`, joins parts with `SUMMARY_SEPARATOR` (U+00B7), names late cities before below-normal ones, drops empty groups, skips unknown state codes, and returns `("", "")` for no cards or a malformed summary. `summary_vectors.json` holds eight named cases (the D-12 example, late with below normal, two late, four unavailable, two below, an unknown code, no cards, four weather-based); the script half arrives in plan 02-05 on the same file. `test_no_cross_city` still passes.
- **Slug map (D-01).** `CITY_SLUGS`, `slug_for_key` and `key_for_slug` in `states.py`; exact, case-sensitive, never raising (a list or integer gives `None`).
- **Shared badge.** The badge block moved unchanged into `_state_badge.html`; `_city_panel.html` includes it. The one-card History page was rendered for all four states and the Loading shell before and after: the five panel fragments are byte-identical (`cmp` reported identical). The throwaway render script and both HTML copies are in the session scratchpad, not in the repository.
- **Document.** `FOUNDATION-INTERFACE.md` has the `summary` row and a `#### summary` table, `headline_figure` and `headline_words` rows in `cities[]` and `late`, the example JSON, `split_headline`, `SUMMARY`, `SUMMARY_SEPARATOR`, `summary_lines`, the slug map with the `/city/<slug>/` redirect note, `### _state_badge.html` and `summary_vectors.json`. No new `##` heading, no em or en dash.

## Task Commits

1. **Task 1 (tracer): headline split and summary block through the endpoint, documented** - `e2beac1` (feat)
2. **Task 2: summary_lines, shared vectors, split cases, slug map** - `7d6d953` (feat)
3. **Task 3: shared state badge partial** - `20ff6dc` (refactor)

Task 2 was written test first: `test_summary.py` failed on import, then the composer and the slug map made it pass.

## Verification

- Precondition from the plan: `homepage/tests.py` already compares `set(embedded)` with `set(build_unavailable_payload())` (plan 02-01 landed), so `homepage/tests.py` was not edited.
- `manage.py test dlrcore homepage --exclude-tag browser`: 413 tests, OK (398 after Task 1, 412 after Task 2).
- `manage.py test dlrcore.tests.test_live_browser --tag browser`: 44 tests, OK (the panel's live behaviour is unchanged after the badge extraction).
- Each task's acceptance greps returned the expected counts.

## Deviations from Plan

None. The plan executed as written. Two environment notes that are not deviations:

- The commit ledger file for `commits:` could not be written under the worktree's git directory (the session blocks writes to the shared `.git` path), so the base commit `a9972d9` was recorded in the session scratchpad instead. `commits: 3` is measured with `git rev-list --count a9972d9..HEAD` and matches the three task commits.
- To render the page outside a test run for the before and after comparison, the throwaway script ran with `DJANGO_DEBUG=1` (settings otherwise require `DJANGO_SECRET_KEY`). No repository file changed for this.

## Known Stubs

None.

## Threat Flags

None. No new endpoint, auth path or file access. T-02-04 (additive keys only) is enforced by the exact key-set tests and the document table tests; T-02-05 (no combined rating) by `test_the_summary_block_carries_no_number`, Counter-only counting and `test_no_cross_city`.

## Self-Check: PASSED

- FOUND: frontend/dlrcore/templates/dlrcore/_state_badge.html, frontend/dlrcore/tests/summary_vectors.json, frontend/dlrcore/tests/test_summary.py
- FOUND commits: e2beac1, 7d6d953, 20ff6dc
