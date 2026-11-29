---
phase: 02-overview-page
plan: 02
subsystem: testing
tags: [django, playwright, accessibility, contrast, axe-core, supply-chain, d-19, ui-05, ui-16]

requires:
  - phase: 01-foundation-and-fail-safe
    provides: the shipped :root tokens in style.css, the Playwright test base, the History page that renders the shared panel
provides:
  - test_contrast.py, a pure-Python UI-05 contrast check over the real :root tokens (every status role, the D-09 band, the D-11 hover border, the focus ring)
  - axe-core 4.14.1 vendored as a test-only, hash-pinned, owner-approved file with its MPL-2.0 licence and a SOURCE.md
  - frontend/dlrcore/tests/axe.py with AXE_VERSION, AXE_PATH, AXE_SRI, AXE_TAGS, sri_of and axe_findings(page)
  - test_axe_vendor.py, which pins the hash, checks the licence, and proves the file is never served
affects: [02-07]

actuals:
  tokens: 3100
  tasks: 3
  commits: 2

plan_head_before: 7184c3f1f74a6f42f03afddb3665084891a85f41
plan_head_after: 919484b8ef0f00b39e5f3a8684820fc930788104

tech-stack:
  added: [axe-core 4.14.1 (test-only vendored file, MPL-2.0)]
  patterns:
    - "A third-party test asset enters the repository only through a hash comparison against the upstream tag, a blocking owner checkpoint, and a test that pins the hash"

key-files:
  created:
    - frontend/dlrcore/tests/test_contrast.py
    - frontend/dlrcore/tests/vendor/axe.min.js
    - frontend/dlrcore/tests/vendor/LICENSE-axe-core.txt
    - frontend/dlrcore/tests/vendor/SOURCE.md
    - frontend/dlrcore/tests/axe.py
    - frontend/dlrcore/tests/test_axe_vendor.py
  modified: []

key-decisions:
  - "axe-core came from the npm registry tarball (fetched with curl, no npm tool), checked against sri-history.json at the dequelabs GitHub tag v4.14.1, because the GitHub release v4.14.1 has no file asset and no checksum. The owner approved this source change at the checkpoint"
  - "The browser smoke test asserts that axe runs (passes above 0, violations and incomplete are lists) and names any violation ids in the message; it does not assert zero violations. The zero-violation scans of the overview belong to plan 02-07"

patterns-established:
  - "Pages are scanned with axe_findings(page); the helper module is named axe.py so test discovery skips it"

requirements-completed: []
# UI-05 and UI-16 are listed by the plan, but their Done-when text covers every overview state:
# "an automated contrast check passes for every state" and "an automated accessibility scan reports
# no level A or AA failures". The overview does not exist yet, and plan 02-07 runs the axe scans over
# it, so both stay unchecked in REQUIREMENTS.md (same handling as 02-01 for OVR-01).

coverage:
  - id: D1
    description: "UI-05: the shipped :root tokens meet WCAG contrast thresholds for every status role, the D-09 band on white, Text and Text muted, Accent, Border, the D-11 hover border and the focus ring; a missing token fails the test"
    requirement: "UI-05"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_contrast.py"
        status: pass
    human_judgment: false
  - id: D2
    description: "D-19: axe-core 4.14.1 is vendored only after the owner's approval, its file hash equals the tag's sri-history.json value and a test recomputes it, and it is never served to operators"
    requirement: "UI-16"
    verification:
      - kind: unit
        ref: "frontend/dlrcore/tests/test_axe_vendor.py#AxeVendorTests"
        status: pass
    human_judgment: true
  - id: D3
    description: "UI-16 helper: axe_findings(page) injects the vendored file and runs the four WCAG tags against a live page"
    requirement: "UI-16"
    verification:
      - kind: automated_ui
        ref: "frontend/dlrcore/tests/test_axe_vendor.py#AxeHelperBrowserTests"
        status: pass
    human_judgment: false

duration: about 8 min in this continuation (Task 1 ran in the previous agent)
completed: 2026-11-29
status: complete
---

# Phase 2 Plan 02: Contrast check and vendored axe-core Summary

**A pure-Python UI-05 contrast check over the real `:root` tokens, plus axe-core 4.14.1 vendored as a hash-pinned, owner-approved, never-served test file with an `axe_findings(page)` helper that plan 02-07 uses for the UI-16 scan.**

## Accomplishments

