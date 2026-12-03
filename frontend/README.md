# Frontend: DLR dashboard

A Django 5.2 dashboard that shows grid operators the current dynamic line rating of the four project cities (Austin, Corpus Christi, Midland, El Paso). The server renders every page. One small script keeps the values on screen honest between page loads: it counts each rating's age, turns a card to "Data late" when its rating is too old, and refreshes the values in place every 2 minutes.

The data comes from the Supabase rating database, which Django reads with the read-only publishable key. The key stays on the server; no page, script or response carries it.

## Pages

Open `/` for the overview of all four cities. History and Forecast take a city in the query string, for example `/history/?category=Austin`. The four accepted names are `Austin`, `Corpus Christi`, `Midland` and `El Paso`.

| Page | URL | Shows |
|---|---|---|
| Overview | `/` | Four city cards side by side in a fixed order (Austin, Corpus Christi, Midland, El Paso), and a summary line that counts the cities in each state and names the late and below-normal ones. Each card shows state, headline, amps per wire and how old the rating is. Refreshes in place. Each card opens its city. |
| City | `/city/<slug>/` | The link each card opens: the city detail page (the `citydetail` app). It opens with the same card as the overview, then why the rating is what it is (the three weather drivers or the reason the normal rating applies), the next-hour forecast, "About this rating" and a collapsed Technical details section. The sections refresh in place every 10 minutes and when a newer hour arrives. The slugs are `austin`, `corpus-christi`, `midland` and `el-paso`. An unknown slug shows the page with no city. |
| History | `/history/` | The one-city card for the city in the query string, with a note that rating history is not available on this page yet. |
| Forecast | `/forecast/` | The day-ahead outlook for the chosen city: up to four upcoming rows in Central Time, labelled as a planning estimate. It does not refresh in place; reload the page. |
| JSON | `/api/ratings/` | The data behind the cards for all four cities, as JSON. The browser script reads it. |

## What is in this folder

| Path | What it holds |
|---|---|
| `dlrcore/` | The shared package: the database client (`supabase.py`), the cached data layer (`datalayer.py`), the state rules (`states.py`), display formatting (`formatting.py`), the JSON contract and endpoint (`payload.py`, `views.py`), the page shell and city card (`templates/dlrcore/`), the browser script (`static/dlrcore/live.js`) and its tests. |
| `homepage/` | The three pages, their templates and the stylesheet (`static/css/style.css`). |
| `frontend/` | The Django project: `settings.py` and `urls.py`. |
| `requirements.txt` | Twelve exact pins, UTF-8. |

Read next:

- [`FOUNDATION-INTERFACE.md`](../.planning/workstreams/software-dashboard/docs/FOUNDATION-INTERFACE.md): the JSON contract, the Python, template and script interfaces, and the rules for changing them.
- [`DASHBOARD-REQUIREMENTS.md`](../.planning/workstreams/software-dashboard/docs/DASHBOARD-REQUIREMENTS.md): what the dashboard must do.
- [`ISO-9241-TRACEABILITY.md`](../.planning/workstreams/software-dashboard/docs/ISO-9241-TRACEABILITY.md): how each usability principle is met or proved.
- [`software-team-handoff.md`](../docs/integration/software-team-handoff.md): how to get access to the database.

## Set up

You need Python 3.12. Older versions do not work with this code.

macOS and Linux:

```
cd frontend
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m playwright install chromium
```

Windows:

```
cd frontend
py -3.12 -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python -m playwright install chromium
```

The rest of this file writes the macOS and Linux paths. On Windows use `.venv\Scripts\python` where it says `.venv/bin/python`.

- `requirements.txt` is saved as UTF-8, so `pip` reads it on every platform.
- `python -m playwright install chromium` downloads the browser the browser tests use: about 100 MB, once per machine, stored outside the repository (on macOS in `~/Library/Caches/ms-playwright`). Behind a corporate proxy you may need to set `PLAYWRIGHT_DOWNLOAD_HOST`. You only need it to run the browser tests; the app itself does not use it.
- A virtual environment created before the dashboard moved from Selenium to Playwright still has Selenium and its helper packages installed. They are unused and harmless. To drop them, delete the `.venv` folder and create it again with the commands above.

## Configure

Create a file named `.env` in the repository root (the folder that contains `frontend/`). Django loads it when it starts. A variable that is already set in your shell wins over the file.

`.env` is git-ignored. Never commit it, never paste it into a chat or give it to an AI assistant, and never copy its values into a document. This README, the handoff and the tests name the variables only.

| Variable | Needed | What it does |
|---|---|---|
| `SUPABASE_URL` | always | The project URL of the rating database. Ask the Data Science owner. |
| `SUPABASE_PUBLISHABLE_KEY` | always | The read-only publishable key. Ask the Data Science owner. Django sends it in the `apikey` header only, from the server. The older name `SUPABASE_KEY` is no longer read: if your `.env` still has it, rename it. |
| `DJANGO_DEBUG` | for local runs | `1`, `true` or `yes` turns debug on. Anything else, or nothing, leaves it off. Debug on serves static files from `runserver` and allows the default local hosts and the built-in development secret key. Never turn it on in a deployed copy. |
| `DJANGO_SECRET_KEY` | when debug is off | Django's signing secret. With debug on, or under the test runner, a fixed public development value is used instead. Make one with `python -c "import secrets; print(secrets.token_urlsafe(50))"`. |
| `DJANGO_ALLOWED_HOSTS` | when debug is off | Comma-separated host names the server answers to. With debug on and nothing set it defaults to `localhost` and `127.0.0.1`. With debug off and nothing set, every request is refused with HTTP 400. |

