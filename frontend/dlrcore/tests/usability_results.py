"""Aggregation of the usability evidence for criterion 3 (UI-03, UI-17, UI-19, SW-NF3; D-08, D-13).

``manage.py check_results`` is the phase gate for criterion 3. It stays non-zero until the human
sessions, the domain review and the live checks are recorded, and it cannot be satisfied by bars
that were edited after the first session. Everything that parses, dates, scores or compares lives
here, so the command stays thin and every rule can be tested without a browser or a database.

The pre-registered bars are the lines starting ``- BAR-`` inside the "Pre-registered bars" section
of TEST-RESULTS.md. The literal prefix appears nowhere else in that document, so the time of the
last commit that changed such a line (``git log -G``) is the time the bars last changed (UI-17).
"""

import csv
import io
import re
import shutil
import statistics
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

from django.conf import settings

from .usability_fixtures import answer_key
from .valuematch import CITIES

WORKSTREAM = Path(settings.BASE_DIR).parent / ".planning" / "workstreams" / "software-dashboard"
DOCS_DIR = WORKSTREAM / "docs"
RESULTS_PATH = DOCS_DIR / "TEST-RESULTS.md"
SHEET_PATH = DOCS_DIR / "USABILITY-RECORDING-SHEET.csv"
REVIEW_PATH = DOCS_DIR / "DOMAIN-REVIEW.md"
REQUIREMENTS_PATH = WORKSTREAM / "REQUIREMENTS.md"
PHASE_DIR = WORKSTREAM / "phases" / "03-integration-and-usability-review"
REPO_ROOT = Path(settings.BASE_DIR).resolve().parent

BARS_HEADING = "## Pre-registered bars"
BAR_PREFIX = "BAR-"
OPEN_TAGS = ("human", "results", "invalid")

_BAR_LINE = re.compile(r"^- (BAR-[A-Z0-9-]+)(.*)$")

# D-03: testers are numbers only. The sheet has no name, contact or notes column.
SHEET_HEADER = (
    "tester", "status", "session_start", "viewport", "browser", "exposure_s",
    "q_normal", "q_late", "q_above",
    "t1_answer", "t1_s", "t2_answer", "t2_s", "t3_done", "t3_s",
    "satisfaction",
)  # fmt: skip
TESTER = re.compile(r"^(T[1-9]|R1)$")
VALID, DISCARDED, PENDING = "valid", "discarded", "PENDING-HUMAN"
STATUSES = (VALID, DISCARDED, PENDING)
VIEWPORTS = ("1920x1080", "1366x768")
BROWSERS = ("chrome", "chromium")
EXPOSURE_RANGE = (Decimal("4.9"), Decimal("5.6"))
CAP, NA, NONE_ANSWER = "cap", "n/a", "none"
DISPLAY_NAMES = {name.casefold(): name for _key, name in CITIES}
QUESTIONS = ("normal", "late", "above")
TASK_COUNT = 3
FIVE = 5  # testers whose figures decide UI-03 and UI-17
PASS, FAIL, NOT_RUN = "pass", "fail", "not run"


@dataclass(frozen=True)
class Paths:
    """Where the gate reads from. Tests build one over a temporary directory."""

    results: Path
    sheet: Path
    review: Path
    requirements: Path
    phase_dir: Path


def default_paths():
    return Paths(
        results=RESULTS_PATH,
        sheet=SHEET_PATH,
        review=REVIEW_PATH,
        requirements=REQUIREMENTS_PATH,
        phase_dir=PHASE_DIR,
    )


@dataclass
class Evaluation:
    """What the gate found: open items as (tag, text), the bars, their commit time and the scores."""

    items: list = field(default_factory=list)
    bars: dict = field(default_factory=dict)
    bars_committed_at: datetime | None = None
    scores: dict = field(default_factory=dict)


def _split_bar(key, rest):
    """The (value, words) of one bar line: ``: value | words`` or ``(words)``."""
    rest = rest.strip()
    if rest.startswith(":"):
        value, _bar, words = rest[1:].partition("|")
        return value.strip(), words.strip()
    if rest.startswith("(") and rest.endswith(")"):
        return "", rest[1:-1].strip()
    raise ValueError(f"{key}: a bar line is '- KEY: value | words' or '- KEY (words)'")


def _bars_section(text):
    """The lines of the Pre-registered bars section and the lines outside it, as two lists."""
    inside, outside, in_section = [], [], False
    for line in text.splitlines():
        if line.startswith("## "):
            in_section = line.strip() == BARS_HEADING
        (inside if in_section else outside).append(line)
    return inside, outside


