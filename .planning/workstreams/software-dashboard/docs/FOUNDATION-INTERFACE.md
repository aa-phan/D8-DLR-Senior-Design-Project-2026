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
- It always answers HTTP 200 with a payload. A database failure is a state inside the payload (`database.reachable` false, a city in the `data_late` or `data_unavailable` state), never an error status. A consumer that gets any other status or a body it cannot read is looking at a failure of the Django server itself, not of the database.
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
        "amps_line": "1,825 A per wire",
        "age_prefix": "Last updated",
        "announce": "Austin, data late, use normal rating"
      }
    }
  ]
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
| `amps_line` | string | The current on each wire. For `weather_based` and `below_normal` it is the rating and the normal rating, `2,150 A per wire · normal 1,825 A` (the separator is a middle dot, U+00B7). For `normal_in_use` and `data_late` it is the normal rating only, `1,825 A per wire`. A late card never carries a weather-based figure. | the city has no row, its normal rating is missing or not above zero, or the state is `data_unavailable` | whole amps, thousands separator, "A per wire" |
| `reasons` | array of strings | Plain-language reasons the rating fell back to normal, in the fixed order of the safety checks. At most six lines. Never a check code. | never; it is an empty array unless `state` is `normal_in_use` | none |
| `age_prefix` | string | The words before the age: `Updated` for a current rating, `Last updated` for `data_late`. | the state is `data_unavailable` | none |
| `age_s` | integer | How old the rating is, in whole seconds, as of the moment the server built the answer. It already includes how long Django held the row. | there is no row, the row has no readable age, or the state is `data_unavailable` | seconds |
| `age_text` | string | Fixed text shown in place of an age phrase. Set only when there is no row (`No rating received yet`) and for `data_unavailable` (`Can't show a rating for Austin right now. This page updates automatically when the rating is back.`). It never holds an age phrase such as `12 min ago`. | the city has a row (always null for `weather_based`, `below_normal`, `normal_in_use`, and for a late row) | none |
| `age_line` | string | The whole age line as of the moment the server built the answer: `age_text` when that is set, otherwise `age_prefix`, a space and the age phrase (`Updated 12 min ago`). | no fixed text and no age: the page shows a dash with the hidden words "No data" | none |
| `late_in_s` | integer | How many whole seconds remain until the rating reaches 90 minutes of effective age. 0 means it is already late. It is always 0 for `data_late` and `data_unavailable`. | never | seconds |
| `current_until_display` | string | When the rating stops being current: 90 minutes after the row's `valid_time`. | the state is `data_late` or `data_unavailable`, or `valid_time` cannot be read | Central Time, 12-hour clock, `CST` or `CDT`, time of day only |
| `is_provisional` | boolean | True only when the row's `is_provisional` column is exactly true. | never; it is false for `data_unavailable` | none |
| `announce` | string | The sentence a screen reader gets for the state as it was when the answer was built: city, label, headline and, when there is an age, the age in words, lower case and comma separated. | never | none |
| `late` | object | What the card shows once it turns late. See the next table. | never | none |

#### late

The late variant is what the script swaps in when `late_in_s` runs out. For a city that is already late or unavailable it equals the state itself.

| Field | Type | Meaning | Null when | Unit |
|---|---|---|---|---|
| `state` | string | `data_late`, or `data_unavailable` when the database was never reached or the normal rating is unknown. | never | none |
| `role` | string | Always `caution`. | never | none |
| `label` | string | `Data late` or `Data unavailable`. | never | none |
| `headline` | string | Always `Use normal rating`. | never | none |
| `amps_line` | string | The normal rating only, for example `1,825 A per wire`. | the normal rating is unknown, or `state` is `data_unavailable` | whole amps, thousands separator, "A per wire" |
| `age_prefix` | string | `Last updated`. | `state` is `data_unavailable` | none |
| `announce` | string | The sentence the script announces when the card flips: city, label and headline. It has no age; the script appends `, last updated <age in words>` when the city has an age. | never | none |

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
| `data_unavailable` | `caution` | Data unavailable | `Use normal rating` | the database was never reached, or the normal rating is unknown |