A minimal `.env` for local work, with each value replaced by the real one from the Data Science owner:

```
SUPABASE_URL=<project URL from the Data Science owner>
SUPABASE_PUBLISHABLE_KEY=<publishable key from the Data Science owner>
DJANGO_DEBUG=1
```

The app stops at start-up, naming the variable and never its value, when something required is missing:

- `SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY must be set in the repo-root .env or the host environment (see frontend/README.md).` Only the missing names are listed. A host that sets only the old `SUPABASE_KEY` gets this message.
- `DJANGO_SECRET_KEY is not set. Set it in the repo-root .env or the host environment (see frontend/README.md).` This appears when debug is off and no secret is set. For local work, set `DJANGO_DEBUG=1`.

An empty value counts as missing.

## Run

```
.venv/bin/python manage.py runserver
```

With `DJANGO_DEBUG=1` in `.env` this starts at `http://127.0.0.1:8000/`. Open `http://127.0.0.1:8000/` for the overview, or `http://127.0.0.1:8000/history/?category=Austin` for one city. The JSON is at `http://127.0.0.1:8000/api/ratings/`. For a single run without editing `.env`, put the variable in front of the command: `DJANGO_DEBUG=1 .venv/bin/python manage.py runserver` (macOS and Linux).

`runserver` restarts itself when a file changes, and a restart empties the data cache, so the next page reads the database again. `--noreload` avoids that.

## Test

Quick suite, no browser, a few seconds:

```
.venv/bin/python manage.py test dlrcore homepage --exclude-tag browser
```

Full suite, including the browser tests:

```
.venv/bin/python manage.py test
```

Only the browser tests:

```
.venv/bin/python manage.py test dlrcore.tests.test_live_browser --tag browser
```

The browser tests run the script in headless Chromium against a live Django server. They need the Chromium install step above. When Chromium is missing they skip, with a message that names the install command; a skipped test is not a pass, so read the skip count at the end of the run.

Tests need no `.env`. Under the test runner `settings.py` replaces the database address and the key with a fake key and an address that cannot be reached, so a test can neither send nor print a real key, and none reaches the real database. Every database read in a test is stubbed.

Three test files tie documents to the code: `test_docs.py` (the requirements document), `test_traceability.py` (the ISO 9241 list) and `test_interface_doc.py` (the interface document and this README). When one fails after a code change, update the document to match.

## How it runs

Django reads the database through one cache held in the server's memory. Every browser that is open shares it. One request per endpoint reads all four cities. An answer is reused for 2 minutes. After a failed request nothing is asked for 60 seconds, and the last good answer is shown meanwhile, aged correctly, with a banner. So the database sees at most one request per endpoint every 2 minutes in normal running, however many people have the page open.

**How long a page waits.** One database read waits at most 3.5 seconds in total (`SUPABASE_DEADLINE_S` in `frontend/frontend/settings.py`), however slowly the database or a name lookup answers. Inside that, connecting may take up to 3.05 seconds and each read up to 3 seconds (`SUPABASE_TIMEOUT`). So a page answers within the 5 seconds of UI-18 even when the database trickles data, and the UI-18 tests are in `dlrcore/tests/test_page_time_bound.py`.

**Process model.** The design assumes one server process running several threads, which is what `runserver` does. The cache and its lock live inside one process. If a host runs several worker processes, each keeps its own cache and the database requests multiply by the number of workers. To avoid that, run a single worker with several threads (for example `gunicorn --workers 1 --threads 4`, if gunicorn is chosen later; this phase adds no production server). Moving to a cache shared between processes is a change to `CACHES` in `settings.py`, plus a change to the freshness stamp in `dlrcore/datalayer.py`, which is a monotonic clock reading and only means something inside one process. The choice of hosting is not made yet; this is an open question for the owner.

**Continuous integration.** No workflow in `.github/workflows` runs the frontend tests, so the quick suite and the browser tests run only on developer machines until a job is added. A Linux job would install the browser with `python -m playwright install --with-deps chromium`. Adding that job is an open question for the owner.

## Known limitations

- **Waking from sleep, and the cost of the safe choice.** The script measures time with the browser's own monotonic timer, never the desktop clock, and that timer may not count the time a computer spends asleep. So when the page becomes visible again (a tab switch, a computer waking, or a page restored from the back button) the script asks Django for fresh values at once. If that request fails, every card shows "Data late" until a refresh succeeds. The owner chose this on purpose: no old rating may look current. The cost is that during a real outage, when the page cannot reach Django, switching to another tab and back marks every card "Data late", even a card whose rating is under 90 minutes old. While Django answers normally, switching tabs marks nothing late. One case is accepted as it stands (review WR-01, owner decision 2026-11-28): a computer that sleeps with the tab still visible may give the page no wake signal, so if the next refresh after waking fails, the cards keep their timer ages until the network returns. With the network up, the next refresh, at most 2 minutes after waking, corrects every age.
- **A request still waiting at the deadline is left to finish in the background.** The page stops waiting after 3.5 seconds and shows its Loading or banner state. The request itself runs in a background thread that ends when the database closes the connection or its own wait runs out. The 60-second back-off means at most one such request per endpoint starts each minute.
- **Forecast does not refresh in place.** Reload the page to see newer rows.
- **History is a placeholder.** It shows the current card and a note. The history chart belongs to the dashboard-detail workstream.
