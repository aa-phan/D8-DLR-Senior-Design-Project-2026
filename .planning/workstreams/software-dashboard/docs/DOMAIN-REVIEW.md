# Domain review of the overview design (UI-19)

## Purpose

UI-19 asks a domain user to review the overview design before the Phase 3 tester sessions, and every finding is filed against a requirement ID (decision D-04). This record is held before the first tester session, and its start time must be strictly earlier than the first session start; `manage.py check_results` refuses a review that is not.

The review covers the overview design only. The detail view is not built yet, so its absence does not block this review. The reviewer agrees to be named in this file, because UI-19 requires a name; no other person is named anywhere in the repository.

The owner waived this review on 2026-11-29 ("we don't need testers and reviewers"). It was not held, so nothing below is a result: no reviewer, role, start time or finding exists, and none is invented. The waiver is recorded in TEST-RESULTS.md under Known limits and waivers, and `manage.py check_results` reports UI-19 as waived by the owner (not passed, not met). To withdraw the waiver, remove the Waiver line, replace the three "not run" values with the real ones (reviewer's name written with the reviewer's agreement; role exactly one of: grid operator; Power Systems team member acting as an operator; start in ISO 8601 with the offset, for example 2026-12-03T15:00-06:00), remove the owner waiver line from TEST-RESULTS.md, hold the review and fill the findings table.

- Waiver: WAIVED-BY-OWNER 2026-11-29
- Reviewer: not run (waived by owner)
- Reviewer role: not run (waived by owner)
- Review start: not run (waived by owner)
- Screens reviewed: the overview with fixture A and fixture B at 1920 by 1080 (planned, not reviewed)

## How to run the review

1. Open the picture of fixture A: `.planning/workstreams/software-dashboard/phases/03-integration-and-usability-review/03-screenshots/fixture-a-1920x1080.png`. Let the reviewer look at it for as long as they like.
2. Start fixture B live, on the desk monitor, with the offline start line (the dummy values keep the dashboard from needing a real key, and no database is ever contacted): `cd frontend && DJANGO_DEBUG=1 SUPABASE_URL=https://supabase.invalid SUPABASE_PUBLISHABLE_KEY=offline-not-a-key .venv/bin/python manage.py usability_session --fixture b`
3. Let the reviewer click a card and come back. The card opens the History page for that city, because the detail view is not built; this is expected.
4. Go through the checklist below with the reviewer. Write each finding in the table as the reviewer speaks, one row per finding, against the requirement ID it concerns.
5. Write the Review start time before step 1, not after.

## Checklist

Each line asks about one requirement. A "no" or a hesitation is a finding.

- OVR-01: Do you see four city cards side by side, in the same order every time, with no way to pick a city and no combined card?
- OVR-02: Does the summary line tell you at a glance how many cities are in each state and which are late or below normal, without mixing the cities' ratings?
- OVR-03: Does it look as if a card can be opened, and would you expect it to show more about that city?
- STA-01: Can you tell each state from its words and its icon alone, without relying on colour?
- STA-02: When data is late, is it obvious that the number shown is the normal rating and not a fresh one?
- STA-03: Does Normal rating in use read as the safe outcome, not as an error, and is the reason plain?
- STA-04: Is Below normal clearly different from Weather-based rating, and does it read as a caution?
- STA-05: If a Provisional badge appeared on a card, would you know what it means?
- HEAD-01: Is the percentage difference from the normal rating, with the amps beneath it, the figure you look for first?
- FRESH-01: Do "Updated X min ago" and "Current until" tell you how long to trust a rating?
- LBL-01: Does the short estimate label make clear that the number is a model estimate and not a verified line limit?
- UI-02: Does each card read in the right order: state and headline, then amps, then freshness, then the label?
- UI-05: Do the four status colours mean what you expect, is red kept for an unreachable database only, and is all text easy to read?
- UI-07: Are the times in Central Time and labelled CST or CDT, and do the relative ages make sense?
- UI-08: Where a value is missing, is it shown as a dash and never as a zero?
- UI-11: Does anything blink, flash or move on its own, and does the screen stay calm?
- UI-12: Does anything ask for a sound, a pop-up or an acknowledgement from you?

## IDs a finding may use

A finding must name one of these IDs, written exactly as shown, with an ASCII hyphen and capital letters. The titles are the ones in REQUIREMENTS.md.

- OVR-01: Four city cards, side by side, fixed order, no selector and no combined card.
- OVR-02: A summary line counts cities per state and names late and below-normal cities; it never combines cities' ratings.
- OVR-03: A card opens its city's detail view by mouse and keyboard.
- STA-01: Each state is shown in words and an icon, not colour alone.
- STA-02: Data late shows the normal rating, never the old dynamic value.
- STA-03: Normal rating in use shows the plain reason and is not styled as an error.
- STA-04: Below normal is visibly distinct from Weather-based rating and uses the caution style.
- STA-05: A "Provisional" badge appears when `is_provisional` is true.
- HEAD-01: The headline is the whole-percent difference from the normal rating, with amps beneath.
- FRESH-01: "Updated X min ago" and, unless late, "Current until".
- LBL-01: Fixed short estimate label on every card.
- UI-02: Card hierarchy: state and headline, then amps, then freshness, then label.
- UI-05: Four status roles; WCAG AA contrast.
- UI-07: Central Time, labelled CST or CDT; relative ages.
- UI-08: Missing values show a dash, never 0.
- UI-11: Nothing blinks or flashes; respects reduced motion.
- UI-12: No sound, pop-ups or acknowledgement in v1.

A finding that fits no ID goes under the nearest ID, with "nearest ID, owner to confirm" in its text. Severity is high (a wrong reading is likely), medium (it slows reading) or low (a polish point).

## Findings

Not run (waived by owner on 2026-11-29). No review took place, so nothing is recorded here. This is not a review with no findings.

If the waiver is withdrawn and the review is held, record each finding as a row of a table with the columns `#`, `Requirement ID`, `Finding` and `Severity`; when the review has no findings, write the single line `No findings.`
