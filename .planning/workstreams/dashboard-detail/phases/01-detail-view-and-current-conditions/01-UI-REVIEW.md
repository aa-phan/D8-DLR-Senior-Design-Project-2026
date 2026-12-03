# Phase 01 - UI Review

**Audited:** 2026-12-02
**Baseline:** 01-UI-SPEC.md (draft, not checker-approved)
**Screenshots:** not captured (Playwright Chromium not installed; code-only audit)
**Interaction captures:** off (workflow.ui_interaction_capture is false); interaction findings are code-derived

---

## Pillar Scores

| Pillar | Score | Key Finding |
|--------|-------|-------------|
| 1. Copywriting | 3/4 | Templates match the contract; copy is server-built and could not be rendered here |
| 2. Visuals | 3/4 | Clear single-column hierarchy; Technical details h2 is sr-only so its section has no visible heading |
| 3. Color | 3/4 | Only tokens, no hex in detail.css; accent is the system-blue focus color, not the contract's #111827 |
| 4. Typography | 2/4 | Shared type tokens in style.css differ from the contract (17px heading, 20px display; not 20/28) |
| 5. Spacing | 3/4 | Token-only except two literal 40px values (allowed by the contract's exception) |
| 6. Experience Design | 2/4 | No loading shell (aria-busy, placeholder bars); summary has no 3px focus ring rule |

**Overall: 16/24**

---

## Top 3 Priority Fixes

1. **No loading shell (UI-13)** — The contract requires placeholder bars and `aria-busy="true"` on each section. None of the `_*.html` partials or detail.js has either (grep: zero matches). Fix: add the placeholder state, or amend the contract to say the server renders the page complete and no loading shell exists. (WARNING)
2. **Type scale diverges from the contract** — `style.css` defines `--text-heading: 17px` and `--text-display: 20px`. The contract specifies Heading 20px and Display 28px for h2, driver values and h1. Section headings and driver values render at 17px, so the hierarchy is weaker than designed. Fix: reconcile the tokens or amend UI-SPEC to match the shared sheet. (WARNING)
3. **Technical details focus ring** — The shared rule covers only `a`, `select` and `button` `:focus-visible`. The `<summary>` relies on the browser default, which is not the 3px offset ring in UI-SPEC and may not meet the 15:1 requirement. Fix: add `.technical summary:focus-visible { outline: 3px solid var(--color-system-blue); outline-offset: 2px; }` to detail.css. (WARNING)

Additional fixes:
4. The Technical details h2 is `sr-only`, so the section shows a bare summary button inside a white card with a "Details for" line above it. Add a visible heading or drop the card chrome.
5. The contract says accent #111827 is used for links and focus. The implementation uses `--color-accent` and `--color-system-blue`. Confirm the tokens resolve to the contract values.
6. Run a real browser pass (Edge or Chromium) at 1366px/200% zoom and 390px. The contract's three backstop items are unverified.

---

## Detailed Findings

### Pillar 1: Copywriting (3/4)
- Headings match the contract: "Why the rating is what it is", "Next hour", "About this rating", "Technical details", "Back to ratings", "Rating details", "Choose a city" and its body text (detail.html, _drivers.html, _forecast.html, _about.html, _technical.html).
- "No weather reading", the missing-value dash with `title="No data"` and sr-only text, and the Technical details labels with column names in parentheses are present.
- "Details for" and "Details as of" wording, forecast sentences and note text come from views.py/formatting.py; spot-checked only, not rendered.
- The "Reason" and "Weather at that time" labels are not in any live region; fine per D-06.
- Minor: the title tag for unknown city matches the contract.

### Pillar 2: Visuals (3/4)
- The order matches the contract: back link, card, note slot, drivers, forecast, about, technical.
- Clock icon is `aria-hidden`; there are no icon-only buttons.
- The first-paint hierarchy relies on the shared card, but the 17px headings (see Pillar 4) reduce section contrast.
- The Technical details section (_technical.html) hides its heading, so the visible card has no label.
- The reason block repeats the card's reason lines (Open Item 2); this was not judged on screen.

### Pillar 3: Color (3/4)
- detail.css has zero hex values; it uses `--color-surface`, `--color-border`, `--color-hairline`, `--caution-*` and `--color-text-muted`.
- The caution note uses text, edge and tint tokens with the Clock icon, so color is not the only cue (STA-01).
- The accent role is split between `--color-accent` (back link) and `--color-system-blue` (focus ring) in the shared sheet, which is not the single #111827 the contract names.
- The 60/30/10 split follows the contract's structure (grey page, white sections); accent use is limited to the back link and focus ring.

### Pillar 4: Typography (2/4)
- detail.css uses only `--text-body` and `--text-heading` and weights 400 and 600. The contract's weight rule is met.
- The shared tokens do not match the contract values (17px and 20px against 20px and 28px), and the shared sheet also declares 13px and 14px sizes. The UI-SPEC says nothing is below 16px; detail.css does not use the small sizes, but the token set allows them.
- `font-variant-numeric: tabular-nums` is on driver values, forecast lines and the details-time line.
- `.note` and `.technical-*` use `--text-body`; no raw px font sizes.

### Pillar 5: Spacing (3/4)
- All gaps, paddings and margins use `--space-*` tokens, in line with the contract.
- Literal `40px` appears twice (summary and technical row min-height); the contract allows this as a control height.
- Reserved heights: `.note-slot` 48px via `--space-2xl`; `.details-time` 24px via `--space-lg`. Layout shift is addressed.
- `.detail-column` is 640px, flex gap 24px, bottom margin 64px, all as specified.
- Narrow-screen behavior: rows wrap and switch to side by side at 768px. Not visually verified.

### Pillar 6: Experience Design (2/4)
- Present: reserved note and time heights, a native `<details>` (state survives updates, collapsed on load), the polite live region on the note slot, the unavailable and no-row copy, a hidden-tab polling design in detail.js (skim only), and no animation or transition in detail.css or detail.js (the shared sheet also disables them under reduced motion).
- Missing: the loading shell (UI-13); no `aria-busy` anywhere.
- The summary focus style is not set explicitly (see fix 3).
- No destructive actions exist, so there is no confirmation case.
- No registry audit applies (components.json absent; Tool: none).

---

## Files Audited
- frontend/citydetail/templates/citydetail/detail.html, _note_slot.html, _drivers.html, _forecast.html, _about.html, _technical.html
- frontend/citydetail/static/citydetail/detail.css (full), detail.js (grep only)
- frontend/citydetail/views.py (not read in depth)
- frontend/homepage/static/css/style.css (tokens, focus rule)
- 01-UI-SPEC.md