def parse_bars(text):
    """Every bar as ``{key: (value, words)}``.

    Raises ValueError for a bar prefix outside the Pre-registered bars section (so editing prose can
    never look like a change to a bar, and a stray bar line cannot dodge the date check), for a bar
    line that is not in the documented form, and for a document with no such section.
    """
    inside, outside = _bars_section(text)
    stray = [line for line in outside if BAR_PREFIX in line]
    if stray:
        raise ValueError(f"a bar line sits outside the Pre-registered bars section: {stray[0][:60]}")
    if not any(line.strip() == BARS_HEADING for line in text.splitlines()):
        raise ValueError(f"the document has no '{BARS_HEADING}' section")
    bars = {}
    for line in inside:
        if BAR_PREFIX not in line:
            continue
        found = _BAR_LINE.match(line)
        if not found:
            raise ValueError(f"a bar prefix inside the section is not a bar line: {line[:60]}")
        key, rest = found.groups()
        if key in bars:
            raise ValueError(f"{key} appears twice")
        bars[key] = _split_bar(key, rest)
    return bars


def bars_commit_time(path):
    """The commit time of the last commit that changed a bar line in ``path``, or None.

    None when git is not installed, the checkout is not a repository, or no commit changed a bar
    line yet. The time is the committer date, as an aware datetime.
    """
    git = shutil.which("git")
    if git is None:
        return None
    completed = subprocess.run(
        [git, "log", "-1", "--format=%cI", "-G", BAR_PREFIX, "--", str(path)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    stamp = completed.stdout.strip()
    if completed.returncode != 0 or not stamp:
        return None
    try:
        parsed = datetime.fromisoformat(stamp)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def _read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except (FileNotFoundError, NotADirectoryError):
        return None


# --- the recording sheet ---------------------------------------------------------------------


def answer_set(text):
    """A spoken answer as a set of case-folded city names, order and spacing ignored.

    ``none`` is the empty set. A name that is not one of the four displayed names raises
    ValueError, so a mistyped cell is reported instead of silently scored wrong.
    """
    parts = [part.strip().casefold() for part in text.split(";")]
    parts = [part for part in parts if part]
    if not parts:
        raise ValueError("is empty")
    if NONE_ANSWER in parts:
        if len(parts) > 1:
            raise ValueError("mixes 'none' with a city")
        return frozenset()
    unknown = [part for part in parts if part not in DISPLAY_NAMES]
    if unknown:
        raise ValueError(f"names an unknown city '{unknown[0]}'; use {', '.join(DISPLAY_NAMES.values())}")
    return frozenset(parts)


def _decimal(raw):
    try:
        value = Decimal(raw)
    except InvalidOperation:
        raise ValueError(f"'{raw}' is not a number") from None
    if not value.is_finite():
        raise ValueError(f"'{raw}' is not a number")
    return value


def _start(raw):
    try:
        moment = datetime.fromisoformat(raw)
    except ValueError:
        raise ValueError(f"'{raw}' is not an ISO 8601 date and time") from None
    if moment.tzinfo is None:
        raise ValueError(f"'{raw}' has no UTC offset")
    return moment


def _choice(options):
    def parse(raw):
        if raw not in options:
            raise ValueError(f"'{raw}' is not one of {', '.join(options)}")
        return raw

    return parse


def _exposure(raw):
    value = _decimal(raw)
    low, high = EXPOSURE_RANGE
    if not low <= value <= high:
        raise ValueError(f"{raw} s is outside {low} to {high} s")
    return value


def _seconds(raw):
    if raw.casefold() == CAP:
        return CAP
    value = _decimal(raw)
    if value < 0:
        raise ValueError(f"'{raw}' is negative")
    return value


def _spoken(raw):
    return CAP if raw.casefold() == CAP else answer_set(raw)


def _answer(raw):
    return answer_set(raw)


def _yes_no(raw):
    folded = raw.casefold()
    if folded not in ("yes", "no"):
        raise ValueError(f"'{raw}' is not yes or no")
    return folded == "yes"


def _rating(raw):
    if not re.fullmatch(r"[1-5]", raw):
        raise ValueError(f"'{raw}' is not a whole number from 1 to 5")
    return int(raw)


def _parse_cell(tester, column, raw, parse, problems, *, allow_na=False):
    """The parsed value of one cell, or None with a problem recorded.

    An empty cell is [human] (a person has not filled it); a cell that is there but wrong is
    [invalid]. ``n/a`` is accepted only where the caller allows it (R1, timed tasks only).
    """
    raw = (raw or "").strip()
    if not raw:
        problems.append(("human", f"{tester}: {column} is empty"))
        return None
    if allow_na and raw.casefold() == NA:
        return NA
    try:
        return parse(raw)
    except ValueError as why:
        problems.append(("invalid", f"{tester}: {column} {why}"))
        return None


def _parse_valid_row(source, problems):
    """The typed fields of one row marked valid. Every cell problem goes into ``problems``."""
    tester = source["tester"]
    timed_only = tester.startswith("R")  # R1 may skip the five-second part and the rating

    def cell(column, parse, *, na=False):
        return _parse_cell(tester, column, source.get(column), parse, problems, allow_na=na)

    parsed = {
        "start": cell("session_start", _start),
        "viewport": cell("viewport", _choice(VIEWPORTS)),
        "browser": cell("browser", _choice(BROWSERS)),
        "exposure": cell("exposure_s", _exposure, na=timed_only),
        "five": {
            "normal": cell("q_normal", _answer, na=timed_only),
            "late": cell("q_late", _answer, na=timed_only),
            "above": cell("q_above", _answer, na=timed_only),
        },
        "t1": (cell("t1_answer", _spoken), cell("t1_s", _seconds)),
        "t2": (cell("t2_answer", _spoken), cell("t2_s", _seconds)),
        "t3": (cell("t3_done", _yes_no), cell("t3_s", _seconds)),
        "satisfaction": cell("satisfaction", _rating, na=timed_only),
    }
    return parsed


def load_sheet(path_or_text):
    """The sheet as ``(rows, problems)``.

    ``path_or_text`` is a Path or the CSV text. Each row is the raw cells plus, for a row marked
    valid, the typed fields. A bad header is one [invalid] problem and no rows. A bad row never
    raises: it becomes a problem naming the tester and the column, and a row whose tester number
    or status is unusable is left out of the rows so it can never be scored.
    """
    text = Path(path_or_text).read_text(encoding="utf-8") if isinstance(path_or_text, Path) else path_or_text
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != list(SHEET_HEADER):
        shown = ",".join(reader.fieldnames or []) or "no header"
        return [], [("invalid", f"recording sheet header is not the documented one ({shown})")]
    rows, problems, seen = [], [], set()
    for source in reader:
        row = {name: (source.get(name) or "").strip() for name in SHEET_HEADER}
        tester = row["tester"]
        if not TESTER.match(tester):
            problems.append(("invalid", f"{tester or '(blank)'}: tester must be T1 to T9 or R1"))
            continue
        if tester in seen:
            problems.append(("invalid", f"{tester}: appears twice on the sheet"))
            continue
        seen.add(tester)
        if row["status"] not in STATUSES:
            problems.append(("invalid", f"{tester}: status '{row['status']}' is not {', '.join(STATUSES)}"))
            continue
        if row["status"] == VALID:
            row.update(_parse_valid_row(row, problems))
        rows.append(row)
    return rows, problems


# --- scoring ---------------------------------------------------------------------------------


def at_least(value, bar):
    """Exact comparison: ``value`` (Fraction or Decimal) is at least the bar text."""
    return Fraction(value) >= Fraction(Decimal(bar))


def at_most(value, bar):
    return Fraction(value) <= Fraction(Decimal(bar))


def _scored(rows, group):
    """The valid rows of one group: T testers (the figures) or the R1 repeat."""
    return [r for r in rows if r["status"] == VALID and r["tester"].startswith(group)]


def _fold(names):
    return frozenset(name.casefold() for name in names)


def score_five_second(rows, key_a, bars, *, required=FIVE, group="T"):
    """UI-03: a tester is correct only with all three answers exactly right (BAR-RULE-UI03)."""
    valid = _scored(rows, group)
    needed = int(bars["BAR-UI03-MIN-CORRECT"][0])
    testers, questions, correct, complete = [], dict.fromkeys(QUESTIONS, 0), 0, True
    for row in valid:
        marks = {}
        for question in QUESTIONS:
            given = row["five"][question]
            ok = given == _fold(key_a[question]) if isinstance(given, frozenset) else None
            marks[question] = ok
            questions[question] += 1 if ok else 0
        done = None not in marks.values()
        complete = complete and done
        right = all(marks.values()) if done else None
        correct += 1 if right else 0
        testers.append({"tester": row["tester"], **marks, "correct": right})
    runnable = len(valid) == required and complete
    verdict = (PASS if correct >= needed else FAIL) if runnable else NOT_RUN
    return {
        "testers": testers, "questions": questions, "correct": correct,
        "n": len(valid), "needed": needed, "verdict": verdict,
    }  # fmt: skip


def _task_outcome(row, number, key_b, cap):
    """(success, seconds) of one task for one row; (None, None) when the row has not filled it."""
    answer, seconds = row[f"t{number}"]
    if answer is None or seconds is None:
        return None, None
    in_time = seconds != CAP and seconds <= cap
    if number == TASK_COUNT:
        return (answer is True and in_time), seconds
    wanted = _fold(key_b["not_trust" if number == 1 else "most_capacity"])
    return (answer == wanted and in_time), seconds


def score_tasks(rows, key_b, bars, *, required=FIVE, group="T"):
    """UI-17 response time: per task, successes out of attempts and the median of the successes.

    A wrong answer, an unfinished task ("cap") or a time over the cap is a failure, left out of the
    median and counted beside it (BAR-RULE-TASKS). A task with no success fails.
    """
    valid = _scored(rows, group)
    cap = Decimal(bars["BAR-TASK-CAP-S"][0])
    limit = bars["BAR-RT-MEDIAN-S"][0]
    tasks, complete = [], True
    for number in range(1, TASK_COUNT + 1):
        outcomes = [_task_outcome(row, number, key_b, cap) for row in valid]
        complete = complete and all(success is not None for success, _ in outcomes)
        times = [seconds for success, seconds in outcomes if success]
        median = statistics.median(times) if times else None
        if median is None:
            verdict = FAIL
        else:
            verdict = PASS if at_most(median, limit) else FAIL
        tasks.append(
            {
                "task": number,
                "attempts": len(valid),
                "successes": len(times),
                "failures": len(valid) - len(times),
                "median_s": median,
                "verdict": verdict,
            }
        )
    runnable = len(valid) == required and complete
    if not runnable:
        verdict = NOT_RUN
        for task in tasks:
            task["verdict"] = NOT_RUN
    else:
        verdict = PASS if all(task["verdict"] == PASS for task in tasks) else FAIL
    return {"tasks": tasks, "n": len(valid), "limit_s": limit, "cap_s": cap, "verdict": verdict}


def satisfaction_mean(rows, bars, *, required=FIVE, group="T"):
    """UI-17 satisfaction: the mean of the 1 to 5 ratings against the bar, compared exactly."""
    valid = _scored(rows, group)
    testers = [{"tester": row["tester"], "rating": row["satisfaction"]} for row in valid]
    ratings = [t["rating"] for t in testers if isinstance(t["rating"], int)]
    minimum = bars["BAR-SAT-MEAN"][0]
    runnable = len(valid) == required and len(ratings) == len(valid) and bool(valid)
    if not runnable:
        return {"testers": testers, "n": len(valid), "mean": None, "minimum": minimum, "verdict": NOT_RUN}
    exact = statistics.mean(Fraction(rating) for rating in ratings)
    mean = Decimal(exact.numerator) / Decimal(exact.denominator)
    verdict = PASS if at_least(exact, minimum) else FAIL
    return {"testers": testers, "n": len(valid), "mean": mean, "minimum": minimum, "verdict": verdict}


def evaluate(paths, *, bars_committed_at=None):
    """Read the evidence and list what is still open. ``bars_committed_at`` lets a test skip git."""
    result = Evaluation()
    text = _read(paths.results)
    if text is None:
        result.items.append(("human", "TEST-RESULTS.md not written"))
        return result
    try:
        result.bars = parse_bars(text)
    except ValueError as problem:
        result.items.append(("invalid", f"TEST-RESULTS.md: {problem}"))
        return result
    result.bars_committed_at = (
        bars_committed_at if bars_committed_at is not None else bars_commit_time(paths.results)
    )
    status = result.bars.get("BAR-STATUS", ("", ""))[0]
    if not status.startswith("confirmed"):
        shown = status or "missing"
        result.items.append(("human", f"bars not confirmed by the owner (BAR-STATUS is {shown})"))
    _evaluate_sheet(paths, result)
    return result


def _evaluate_sheet(paths, result):
    """Read the recording sheet: its problems, its open rows and the UI-03 and UI-17 scores."""
    text = _read(paths.sheet)
    if text is None:
        result.items.append(("human", "USABILITY-RECORDING-SHEET.csv not written"))
        return
    rows, problems = load_sheet(text)
    result.items.extend(problems)
    for row in rows:
        if row["status"] == PENDING:
            result.items.append(("human", f"{row['tester']}: session not recorded ({PENDING})"))
    now = datetime.now(timezone.utc)
    key_a, key_b = answer_key("a", now), answer_key("b", now)
    result.scores = {
        "five_second": score_five_second(rows, key_a, result.bars),
        "tasks": score_tasks(rows, key_b, result.bars),
        "satisfaction": satisfaction_mean(rows, result.bars),
        "r1_tasks": score_tasks(rows, key_b, result.bars, required=1, group="R"),
        "r1_satisfaction": satisfaction_mean(rows, result.bars, required=1, group="R"),
        "rows": rows,
    }
    count = result.scores["five_second"]["n"]
    if count > FIVE:
        result.items.append(
            ("invalid", f"{count} valid tester rows, expected five; mark the extra rows discarded")
        )
    parts = {"UI-03": ("five_second",), "UI-17": ("tasks", "satisfaction")}
    for code, names in parts.items():
        if count <= FIVE and any(result.scores[name]["verdict"] == NOT_RUN for name in names):
            result.items.append(
                ("human", f"{code} not run: {count} of {FIVE} valid tester rows complete")
            )
