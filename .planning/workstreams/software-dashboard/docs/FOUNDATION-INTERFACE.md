# Foundation interface

This is the shared base that the `software-dashboard` and `dashboard-detail` workstreams build on: one JSON endpoint, one Python package (`dlrcore`), one page shell, one browser script. The detail workstream reuses all of it and does not edit it. A change to anything described here is planned in `software-dashboard`, so the two workstreams never edit the same file.

The text states the code as Phase 1 built it. Tests in `frontend/dlrcore/tests/test_interface_doc.py` fail when a JSON key, a `data-slot` value, a hook name or a public function exists in the code and is missing from this document, and when this document names a JSON key the payload does not produce.

Where the rules themselves live:

- The state order and the 90-minute late rule: `DASHBOARD-REQUIREMENTS.md` ch. 5.2 and ch. 5.4. The code is `frontend/dlrcore/states.py`.
- What each database column means: `COLUMN-GUIDE.md`.
- Wording and tokens: `.planning/workstreams/software-dashboard/phases/01-foundation-and-fail-safe/01-UI-SPEC.md`.

## JSON endpoint

`GET /api/ratings/` (URL name `ratings_json`, view `dlrcore.views.ratings_json`).

- GET only. Any other method answers 405.
- It reads no query parameter. `?city=Austin` changes nothing; the answer always holds all four cities.
- It sends `Cache-Control: max-age=0, no-cache, no-store, must-revalidate, private`.
- It always answers a GET with HTTP 200 and a payload. A database failure is a state inside the payload (`database.reachable` false, a city in the `data_late` or `data_unavailable` state), never an error status. A consumer that gets any other status or a body it cannot read is looking at a failure of the Django server itself, not of the database.
- It carries display strings and whole seconds only. It never carries a raw amps number or the database key.
- Behind it, `dlrcore.datalayer.get_latest_ratings()` reads every city with one cached request, so any number of open browsers cost the database the same number of requests (see "Python interface").

### Example

A real `build_payload` run on the fixture `ROW_WEATHER_BASED` (Austin, 2,150 A against a normal rating of 1,825 A, database age 12 minutes), with the time fixed at 2:02 PM CST on 2026-11-26. Only the first entry of `cities` is shown; the real answer holds four entries of the same shape, in the order `AUSTIN`, `CORPUS_CHRISTI`, `MIDLAND`, `EL_PASO`. On the wire the middle dot is escaped as `·`; any JSON parser returns the character shown here.

```json
{
  "schema": 1,
  "refresh_after_s": 120,
  "generated_display": "2:02 PM CST",
  "database": {
    "reachable": true,
    "never_had_data": false,
    "last_success_display": "2:02 PM CST"
  },
  "cities": [
    {
      "key": "AUSTIN",
      "name": "Austin",
      "state": "weather_based",
      "role": "info",
      "label": "Weather-based rating",
      "headline": "+18% above normal",
      "headline_figure": "+18%",
      "headline_words": "above normal",
      "amps_line": "2,150 A per wire · normal 1,825 A",
      "reasons": [],
      "age_prefix": "Updated",
      "age_s": 720,
      "age_text": null,
      "age_line": "Updated 12 min ago",
      "late_in_s": 4680,
      "current_until_display": "2:30 PM CST",
      "is_provisional": false,
      "announce": "Austin, weather-based rating, 18% above normal, updated 12 minutes ago",
      "late": {
        "state": "data_late",
        "role": "caution",
        "label": "Data late",
        "headline": "Use normal rating",
        "headline_figure": "Use normal rating",
        "headline_words": null,
        "amps_line": "1,825 A per wire",
        "age_prefix": "Last updated",
        "announce": "Austin, data late, use normal rating"
      }
    }
  ],
  "summary": {
    "count": [
      {"state": "weather_based", "label": "weather-based"},
      {"state": "below_normal", "label": "below normal"},
      {"state": "normal_in_use", "label": "normal rating in use"},
      {"state": "data_late", "label": "data late"},
      {"state": "data_unavailable", "label": "data unavailable"}
    ],
    "named": [
      {"state": "data_late", "label": "Data late"},
      {"state": "below_normal", "label": "Below normal"}
    ]
  }
}
```

The same run for a city that has no row (El Paso), which shows the null rules at work:

```json
{
  "key": "EL_PASO",
  "name": "El Paso",
  "state": "data_late",
  "role": "caution",
  "label": "Data late",
  "headline": "Use normal rating",
  "headline_figure": "Use normal rating",
  "headline_words": null,
  "amps_line": null,
  "reasons": [],
  "age_prefix": "Last updated",
  "age_s": null,
  "age_text": "No rating received yet",
  "age_line": "No rating received yet",
  "late_in_s": 0,
  "current_until_display": null,
  "is_provisional": false,
  "announce": "El Paso, data late, use normal rating, no rating received yet",
  "late": {
    "state": "data_late",
    "role": "caution",
    "label": "Data late",
    "headline": "Use normal rating",
    "headline_figure": "Use normal rating",
    "headline_words": null,
    "amps_line": null,
    "age_prefix": "Last updated",
    "announce": "El Paso, data late, use normal rating"
  }
}
```

### Fields

Every field is always present. "Null" below means the key is there with the JSON value `null`. A value is either the type shown or null only where the table says so.

#### Top level

| Field | Type | Meaning | Null when | Unit |
|---|---|---|---|---|
| `schema` | integer | The version of this contract. It is 1. | never | none |
| `refresh_after_s` | integer | How long the page waits between requests for a new answer. It comes from the setting `DLR_REFRESH_S`. The script never goes below 60. | never | seconds |
| `generated_display` | string | When the server built this answer, for example `2:02 PM CST`. The page uses it as the time in the "Can't reach the dashboard server since" banner. | never | Central Time, 12-hour clock, `CST` or `CDT`, time of day only |
| `database` | object | How the last database read went. See the next table. | never | none |
| `cities` | array of objects | Always four entries, in the fixed order `AUSTIN`, `CORPUS_CHRISTI`, `MIDLAND`, `EL_PASO`, even when a city has no row. Each entry is built from that city's row alone. | never | none |
| `summary` | object | The label words and the two orders the overview's summary line uses. See the `summary` table below. It holds state codes and words only, never a number. | never | none |

#### database

