# API Coverage - Supabase REST (rating database contract, docs/integration/rest-api.md v1)

> Full coverage by default. Opt-outs are explicit, reasoned decisions.

Phase 1 reads the contract's REST interface from the Django server through one client (`frontend/dlrcore/supabase.py`) and one data layer (`frontend/dlrcore/datalayer.py`). The capability list below is the contract's endpoint table plus its access rules.

| capability | decision | reason |
|---|---|---|
| latest_rating (GET, ten DATA-02 columns, order=city, all cities in one request) | INTEGRATE | |
| day_ahead_upcoming (GET, all cities in one request, order city.asc,valid_time.asc) | INTEGRATE | |
| apikey header authentication with the publishable key | INTEGRATE | |
| city_rating (GET, per-city history window) | OPT-OUT | explicitly out of scope for this workstream: owned by dashboard-detail (DATA-03), added to the shared data layer through software-dashboard when that workstream plans it |
| day_ahead_status (GET) | OPT-OUT | explicitly out of scope for this workstream: owned by dashboard-detail (DATA-04) |
| day_ahead_forecast (GET, full day-ahead history) | OPT-OUT | not needed: the dashboard shows upcoming values only, which day_ahead_upcoming serves |
| latest_grid_study (GET) | OPT-OUT | explicitly out of scope: deferred requirement DEF-01, not in the first release |
| rpc/assert_fresh | OPT-OUT | explicitly out of scope: forbidden by DATA-05 (it is the Data Science owner's alarm) |
| insert, update, delete | OPT-OUT | explicitly out of scope: the dashboard is read-only and the publishable key is refused writes |
| paging with limit/offset or the Range header | OPT-OUT | not needed yet: both reads return a few dozen rows at most; dashboard-detail's 168-row window stays inside the 1,000-row limit |
