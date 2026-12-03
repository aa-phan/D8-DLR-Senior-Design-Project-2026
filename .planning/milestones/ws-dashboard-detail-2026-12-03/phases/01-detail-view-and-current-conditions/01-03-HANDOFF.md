# Plan 01-03 hand-off to Aaron (software-dashboard): what is still open

Five of the six follow-ups from the `/city/<slug>/` route takeover were completed by Aaron in
`23141e9` (redirect tests, SCANNED tuples, wording guard states, README row, removal of
`homepage.views.city_redirect`). See `01-03-SUMMARY.md`, Task 4, for the evidence.

## Still open (optional, Aaron's decision)

**Item 6 (RESEARCH Open Question 7).** Neither file was touched in `23141e9`:

- `frontend/dlrcore/templates/dlrcore/_city_panel.html`: decide whether the shared card gets the
  Provisional badge, a "Current until" line and the estimate label.
- `frontend/dlrcore/templates/dlrcore/base.html`: add `{% block head %}` and `{% block scripts %}`
  (today it has only `title`, `heading`, `nav` and `content`). Until then `citydetail` links
  `detail.css` at the top of its `content` block and loads `detail.js` with `<script defer>` there
  (see the STATE.md decision on Pitfall 8).

Neither is needed for Phase 1's requirements (DET-01, DET-02, DET-05, DET-06, DATA-03).

## Cosmetic, this workstream's own files (not Aaron's)

- `_read_newest` in `frontend/citydetail/views.py` is now a safety net. Its docstring still says the
  function is "not on any branch yet". Update or remove the guard in a later cleanup.
- `frontend/citydetail/tests/urls.py` docstring still mentions `city_redirect`.