| Field | Type | Meaning | Null when | Unit |
|---|---|---|---|---|
| `reachable` | boolean | True when the answer came from a successful read, fresh or reused from the cache. False when the latest read failed or is in its 60-second back-off (the cities then show the last good answer), and when nothing has ever been received. | never | none |
| `never_had_data` | boolean | True when this Django process holds no database answer at all. | never | none |
| `last_success_display` | string | When the last successful read happened. | no successful read has happened (`never_had_data` is true) | Central Time, 12-hour clock, `CST` or `CDT`, time of day only |

#### cities[]

| Field | Type | Meaning | Null when | Unit |
|---|---|---|---|---|
| `key` | string | The city key: `AUSTIN`, `CORPUS_CHRISTI`, `MIDLAND` or `EL_PASO`. | never | none |
| `name` | string | The display name: `Austin`, `Corpus Christi`, `Midland`, `El Paso`. | never | none |
| `state` | string | The state code. One of the five codes in "State codes" below. | never | none |
| `role` | string | The colour role of the state: `info`, `neutral` or `caution`. | never | none |
| `label` | string | The state name the card shows, for example `Weather-based rating`. | never | none |
| `headline` | string | The line under the label: `+18% above normal`, `Same as normal`, `12% below normal`, `At normal rating` or `Use normal rating`. | never | none |
| `headline_figure` | string | The figure part of the headline, split by the server: `+18%` from `+18% above normal`, `12%` from `12% below normal`. For a word-only headline (`Same as normal`, `At normal rating`, `Use normal rating`) it is the whole headline. | never | none |
| `headline_words` | string | The words part of the headline: `above normal` or `below normal`. | the headline is word-only, so there is no words part | none |
| `amps_line` | string | The current on each wire. For `weather_based` and `below_normal` it is the rating and the normal rating, `2,150 A per wire · normal 1,825 A` (the separator is a middle dot, U+00B7). For `normal_in_use` and `data_late` it is the normal rating only, `1,825 A per wire`. A late card never carries a weather-based figure. | the city has no row, its normal rating is missing or not above zero, or the state is `data_unavailable` | whole amps, thousands separator, "A per wire" |
| `reasons` | array of strings | Plain-language reasons the rating fell back to normal, in the fixed order of the safety checks. At most six lines. Never a check code. | never; it is an empty array unless `state` is `normal_in_use` | none |
| `age_prefix` | string | The words before the age: `Updated` for a current rating, `Last updated` for `data_late`. | the state is `data_unavailable` | none |
| `age_s` | integer | How old the rating is, in whole seconds, as of the moment the server built the answer. It already includes how long Django held the row. | there is no row, the row has no readable age, or the state is `data_unavailable` | seconds |
| `age_text` | string | Fixed text shown in place of an age phrase. Set only when there is no row (`No rating received yet`) and for `data_unavailable` (`Can't show a rating for Austin right now. This page updates automatically when the rating is back.`). It never holds an age phrase such as `12 min ago`. | the state is not `data_unavailable` and the city has a row (always null for `weather_based`, `below_normal`, `normal_in_use`, and for a late row). A `data_unavailable` city always has it set, even when it has a row whose normal rating is unusable. | none |
| `age_line` | string | The whole age line as of the moment the server built the answer: `age_text` when that is set, otherwise `age_prefix`, a space and the age phrase (`Updated 12 min ago`). | no fixed text and no age: the page shows a dash with the hidden words "No data" | none |
| `late_in_s` | integer | How many whole seconds remain until the rating reaches 90 minutes of effective age. 0 means it is already late. It is always 0 for `data_late` and `data_unavailable`. | never | seconds |
| `current_until_display` | string | When the rating stops being current: 90 minutes after the row's `valid_time`. | the state is `data_late` or `data_unavailable`, or `valid_time` cannot be read or is outside the range a date can hold | Central Time, 12-hour clock, `CST` or `CDT`, time of day only |
| `is_provisional` | boolean | True only when the row's `is_provisional` column is exactly true. | never; it is false for `data_unavailable` | none |
| `announce` | string | The sentence a screen reader gets for the state as it was when the answer was built: city, label, headline and, when there is an age, the age in words, lower case and comma separated. | never | none |
| `late` | object | What the card shows once it turns late. See the next table. | never | none |

#### late

The late variant is what the script swaps in when `late_in_s` runs out. For a city that is already late or unavailable it equals the state itself.

| Field | Type | Meaning | Null when | Unit |
|---|---|---|---|---|
| `state` | string | `data_unavailable` exactly when the city's own `state` is `data_unavailable` (the database was never reached, or a row the table cannot place has no usable normal rating). `data_late` otherwise, including a `normal_in_use` row with no normal rating, whose late variant then has a null `amps_line`. | never | none |
| `role` | string | Always `caution`. | never | none |
| `label` | string | `Data late` or `Data unavailable`. | never | none |
| `headline` | string | Always `Use normal rating`. | never | none |
| `headline_figure` | string | The figure part of the late headline. The late headline is word-only, so it is `Use normal rating`. | never | none |
| `headline_words` | string | The words part of the late headline. The late headline is word-only, so it is always null. | always null today | none |
| `amps_line` | string | The normal rating only, for example `1,825 A per wire`. | the normal rating is unknown, or `state` is `data_unavailable` | whole amps, thousands separator, "A per wire" |
| `age_prefix` | string | `Last updated`. | `state` is `data_unavailable` | none |
| `announce` | string | The sentence the script announces when the card flips: city, label and headline. It has no age; the script appends `, last updated <age in words>` when the city has an age. | never | none |

#### summary

The words and the orders behind the overview's summary line. Both arrays hold objects with the keys `state` (a state code) and `label` (the words shown for it), in display order. The block holds no rating and no count; a page counts its own cards and the Python composer `summary_lines` (see `dlrcore.payload`) turns the counts and the card names into the two lines. An order change is a data edit in `payload.py` (the `SUMMARY` constant), not a code change, and the keys stay.

| Field | Type | Meaning | Null when | Unit |
|---|---|---|---|---|
| `count` | array of objects | The count line's order and words, each as `state` and `label`: `weather_based` `weather-based`, `below_normal` `below normal`, `normal_in_use` `normal rating in use`, `data_late` `data late`, `data_unavailable` `data unavailable` (D-17). A state with no city is left out of the line. | never | none |
| `named` | array of objects | The second line's order and words, each as `state` and `label`: `data_late` `Data late`, then `below_normal` `Below normal`. Cities in these states are named; a state that is not listed here is counted and never named. | never | none |

### Timing semantics