- UI-05: `test_contrast.py` reads the shipped `:root` block, applies the WCAG 2.1 luminance formula, and checks every pairing the overview uses against the thresholds (4.5 for text, 3 for edges, the D-09 band, the D-11 hover border and the focus ring). A renamed or missing token fails the test rather than being skipped.
- D-19: axe-core 4.14.1 sits under `frontend/dlrcore/tests/vendor/` with its MPL-2.0 licence and a `SOURCE.md` that records where it came from, the hash source and value, and the owner's approval.
- `axe.py` exposes `axe_findings(page)`, which injects the file with `add_script_tag(path=...)` and runs axe with `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, returning violations (id, impact, targets), incomplete rule ids and the pass count.
- `test_axe_vendor.py` pins the hash, checks the licence, checks that no static finder, template or static file reaches the vendored file, and runs the helper in headless Chromium against `/history/?category=Austin`.

## Owner approval at the blocking checkpoint (D-19)

- **Reply** (2026-11-29, about 00:31 UTC, via the orchestrator's question dialog): **"Approved"**. This approves committing axe-core 4.14.1 as a test-only file under `frontend/dlrcore/tests/vendor/` and accepting the source change (npm registry tarball verified against `sri-history.json` at the dequelabs v4.14.1 tag, since the GitHub release has no asset).
- **Orchestrator's independent check before asking:** it computed `sha256-KTSJmUUM3yhJqOcLeRL8LahahJ2jnA0NU5T1HUqe2Vw=` for `axe.min.js`, equal to `sri-history.json["4.14.1"]["axe.min.js"]` fetched from `raw.githubusercontent.com/dequelabs/axe-core/v4.14.1`. The GitHub API shows release v4.14.1 with 0 assets.
- Nothing under `frontend/dlrcore/tests/vendor/` was committed before this reply (the vendor files were first staged in commit 919484b, after it).

## The four hash values (Task 1 evidence, re-checked at the start of Task 3)

| Value | Result |
|-------|--------|
| File SRI of `package/axe.min.js` (sha256, 653780 bytes) | `sha256-KTSJmUUM3yhJqOcLeRL8LahahJ2jnA0NU5T1HUqe2Vw=` |
| sri-history.json, version "4.14.1", key "axe.min.js" (read as JSON with `frontend/.venv/bin/python -I`) | `sha256-KTSJmUUM3yhJqOcLeRL8LahahJ2jnA0NU5T1HUqe2Vw=`, equal to the file SRI |
| Tarball SRI (sha512 of `axe-core-4.14.1.tgz`) | `sha512-FHfa+lmNjQZfJz1q8wKqIDwC6DExcHt/pkjNQb09a3NPjCKg2rhu5qb2S4r76ASyFNNtuFooJpZe37OgudVGtQ==` |
| Registry version record `dist.integrity` for 4.14.1 | `sha512-FHfa+lmNjQZfJz1q8wKqIDwC6DExcHt/pkjNQb09a3NPjCKg2rhu5qb2S4r76ASyFNNtuFooJpZe37OgudVGtQ==`, equal to the tarball SRI |

`package.json` says name `axe-core`, version `4.14.1`, license `MPL-2.0`, repository `https://github.com/dequelabs/axe-core.git`. The copy in the repository was hashed again after `cp` and gave the same SRI.

## Task Commits

1. **Task 1 (tracer): contrast check over the shipped tokens, and the axe-core fetch and hash evidence outside the repository** - `b3ed170` (test)
2. **Task 2: owner checkpoint** - no commit; approval recorded above
3. **Task 3: vendored file, licence, SOURCE.md, axe helper, hash-pinning test** - `919484b` (test)

## Verification

- `manage.py test dlrcore.tests.test_axe_vendor --exclude-tag browser -v 2`: 5 tests, OK
- `manage.py test dlrcore.tests.test_axe_vendor --tag browser -v 2`: 1 test, OK, no "skipped="
- `manage.py test dlrcore homepage --exclude-tag browser`: 392 tests, OK
- `SOURCE.md`, `axe.py` and `test_axe_vendor.py` contain no em or en dash.

## Deviations from Plan

None. The plan executed as written. One note: the plan's browser test wording ("assert that passes is above 0 and violations is a list") was followed literally, so the History page is not required to be violation free here.

## Known Stubs

None.

## Threat Flags

None. The only new surface is the vendored third-party script, which T-02-02, T-02-03 and T-02-SC already cover.

## Self-Check: PASSED

- FOUND: frontend/dlrcore/tests/test_contrast.py, frontend/dlrcore/tests/axe.py, frontend/dlrcore/tests/test_axe_vendor.py
- FOUND: frontend/dlrcore/tests/vendor/axe.min.js, LICENSE-axe-core.txt, SOURCE.md
- FOUND commits: b3ed170, 919484b