- `age_s` and `late_in_s` are whole seconds as of the moment the server built the answer. They already include the time Django held the row in its cache (`elapsed_s` in the Python interface), so a consumer must not add that time again.
- A consumer counts forward from the moment it received the answer, with a monotonic timer (`performance.now()` in a browser). It never compares these numbers with the desktop clock, and it never reads the desktop clock at all. A wrong desktop clock must change nothing.
- `late_in_s` is the whole contract for "is this rating late yet": the card is late once the consumer's elapsed seconds reach `late_in_s`. `late_in_s` of 0 means it is already late.
- `late_in_s` is `max(0, floor(5400 - effective age in seconds))`, where 5400 is `LATE_AFTER_S` and the effective age is the database age plus the time Django held the row. A rating whose `is_stale` column is anything but false, or whose age is missing, has `late_in_s` 0.
- The three `_display` fields are text for people. They are not meant to be parsed, and none carries a date.

### State codes

| Code | Role | Label | Headline | When |
|---|---|---|---|---|
| `weather_based` | `info` | Weather-based rating | `+N% above normal` or `Same as normal` | status `ok`, rounded percentage 0 or above |
| `below_normal` | `caution` | Below normal | `N% below normal` | status `ok`, rounded percentage -1 or lower |
| `normal_in_use` | `neutral` | Normal rating in use | `At normal rating` | status `fallback`, not late |
| `data_late` | `caution` | Data late | `Use normal rating` | no row, a late rating, or a row the table cannot place |
| `data_unavailable` | `caution` | Data unavailable | `Use normal rating` | the database was never reached, or a row the table cannot place has no usable normal rating |

## Python interface

The package is `frontend/dlrcore/` (Django app `dlrcore`). A page view follows one path: read through the data layer, build the payload, hand the payload and one entry of it to the templates. The Home and History views in `frontend/homepage/views.py` (`_city_page`) are the worked example:

```python
from django.shortcuts import render
from django.views.decorators.cache import never_cache

from dlrcore.datalayer import get_latest_ratings
from dlrcore.payload import banner_for, build_payload, build_unavailable_payload
from dlrcore.states import CITIES

KEY_BY_NAME = {name: key for key, name in CITIES}   # "Austin" -> "AUSTIN"


@never_cache
def city_page(request):
    key = KEY_BY_NAME.get(request.GET.get("category"))
    if key is None:
        # No city or an unknown one: the page without a card, never a 404.
        return render(request, "my_app/page.html", {"nav": "", "city": None})

    result = get_latest_ratings()          # never raises, never None
    payload = build_payload(result)        # always built, also for the Loading shell
    loading = result.never_had_data and result.timed_out
    context = {
        "nav": "",                          # "" or any value not in the nav marks no link
        "live": True,
        "loading": loading,
        "panel_cities": [key],
        "city": next(e for e in payload["cities"] if e["key"] == key),
        "generated_display": payload["generated_display"],
    }
    if loading:
        # Loading shell: the payload is NOT passed as `payload` (so the script fetches at
        # once) and there is no banner. The same payload, in which every city is
        # data_unavailable, is the script's fallback.
        context["unavailable_payload"] = payload
    else:
        context["payload"] = payload
        context["banner"] = banner_for(payload)                      # None or a dict
        context["unavailable_payload"] = build_unavailable_payload()
    return render(request, "my_app/page.html", context)
```

This is `_city_page` with the Home specifics taken out. The Home and History pages select a city with `?category=<display name>` (`Austin`, `Corpus Christi`, `Midland`, `El Paso`); the overview links each card to `/city/<slug>/` instead (see `CITY_SLUGS` in `dlrcore.states`). A new page may use its own URL shape, but must treat an unknown city as no city, not an error. Templates live in the new app's own `templates/<app>/` directory; the URL name and the app name are the new workstream's choice.

Nothing on this path raises for any database content: `get_latest_ratings` never raises, `build_payload` and `build_unavailable_payload` contain each city's failure (see `dlrcore.payload`) and format times with helpers that return None instead of raising, and `banner_for` only reads the payload's `database` block. A view needs no try/except around them.

### dlrcore.supabase

`dlrcore.supabase.fetch(table, params)` is the only database client. It sends `GET <SUPABASE_URL>/rest/v1/<table>` with the publishable key in the `apikey` header and an `Accept` header, nothing else, and returns the decoded list of row dicts. Only this module imports `requests` (a hygiene test enforces it). Each call waits at most `SUPABASE_DEADLINE_S` in total: the request runs in a short-lived background thread that is abandoned at the deadline, so a database that trickles data or a stalled name lookup cannot hold a page past it (UI-18). Tests replace it with `mock.patch("dlrcore.supabase.fetch")`; the data layer calls it as `supabase.fetch(...)`, so that patch reaches every read.

`UpstreamError` is raised for any failure. Its `kind` is one of five strings, and its message is the kind only, never a URL, a header or the key:

| `kind` | Meaning |
|---|---|
| `timeout` | The 3.5-second total deadline (`SUPABASE_DEADLINE_S`) passed, or the connect wait (3.05 s) or a read wait (3.0 s) ran out. |
| `connection` | The request could not be made or the connection broke. |
| `http` | The database answered with an error status. |
| `decode` | The body was not JSON. |
| `shape` | The JSON was not a list of objects. |

### dlrcore.datalayer

| Function | Reads | Returns |
|---|---|---|
| `get_latest_ratings()` | `latest_rating`, columns `LATEST_SELECT`, ordered by city | `LatestRatings` |
| `get_day_ahead_upcoming()` | `day_ahead_upcoming`, columns `DAY_AHEAD_SELECT`, ordered by city then `valid_time` | `DayAhead` |
| `get_city_newest(city_key)` | `city_rating` for one city, columns `CITY_NEWEST_SELECT`, `city=eq.<KEY>`, `order=valid_time.desc`, `limit=1` | `CityNewest` |
| `get_city_history(city_key, hours)` | `city_rating` for one city, columns `CITY_HISTORY_SELECT`, `city=eq.<KEY>`, `order=valid_time.desc`, `limit=168`, no time filter | `CityHistory` |
| `get_day_ahead_status()` | `day_ahead_status`, columns `DAY_AHEAD_STATUS_SELECT`, ordered by city | `DayAheadStatus` |

`LATEST_SELECT` is exactly the ten columns of DATA-02. `DAY_AHEAD_SELECT` is `city`, `valid_time`, `forecast_amps`, `forecast_ci_lower_amps`, `forecast_ci_upper_amps`, `lead_minutes` and `band_source` (D-25: where the band came from, `test-split` or `live-rolling`). Both are single-line strings so a text search finds the whole list.

`CITY_NEWEST_SELECT` is the 32 `city_rating` columns the detail view reads (DATA-03, DET-01, DET-02, DET-05, DET-06), on one line. `get_city_newest` is the detail view's one read: each of the four cities is its own endpoint (cache name `newest:<KEY>`, registered from `CITIES` at import) with its own cache, back-off and single-flight lock, so the 2-minute reuse and the 60-second back-off hold per city. A key that is not one of the four cities makes no request and returns `row` None with `never_had_data` True. A row for another city is never returned.

`CITY_HISTORY_SELECT` is `city`, `valid_time`, `rating_amps`, `static_rating_amps`, `status`, `config_fingerprint`, `forecast_model_sha256`, `anomaly_model_sha256` and `origin` (D-24). `get_city_history` reads the newest `CITY_HISTORY_ROWS` (168) rows with no time filter, so a city that is late cannot miss rows that belong in the window. `hours` is accepted but every value reads the same 168 rows: the cache is per city (cache name `history:<KEY>`, registered from `CITIES` at import), not per window, and the 24-hour view is the last 24 of those rows. No caller value reaches the request or the cache key. A key that is not one of the four cities makes no request and returns `rows` empty with `never_had_data` True. A row for another city is never returned.

`CityHistory` is a frozen dataclass with `rows` (a tuple of row dicts sorted by `valid_time`, oldest first, so the newest row is the right edge; a row whose time cannot be read sorts first) and the same five envelope fields as below.

`DAY_AHEAD_STATUS_SELECT` is the seven `day_ahead_status` columns: `city`, `checked_at`, `next_target_time`, `upcoming_count`, `newest_issued_at`, `missing_targets` and `is_late`. `get_day_ahead_status` is one all-cities read (cache name `daystatus`) cached like the latest read. `DayAheadStatus` is a frozen dataclass with `rows_by_city` (city key to its one status row; a repeated city keeps its first row) and the same five envelope fields.

`CityNewest` is a frozen dataclass with `row` (the city's newest row dict, or None when the city has no row or nothing was received) and the same five envelope fields as below (`elapsed_s`, `db_ok`, `last_success_utc`, `never_had_data`, `timed_out`).

`LatestRatings` and `DayAhead` are frozen dataclasses with the same six fields:

| Field | Type | Meaning |
|---|---|---|
| `rows_by_city` | dict | City key to row. For `LatestRatings` the value is one row dict (the raw database columns), and a city with no row is simply absent. If the answer repeats a city, the later `valid_time` wins. For `DayAhead` the value is a tuple of rows sorted by `valid_time`. |
| `elapsed_s` | float | Seconds since Django received the answer, from the monotonic clock, measured at the moment of this read. 0.0 when there is no answer at all. |
| `db_ok` | bool | True when the answer is fresh or was reused from the cache while still fresh. False when the latest request failed, when the read fell inside the back-off, and when nothing was ever received. |
| `last_success_utc` | datetime or None | When the last successful request returned (aware, UTC). None when there has never been one. |
| `never_had_data` | bool | True when this process holds no answer at all. Rows may still be served from an older answer when this is False and `db_ok` is False. |
| `timed_out` | bool | True only for the read that itself performed a request that timed out. A later read inside the 60-second back-off reports `never_had_data` with `timed_out` False. A thread that waited on the single-flight lock while another thread's request timed out also gets False (it did not make the request), so it renders Data unavailable with the `never` banner, not the Loading shell. |

`timed_out` decides the first render of a page. A page renders its Loading shell (no payload, `aria-busy`, placeholders; the script then asks for values at once) only when `never_had_data and timed_out`. Any other `never_had_data` is the Data unavailable state with the "never" banner.

Cache rules (DATA-02, DATA-05), all in `dlrcore/datalayer.py` and the settings `DLR_CACHE_TTL_S` (120), `DLR_BACKOFF_S` (60), `SUPABASE_TIMEOUT` ((3.05, 3.0): connect and per-receive read timeouts) and `SUPABASE_DEADLINE_S` (3.5, the total wait for one request):

- One request per endpoint reads all four cities. Every viewer shares the answer.
- An answer is reused while it is younger than 2 minutes.
- After a failed request nothing is requested for 60 seconds. The last good answer is served in the meantime with `db_ok` False and its true age.
- One lock per endpoint lets exactly one thread call the database on a miss (single flight); the other threads wait and then read the new answer. A waiter waits at most as long as the request it waits on, so no read takes much longer than `SUPABASE_DEADLINE_S`; after a failed request the waiters find the back-off set and return at once. A view adds no timeout of its own.
- Freshness, back-off and ages use the monotonic clock. Cache entries are stored without expiry, so a server clock step changes nothing. The cache is `LocMemCache`, which is per process: several worker processes would each hold their own copy and multiply the database requests (see `frontend/README.md`). A `runserver` auto-reload empties it.
- Nothing raises to the caller and nothing returns None. Any exception from the client, not only `UpstreamError`, counts as a failed read.

`Snapshot` (`rows`, `fetched_mono`, `fetched_utc`) is the stored answer; a consumer does not build one.

### dlrcore.states

`decide_state(key, row, elapsed_s, *, never_had_data=False)` returns a `CityState`. It is pure, takes exactly one row (so combining cities is not possible by construction, DATA-06), never raises, reads only the columns it knows with `row.get`, and ignores every other column (DATA-08). A number at or beyond `MAGNITUDE_LIMIT` (`10**9`, either sign; defined in `dlrcore.formatting`) counts as missing, so an extreme rating gives `data_late` with the normal rating, and an extreme normal rating gives `data_unavailable` (status `ok`) or `normal_in_use` without an amps line (status `fallback`). The order of its rules is in `DASHBOARD-REQUIREMENTS.md` ch. 5.2; the code's own docstring lists it.

`CITIES` is the tuple of `(key, display name)` pairs in the fixed order. `LATE_AFTER_S` is 5400, the 90-minute budget; the script and Python share this one rule.

`CITY_SLUGS` is the one map between the city keys and the URL slugs: `AUSTIN` `austin`, `CORPUS_CHRISTI` `corpus-christi`, `MIDLAND` `midland`, `EL_PASO` `el-paso` (D-01). `slug_for_key(key)` and `key_for_slug(slug)` read it; the lookup is exact and case sensitive, and an unknown or non-string value gives None, never an exception. The overview links each card to `/city/<slug>/`. Until dashboard-detail takes that route, `homepage` serves it as a temporary redirect to History. A slug that is not in the map is no city, so a page treats it as no city, not an error.

`CityState` fields (frozen dataclass). Most map one to one onto the payload keys of the same name:

| Field | Type | Meaning |
|---|---|---|
| `key`, `name` | str | City key and display name. |
| `code` | str | The state code (payload key `state`). |
| `role`, `label`, `headline` | str | As in the payload. |
| `amps_line` | str or None | As in the payload. |
| `reasons` | tuple of str | Plain reason lines (a list in the payload). |
| `age_prefix` | str or None | `Updated`, `Last updated` or None. |
| `age_s` | int or None | Whole seconds, including `elapsed_s`. |
| `age_text` | str or None | Fixed text only: the no-row sentence or the Data unavailable sentence. Never an age phrase. |
| `late_in_s` | int | Whole seconds until late; 0 when late. |
| `current_until_utc` | datetime or None | `valid_time` plus 90 minutes (the payload turns it into `current_until_display`). |
| `is_provisional` | bool | The row's `is_provisional` is exactly true. |
| `late` | `LateVariant` | The card's Data late (or Data unavailable) variant. |

`LateVariant` fields: `code`, `role`, `label`, `headline`, `amps_line`, `age_prefix`. The payload's `late` object has these as `state`, `role`, `label`, `headline`, `amps_line`, `age_prefix`, plus `announce`.

`REASON_TEXT` and `CHECK_ORDER` hold the reason wording and the order of the safety checks. A check code such as `G4` never reaches a display string.

### dlrcore.formatting

Every clock string is built by hand; no platform date-format directive is used (they are locale-dependent and fail on Windows). Rounding is half up.

| Function | Output |
|---|---|
| `amps_display(value)` | `2,150 A` from 2150.4. None for a non-number. |
| `whole_percent(rating, normal)` | Whole percent above (positive) or below (negative) normal, as an int. |
| `headline_for_percent(percent)` | `+18% above normal`, `Same as normal`, `12% below normal`. It stays the one writer of the headline wording. |
| `split_headline(headline)` | `(figure, words)`: `("+18%", "above normal")`; a word-only headline such as `Same as normal` gives `(headline, None)`. Never raises. The server splits so a script never cuts a phrase (D-08). The payload's `headline_figure` and `headline_words` come from it. |
| `parse_timestamp(value)` | An aware datetime from an ISO 8601 string (a trailing `Z` is accepted, no offset means UTC), or None. |
| `central_time_display(dt)` | `3:00 PM CST` (a naive datetime is taken as UTC). |
| `central_datetime_display(dt)` | `Nov 27, 3:00 PM CST` (no zero before the day). |
| `age_phrase(minutes)` | `just now`, `12 min ago`, `3 h 10 min ago`, `1 d 2 h ago`. None for a non-number. |
| `age_words(minutes)` | The same for a screen reader: `3 hours 10 minutes ago`. |
| `lead_phrase(seconds)` | How far ahead a time is: `in 45 min`, `in 6 h 30 min`, `in under 1 min`. |

`CENTRAL` is the `America/Chicago` zone. The age phrase algorithm exists twice, here and in the browser script; both are checked against the same vectors file (see "Tests you can reuse").

### dlrcore.payload

- `SCHEMA_VERSION` is 1.
- `SUMMARY` holds the words and the two orders of the `summary` block as data: `count` (`weather_based`, `below_normal`, `normal_in_use`, `data_late`, `data_unavailable`) and `named` (`data_late`, then `below_normal`). `build_payload` copies it into the payload as fresh lists on every call. Changing an order or adding a group is a one-line edit of this constant (D-14, D-17).
- `build_payload(result, *, now_utc=None)` builds the schema 1 dict from a `LatestRatings` (or any object with the same fields). `now_utc` exists for tests. Each city is built on its own: an unexpected error for one city gives that city `decide_state(key, None, ...)` and logs one warning that names the exception type and the city key, never a row value, so one bad row cannot change another city's entry.
- `build_unavailable_payload(now_utc=None)` returns the schema 1 payload for a read that never reached the database: `build_payload` over a `LatestRatings` with no rows, `db_ok` False, no last success, `never_had_data` True and `timed_out` False, so every city is `data_unavailable` with the server's own text. A live page passes it as `unavailable_payload`, so the script has a server-worded fallback when it holds no good payload and a fetch fails.
- `SUMMARY_SEPARATOR` is the middle dot with a space on each side (U+00B7), the one separator the summary lines use.
- `summary_lines(summary, cards)` composes the overview's two lines from the payload's `summary` block and a list of `(display name, state code)` pairs in card order, and returns `(count line, named line)`. The count line holds, in the order of `summary["count"]`, the count, a space and the label of each state that has a city, joined by `SUMMARY_SEPARATOR`. The named line holds, in the order of `summary["named"]`, the label, a colon and a space and the names of the cities in that state in card order joined by `, `, with an empty group left out and the groups joined by `SUMMARY_SEPARATOR`. It counts with `collections.Counter`, reads no rating value and never combines cities. A state code the block does not list is not counted, and a malformed `summary` gives two empty lines. The browser script's version is checked against the same vectors (see "Tests you can reuse").
- `banner_for(payload)` says which database banner a page shows: None when the database answered, `{"kind": "never", "time": None}` when no answer was ever received, `{"kind": "database", "time": <last_success_display>}` when the database failed after an earlier success. The script's own `server` banner (the browser cannot reach Django) replaces either; only the browser knows that.

## Templates

All pages extend `dlrcore/base.html` (`frontend/dlrcore/templates/dlrcore/`). It supplies the document shell, a `Pages` navigation (Ratings, History, Forecast), the banner slot and the script tag. `home.html` adds the city form and one panel; `history.html` extends `home.html`; `forecast.html` extends `base.html` and is not live.

### base.html

Blocks:

| Block | Holds |
|---|---|
| `title` | The `<title>` text. Default `Line ratings`. |
| `heading` | The `<h1>` text. Default `Line ratings`. |
| `nav` | The page links. Override it only to remove or extend the links. |
| `content` | Everything inside `<main>` below the banner slot. |

Context variables the shell reads:

| Variable | Used for |
|---|---|
| `nav` | `home`, `history` or `forecast` marks that link `aria-current="page"`. Any other value marks none. |
| `live` | When true, `<main>` gets `data-live-root`, `data-api-url` and `data-generated-display`, the three banner `<template>` elements and the announcer. The shell fills `data-api-url` itself with `{% url 'ratings_json' %}`; a view passes nothing for it. |
| `generated_display` | Written to `data-generated-display`: the time the page's answer was built, which the script shows in its server banner. |
| `banner` | None, or the dict from `banner_for`. Rendered into the banner slot with `_banner.html`. |
| `panel_cities` | List of city keys. One announcer paragraph (`data-announce-city`) is rendered for each. |
| `payload` | The payload dict. When present it is written once into the page by `json_script` as the element `dlr-initial-payload`; the script reads it as its starting values. |
| `unavailable_payload` | A payload built from a never-had-data read, in which every city is `data_unavailable` with the server's own text. On a live page it is written once by `json_script` as the element `dlr-unavailable-payload`. The script shows its city entries when it holds no good payload and a fetch fails. |

The Home and History views also pass `page_title`; the shell does not read it, and the title comes from the `title` block. `forecast.html` and any non-live page pass `live` False (or leave it unset), and the script then does nothing.

The shell links `css/style.css` (`frontend/homepage/static/css/style.css`) in `<head>` and the script `dlrcore/live.js` (deferred) at the end of `<body>` on every page. Apart from `title`, it has no block inside `<head>`; a page that needs an extra stylesheet can put a `<link rel="stylesheet">` at the top of its `content` block (browsers accept that), or ask software-dashboard to add a head block (see "Changing the foundation").

Stylesheet ownership: `style.css` owns the `:root` token block (colours, type sizes, spacing) and the rules for the shared components. `dashboard-detail` links it and adds its own file for rules only the detail view needs. It does not edit the token block and adds no colour, type size or spacing value of its own; a new token is requested through software-dashboard (UI-SPEC "Reuse Notes").

### _city_panel.html

One card for one city. Include it with `city` set to one entry of `payload["cities"]`, and `loading` set to true only for the Loading shell:

```django
{% include "dlrcore/_city_panel.html" %}
```

It reads `city.key`, `city.name`, `city.state`, `city.role`, `city.label`, `city.headline`, `city.amps_line`, `city.age_line` and `city.reasons`, and `loading`. The state badge comes from the shared partial `_state_badge.html` (next subsection), which the panel includes. Everything on the card is server-rendered; the script then keeps the same elements up to date. The panel renders the city name itself as an `<h2>` (the page's `<h1>` is the `heading` block) and sets `aria-busy="true"` on its `<section>` when `loading` is true; a page template adds neither.

The script updates the panel, the banner and the announcer, and on a page with the overview's markup the card slots and the summary lines (see "The overview card"). It offers no event or payload accessor, so a detail field outside the panel (for example `current_until_display`) is rendered once by the server and is not refreshed in place; a page that needs more asks software-dashboard for a hook.

Hooks the panel and the shell expose (the script's whole DOM contract):

| Hook | Where | Values |
|---|---|---|
| `data-city` | the panel `<section>` | the city key |
| `data-state` | the panel `<section>` | a state code, or `loading` |
| `data-role` | the panel and the `badge` | `info`, `neutral`, `caution`; `neutral` while loading |
| `data-icon` | four `<svg>` elements in the badge | `info` (state `weather_based`), `equal` (`normal_in_use`), `down` (`below_normal`), `clock` (`data_late` and `data_unavailable`); only the one for the state is not hidden |
| `data-slot` | see the next table | |
| `data-announce-city` | one `<p>` per city in the announcer | the city key |
| `data-banner` | the banner `<div>` | `database`, `never`, `server` |
| `data-live-root`, `data-api-url`, `data-generated-display` | `<main>` | live pages only |

`data-slot` values:

| Value | Element |
|---|---|
| `banner` | The banner holder. Always present, `role="status"` and `aria-live="polite"`, reserved height so a banner does not shift the page. |
| `banner-time` | The time inside a banner sentence. |
| `announcer` | The visually hidden live region (live pages only). |
| `badge` | The state badge paragraph. |
| `label` | The state label text. |
| `headline` | The headline text. |
| `placeholder` | Three loading bars per panel (headline, amps and age rows), hidden once values exist. |
| `amps`, `amps-missing` | The amps line text, and the dash shown instead when there is none. |
| `age`, `age-missing` | The age line text, and the dash shown instead. |
| `reasons` | The reason block. |
| `reasons-label` | The word `Reason`; hidden when there are no reasons. |
| `reason-list` | The `<ul>` of reasons; hidden when there are none. |
| `reason` | One `<li>` per reason. The panel renders its reasons plus six hidden spare items so the script can show up to six without creating elements. |

A missing value is a dash with the visually hidden words "No data", never a blank and never a zero.

### _state_badge.html

The one state badge. It renders the `badge` paragraph (`<p class="state-badge" data-slot="badge">`): four `<svg>` icons, one per state, and the `label` text. Only the icon for the state is not hidden: `info` for `weather_based`, `equal` for `normal_in_use`, `down` for `below_normal`, `clock` for `data_late` and `data_unavailable`. The state is told by the word and the icon together, never by colour alone (STA-01).

It reads `city.role`, `city.state` and `city.label`, and `loading` (true for the Loading shell, which shows the word Loading, the neutral role and no icon). Include it with `city` set to one entry of `payload["cities"]`:

```django
{% include "dlrcore/_state_badge.html" %}
```

`_city_panel.html` includes it, and so does the overview card, so every page shows one badge and the script keeps it up to date through the same hooks (`data-slot`, `data-role`, `data-icon`). A page does not copy the badge markup. This is the Consistency row of the ISO 9241 traceability: one badge for every page.

### _banner.html

Takes `kind` and `time`. It renders one of three banners, each a `data-banner` kind:

| Kind | Meaning | Chosen by |
|---|---|---|
| `database` | Django cannot reach the database; the cards show the last good values. Shows `time` (last success). | `banner_for`, or the script from `database` |
| `never` | Django cannot reach the database and has never received an answer. | `banner_for`, or the script from `database` |
| `server` | The browser cannot reach Django. Shows the time of the last answer the page received. | the script only |

The exact sentences are in `DASHBOARD-REQUIREMENTS.md` UI-14, and a test renders each kind against that text. On a live page the shell also contains one `<template>` per kind (ids `dlr-banner-database`, `dlr-banner-never`, `dlr-banner-server`); the script clones them and writes only the time. At most one banner shows at a time.

### The overview card

The overview (the `homepage` app, `overview.html`) is overview-owned markup, not a foundation template. Its card reuses the panel's slot names (`badge`, `label`, `headline`, `amps`, `amps-missing`, `age`, `age-missing`, `reasons`, `reasons-label`, `reason-list`, `reason`, `placeholder`) and the same `data-city`, `data-state` and `data-role` hooks, so the foundation script drives it without change. It adds these slots, which the foundation script writes:

| Value | Where | Element |
|---|---|---|
| `headline-figure` | each card, inside `headline` | The figure part of the headline (`+18%`). A word-only headline puts the whole headline here. |
| `headline-words` | each card, inside `headline` | The words part (`above normal`). Hidden when the headline has no words. |
| `provisional` | each card | The Provisional badge. Shown exactly when the newest row is provisional, also while the card shows Data late. |
| `until` | each card | The "Current until" line. Shown only when the card is not late and has a time. |
| `until-time` | inside `until` | The time text, from `current_until_display`. |
| `summary-count` | once per page | The count line, for example `2 weather-based` then a middle dot and `1 data late`. |
| `summary-named` | once per page | The named line, for example `Data late: Midland`. Empty when no city is named. |

A page without a `headline-figure` slot, such as the one-card panel, gets the whole headline in the `headline` slot as before. Every one of these lookups is null safe, so a page may carry any subset. The summary slots are plain paragraphs, not a live region (D-15).

## Browser script

`frontend/dlrcore/static/dlrcore/live.js`: plain JavaScript, no library, no build step, 25,311 bytes (a test caps it at 26 kB, `MAX_BYTES = 26 * 1000`). It runs only when the page has `main[data-live-root]`.

What it does:

- **Checks.** The initial payload and every answer pass one check: `schema` 1, a `database` object, and for every city a string `key`, `state` and `label`, a numeric `late_in_s` and a `late` object with a string `state`, with an entry for every card on the page. An initial payload that fails is treated as no payload: it is not aged, and the script fetches at once as on a Loading page. An answer that fails is a failed refresh. One tick that throws never stops the 15-second ticker, and one malformed city entry never stops the others. When applying an answer, a card that throws shows its late variant instead, or on the next tick if that throws too, so a card the script could not refresh never looks current. A failed refresh whose own handling throws still schedules the next refresh.
- **Ages.** Every 15 seconds it rewrites each card's age line from `age_s` plus the seconds elapsed on the browser's monotonic timer (`performance.now()`), counted from the last successful answer.
- **The late flip.** When elapsed seconds reach a card's `late_in_s`, the card swaps to its `late` variant (label, headline, amps line, role, icon, announcement). A card flips once. Only an answer with `late_in_s` above 0 puts a fresh state back.
- **Refresh in place.** It asks `GET /api/ratings/` every `refresh_after_s` seconds (2 minutes, never faster than every 60), chained with a timer, one request at a time, `cache: no-store`, and aborts a request that takes 10 seconds. An answer with `schema` 1 and the expected shape is applied: every value comes from the server, the elapsed counter restarts, and a changed label is announced. Any failure (network, status, bad body, timeout) shows the `server` banner with the last good time and keeps every value.
- **Banners.** From a good answer it shows the `database` or `never` banner as `database` says, or none. At most one banner shows.
- **Hidden tab.** While the tab is hidden both timers stop and no request is made. When it is visible again, and when a page is restored from the back-forward cache, ages are recomputed at once and a request is made at once.
- **The owner's sleep choice (conservative).** If that request on return fails, every card shows its Data late variant until a refresh succeeds. The browser's monotonic timer may not count time while a computer sleeps, so no card is trusted to look current without a fresh answer. The cost, accepted by the owner: during a real outage, switching tabs and back marks every card Data late, even a card whose rating is under 90 minutes old. A failed scheduled refresh alone marks nothing late. The decision is recorded in `ISO-9241-TRACEABILITY.md` (residual risks) and proved by `SleepChoiceTests`.
- **Loading page.** A page served without a payload fetches at once instead of in 2 minutes. If that first request fails, each card shows its entry from `dlr-unavailable-payload` and the `never` banner, because no rating was ever shown and the `server` banner's "last successful update" would be untrue.
- **Card slots (overview).** On every answer and on the late flip it writes each card's `headline-figure` and `headline-words` (hiding the words slot when `headline_words` is null; on a card without a `headline-figure` slot it writes `headline` as before), shows `provisional` exactly when `is_provisional` is true, and shows `until` exactly when `current_until_display` is a string, writing it into `until-time`. The late flip hides `until`, keeps `provisional` and shows the late variant's figure and words, so a late card never says "Current until". A slot a page does not have is skipped.
- **Summary recount.** `renderSummary()` recounts both summary lines from the `data-state` of every `[data-city]` card, in card order, using the label words of the newest valid answer's `summary` block (or the unavailable payload's when no good answer was applied). It runs after every tick, every applied answer, `showAllLate` and `showUnavailable`, so a card that turns Data late offline is counted late within one 15-second tick. While any card is Loading it leaves the server's text; if neither payload has a summary, or on any error, it blanks both lines rather than leave a count that might contradict a card. It does nothing on a page without the two summary slots. The summary is not a live region (D-15), and an error inside it never stops the ticker.
- **Global.** It exposes `window.DLRLive` with `agePhrase`, `ageWords` and `summaryLines`, frozen, for tests and for a page script that needs the same phrase. `summaryLines(summary, cards)` takes the `summary` block and a list of `{name, state}` in card order and returns `{count, named}`; it follows the same rules as the Python `summary_lines`, with the same separators (U+00B7, `, ` and `: `).

What it never does: read the desktop clock (no `Date`), compose state wording (its only wording of its own is the age phrase and the separators), write HTML (it sets text and attributes only; banners are cloned from server templates), move focus, scroll, reload the page, open a dialog (`alert`, `confirm`, `prompt`), play a sound, store anything in the browser, or do arithmetic on rating values. `dlrcore/tests/test_script_static.py` reads the script as text and forbids the token for each of these (`Date`, `innerHTML`, `location.reload`, `scrollTo`, `.focus(`, `localStorage`, `rating_amps`, `alert(`, `confirm(`, `prompt(`, `new Audio` and the others), and forbids state labels, banner sentences and the card's fixed phrases (`Current until`, `Provisional`, `Model estimate`) in the code.

Composing an age line. `age_text` holds fixed text only, so a script or template that shows the age composes it:

1. If `age_text` is a string, show it.
2. Otherwise, if `age_s` is a number and the prefix is a string, show `<prefix> <age phrase of floor((age_s + elapsed seconds) / 60) minutes>`. The prefix is `age_prefix` normally and `late.age_prefix` once the card shows its late variant.
3. Otherwise show the dash.

`age_line` is rules 1 and 2 evaluated by the server for the moment the answer was built.

### Opting a page in

1. Extend `dlrcore/base.html`.
2. In the view, read through the data layer and build the payload (see the worked example at the top of "Python interface").
3. Always build the payload, then pass `live` True, `loading`, `panel_cities` (the keys of the cities the page shows), `generated_display` (from the payload) and for each panel `city` (that city's entry of the payload). Then, by case:
   - Normal page: also pass `payload`, `banner` (from `banner_for`) and `unavailable_payload` = `build_unavailable_payload()`.
   - Loading shell (`never_had_data and timed_out`): pass `loading` True, do not pass the `payload` or `banner` keys at all, and pass the payload you built as `unavailable_payload` (in that case every city in it is already `data_unavailable`).

   The worked example at the top of "Python interface" is exactly this.
4. Render one `_city_panel.html` per city shown. The script finds panels by `data-city` and ignores cities the page does not show.
5. Use `never_cache` on the view so a reload never shows a stored page. The foundation's page views use `never_cache` only and add no method restriction; a new page may add `require_GET`. (`GET only, 405 otherwise` is a rule of the JSON endpoint.)

A page that does none of this still gets the shell and the stylesheet, and the script does nothing.

## Tests you can reuse

- `PlaywrightTestCase` (`dlrcore.tests.browser`): a live Django server in a thread of the test process plus one headless Chromium per test class. `new_page(width=1366, height=768)` returns a page in a fresh context with service workers blocked. `stub_fetch(rows=None, error=None)` replaces `dlrcore.supabase.fetch` for the rest of the test and returns the mock (change `.return_value` or `.side_effect` to change later answers). `panel_text(page, city_key, slot)` returns the text of one `data-slot` in one city's panel. It clears the cache before each test, and it skips with the install message when Chromium is missing. Tag the classes `@tag("browser")` so `--exclude-tag browser` leaves them out.
- Faking the database in a plain Django test: `mock.patch("dlrcore.supabase.fetch", return_value=rows)` for an answer, or `side_effect=UpstreamError("timeout")` (from `dlrcore.supabase`; the argument is the `kind`) for a timed-out request. The Loading shell needs that timeout on the first read with an empty cache, so call `django.core.cache.cache.clear()` in `setUp` (the cache is the default `LocMemCache`; `PlaywrightTestCase` already clears it). `UpstreamError("connection")` gives a fast failure, which is Data unavailable, not Loading. Tests run with `manage.py test <app>` from `frontend/`.
- `LiveTestCase` (in `dlrcore/tests/test_live_browser.py`): helpers on top of `PlaywrightTestCase` for pages under Playwright's fake clock, such as `load`, `poll`, `jump`, `banner_text` and `ttl_zero`.
- `dlrcore/tests/fixtures.py`: `row()` builds a fresh `latest_rating` row with all ten columns (any column overridable); `day_ahead_row()` does the same for `day_ahead_upcoming`; `CITY_KEYS`; `without(row, *keys)` drops columns; the named rows such as `ROW_WEATHER_BASED`, `ROW_BELOW_NORMAL`, `ROW_FALLBACK_G4`, `ROW_LATE_91`; `rows_all_four()` and `rows_three_cities()`.
- `dlrcore/tests/age_phrase_vectors.json`: 12 vectors (`minutes`, `short`, `words`) that the Python helpers and the browser script are both tested against. A detail script that renders an age phrase should use `window.DLRLive.agePhrase` or add vectors here.
- `dlrcore/tests/summary_vectors.json`: eight named vectors (`name`, `cards` as display name and state code in card order, `count` and `named`) that `summary_lines` is tested against. The script's composer, `window.DLRLive.summaryLines`, is tested on the same file (`SummaryVectorScriptTests` in `homepage/test_overview_browser.py`), so the Python and the script halves cannot drift apart.
- `ONE_CARD_URL` and `one_card_path(city)` in `dlrcore.tests.browser`: the test page that renders one city's `_city_panel.html`. It is `/history/` today, because the overview replaced Home at the root; when dashboard-detail replaces History, `ONE_CARD_URL` is the one line to change. `LiveTestCase.load` opens it. For the overview itself, `OverviewLiveTestCase` in `homepage/test_overview_browser.py` adds `load_overview`, `card_text`, `card_hidden` and `summary`.
- Page-wide guards. `every_page_response(client)` in `dlrcore/tests/test_wording.py` yields `(label, response)` pairs for the Overview, History and Forecast in every state; it drives the wording guard (no engineering words on any page state) and the guard that the key and the database host appear in no response (`test_no_secret_in_output.py`). A new page needs its states in there so both guards cover it. The static-file leak check covers every static file under `frontend/` by itself. The cross-city scan (`test_no_cross_city.py`) reads the `dlrcore` and `homepage` directories; a new app needs adding to its `SCANNED` tuple. Both files are foundation tests, so the detail workstream does not edit them: it asks software-dashboard to add its page states and its app (see "Changing the foundation"), and until then runs the same checks in its own tests.

## Changing the foundation

- **Keys are only ever added.** A new key in the payload is a compatible change: the script and every consumer ignore keys they do not know. This document gets the new key in the same change, and the document test fails until it does.
- **A rename, a removal or a change of meaning bumps `schema` to 2.** That is a breaking change for both workstreams. It is planned in `software-dashboard`, with the detail workstream consulted, and the script's check (`schema` equals 1) moves with it.
- **dashboard-detail asks, it does not edit.** It does not change `dlrcore`. It asks for new reads or fields through software-dashboard: for example the `city_rating` window of DATA-03, `day_ahead_status` of DATA-04, or the `band_source` column for Technical details. Each becomes a new function on the data layer (or a new key), planned and tested there.
- **Files `dlrcore` and the shell own:** everything under `frontend/dlrcore/` (Python modules, `templates/dlrcore/`, `static/dlrcore/live.js`, the tests), and `frontend/homepage/static/css/style.css` for its token block and shared component rules. The detail workstream adds its own app, templates, stylesheet and tests beside them. Its ROADMAP expects its app in `INSTALLED_APPS` and a URL include in `frontend/frontend/urls.py`; those are one-line additions to shared project files and are told to software-dashboard when made.
- **A head block for a second stylesheet** is the one template change the detail workstream is known to need that the shell does not offer today. It is an additive change to `base.html`, made in software-dashboard.
- **The wording rule applies to new pages.** State names, banner sentences and reasons come from the server. A detail script holds no state wording of its own.
