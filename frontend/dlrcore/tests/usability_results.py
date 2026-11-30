"""Aggregation of the usability evidence for criterion 3 (UI-03, UI-17, UI-19, SW-NF3; D-08, D-13).

``manage.py check_results`` is the phase gate for criterion 3. It stays non-zero until the human
sessions, the domain review and the live checks are recorded, and it cannot be satisfied by bars
that were edited after the first session. Everything that parses, dates, scores or compares lives
here, so the command stays thin and every rule can be tested without a browser or a database.

An owner waiver (D-13) is a distinct disposition: the owner decided not to run a human check. It is
recognised only when the owner's record in TEST-RESULTS.md ("Known limits and waivers") and the
marker in the evidence file both say so, never from a missing or blank file. A waived check reads
"waived", never "pass" or "met", and the gate then exits 4 and never 0. The owner's decision to go
without the T&E skeleton works the same way: only a dated ``OWNER-NO-SKELETON`` line in the same
section counts, a missing or blank skeleton file alone stays open, and the gate then exits 4 at best.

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
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

from django.conf import settings

from .usability_fixtures import QUESTIONS_A, TASKS_B, answer_key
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
WAIVER_MARK = "WAIVED-BY-OWNER"  # the owner's marker in a file; a waived sheet row carries it as its status
VALID, DISCARDED, PENDING = "valid", "discarded", "PENDING-HUMAN"
STATUSES = (VALID, DISCARDED, PENDING, WAIVER_MARK)
VIEWPORTS = ("1920x1080", "1366x768")
BROWSERS = ("chrome", "chromium")
EXPOSURE_RANGE = (Decimal("4.9"), Decimal("5.6"))
CAP, NA, NONE_ANSWER = "cap", "n/a", "none"
DISPLAY_NAMES = {name.casefold(): name for _key, name in CITIES}
QUESTIONS = ("normal", "late", "above")
TASK_COUNT = 3
FIVE = 5  # testers whose figures decide UI-03 and UI-17
PASS, FAIL, NOT_RUN, INVALID, WAIVED = "pass", "fail", "not run", "invalid", "waived"
WAIVER_RECORD = "OWNER-WAIVER"  # '- OWNER-WAIVER: YYYY-MM-DD | UI-03, UI-17 | words' in the waivers section
WAIVERS_HEADING = "Known limits and waivers"
WAIVABLE = ("UI-03", "UI-17", "UI-19")  # the human checks the owner may waive (D-13)
SESSION_WAIVERS = ("UI-03", "UI-17")  # the recording sheet's sessions decide both
REVIEW_WAIVER = "UI-19"
EXIT_OPEN, EXIT_MISSED, EXIT_WAIVED = 1, 3, 4
_WAIVER_LINE = re.compile(rf"^- {WAIVER_RECORD}: (\d{{4}}-\d{{2}}-\d{{2}}) \| ([A-Z0-9, -]+) \| (.+)$")
# The owner may go without the T&E Software-section skeleton (D-11). Like a waiver, it is recognised only
# from this explicit dated line in the waivers section, never from a missing or blank file.
NO_SKELETON_RECORD = "OWNER-NO-SKELETON"  # '- OWNER-NO-SKELETON: YYYY-MM-DD | words'
_NO_SKELETON_LINE = re.compile(rf"^- {NO_SKELETON_RECORD}: (\d{{4}}-\d{{2}}-\d{{2}}) \| (.+)$")
SKELETON_LABEL = "T&E skeleton (D-11)"

# The checks whose verdict decides success criterion 3, in the order the report shows them.
V_UI03 = "UI-03"
V_RESPONSE = "Response time (UI-17)"
V_SATISFACTION = "Satisfaction (UI-17)"
V_LAG = "SW-F12 lag"
V_LIVE = "Live value match"
USABILITY_VERDICTS = (V_UI03, V_RESPONSE, V_SATISFACTION)
WAIVER_OF = {V_UI03: "UI-03", V_RESPONSE: "UI-17", V_SATISFACTION: "UI-17"}  # verdict name to waived ID

REVIEW_ROLES = ("grid operator", "Power Systems team member acting as an operator")
REVIEW_HEADER = ["#", "Requirement ID", "Finding", "Severity"]
RESULTS_HEADER = ["#", "Source", "Requirement ID", "Finding", "Disposition"]
FINDINGS_HEADING = "Findings by requirement ID"
HOW_TO_HEADING = "How to use this document"
FINDING_SOURCES = ("T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "R1", "Review", "Results")
MARKERS = {"PENDING-HUMAN": "human", "PENDING-RESULTS": "results", "PENDING-DETAIL": "detail"}
LIVE_FILE = "03-VALUE-MATCH-LIVE.md"
OBSERVATION_FILE = "03-OBSERVATION.md"
SKELETON_FILE = "03-TE-SKELETON.md"
CITY_COUNT = 4
LIVE_COUNTS = ("Mismatches", "Unclaimed", "Indeterminate", "Fields checked")  # numeric lines a live report must hold
_ID = re.compile(r"\*\*([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)+)\*\*")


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
    bars_dirty: bool = False  # a bar line differs from HEAD: the bars changed now, whatever the commit date says
    scores: dict = field(default_factory=dict)
    verdicts: dict = field(default_factory=dict)
    waivers: dict = field(default_factory=dict)  # {requirement ID: date}, the recognised waivers only
    no_skeleton: str | None = None  # the date of the owner's OWNER-NO-SKELETON record, once it is recognised

    @property
    def open_items(self):
        return [item for item in self.items if item[0] in OPEN_TAGS]

    @property
    def exit_code(self):
        """0 nothing open and every bar met, 1 anything open or invalid, 3 recorded but a bar missed,
        4 everything is recorded but an owner waiver stands in for a check.

        A verdict that is not a pass or a fail ("not run", "invalid") is never a pass: it reads as
        open, so a check nobody ran cannot close the gate. A recorded failure outranks a waiver, and
        a waiver (a recognised one, or a "waived" verdict) can never produce 0. The owner's record
        that the T&E skeleton is not coming counts the same way: it is exit 4 at best, never 0.
        """
        if self.open_items or not self.verdicts:
            return EXIT_OPEN
        values = set(self.verdicts.values())
        if values & {NOT_RUN, INVALID}:
            return EXIT_OPEN
        if FAIL in values:
            return EXIT_MISSED
        return EXIT_WAIVED if self.waivers or self.no_skeleton or WAIVED in values else 0

    @property
    def complete(self):
        return self.exit_code == 0

    @property
    def complete_with_waivers(self):
        return self.exit_code == EXIT_WAIVED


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


MAX_BAR_SECONDS = 3600  # an hour: a time bar beyond it is not a usability or hourly-refresh bar
REQUIRED_BARS = (
    "BAR-STATUS", "BAR-UI03-MIN-CORRECT", "BAR-RT-MEDIAN-S", "BAR-SAT-MEAN", "BAR-TASK-CAP-S", "BAR-LAG-S",
)  # fmt: skip


def validate_bars(bars):
    """[invalid] items for every required bar that is missing, not a number or not a sane bar.

    A bar that cannot be read must stop the gate with a message, not crash the scoring, and a bar
    that any result would meet (zero correct required, a median bar at or above the cap, a mean bar
    of 1) is no bar at all. The sane ranges: the UI-03 count 1 to 5, the median bar above 0 and below
    the cap, the cap above 0, both up to an hour, the mean between 1 (exclusive) and 5, the lag bar a
    whole number of seconds from 1 up to an hour.
    """
    problems = []

    def bad(key, why):
        problems.append(("invalid", f"TEST-RESULTS.md: {key} {why}"))

    def number(key):
        value = bars[key][0]
        try:
            return _decimal(value)
        except ValueError:
            bad(key, f"is '{value}', not a number")
            return None

    for key in REQUIRED_BARS:
        if key not in bars:
            bad(key, "is missing")
    if problems:
        return problems
    count = bars["BAR-UI03-MIN-CORRECT"][0]
    if not re.fullmatch(r"[0-9]+", count):
        bad("BAR-UI03-MIN-CORRECT", f"is '{count}', not a whole number")
    elif not 1 <= int(count) <= FIVE:
        bad("BAR-UI03-MIN-CORRECT", f"is {count}, outside 1 to {FIVE} (of {FIVE} testers)")
    median, cap, mean = (number(k) for k in ("BAR-RT-MEDIAN-S", "BAR-TASK-CAP-S", "BAR-SAT-MEAN"))
    if cap is not None and not 0 < cap <= MAX_BAR_SECONDS:
        bad("BAR-TASK-CAP-S", f"is {cap}, outside above 0 up to {MAX_BAR_SECONDS} s")
        cap = None
    if median is not None and not 0 < median <= MAX_BAR_SECONDS:
        bad("BAR-RT-MEDIAN-S", f"is {median}, outside above 0 up to {MAX_BAR_SECONDS} s")
    elif median is not None and cap is not None and median >= cap:
        bad("BAR-RT-MEDIAN-S", f"is {median}, not below the {cap} s cap, so every success would meet it")
    if mean is not None and not 1 < mean <= 5:
        bad("BAR-SAT-MEAN", f"is {mean}, outside above 1 up to 5 (ratings run 1 to 5)")
    lag = bars["BAR-LAG-S"][0]
    if not re.fullmatch(r"[0-9]+", lag) or not 1 <= int(lag) <= MAX_BAR_SECONDS:
        bad("BAR-LAG-S", f"is '{lag}', not a whole number of seconds from 1 up to {MAX_BAR_SECONDS}")
    return problems


def bar_history_gap(path):
    """Why the bar commit history of ``path`` cannot be read here, or None when it can.

    A tarball has no repository, a shallow clone cuts the history short, and a squash or rewrite can
    leave no commit that touched a bar line. Tests that read the real history skip on a reason
    instead of failing for something that has nothing to do with the code.
    """
    git = shutil.which("git")
    if git is None:
        return "git is not available on this machine"
    cwd = Path(path).resolve().parent

    def ask(*args):
        return subprocess.run([git, *args], cwd=cwd, capture_output=True, text=True, check=False)

    if ask("rev-parse", "--is-inside-work-tree").stdout.strip() != "true":
        return "this is not a git checkout"
    if ask("rev-parse", "--is-shallow-repository").stdout.strip() == "true":
        return "this is a shallow clone, so the history is incomplete"
    if not ask("log", "-1", "--format=%H", "-G", BAR_PREFIX, "--", str(path)).stdout.strip():
        return "no commit in this history changed a bar line"
    return None


def bars_uncommitted(path):
    """True when a bar line in ``path`` differs from HEAD (an edit that is not committed yet).

    ``parse_bars`` scores the working tree, but the committer date only knows committed bars, so an
    uncommitted edit must count as "the bars changed now" (UI-17). False when no bar line differs
    (a prose-only edit does not count). None when git is missing or cannot answer (not a
    repository, no commit yet): the caller reads that as "unknown", never as clean.
    """
    git = shutil.which("git")
    if git is None:
        return None
    cwd = Path(path).resolve().parent
    # Outside a repository ``git diff`` falls back to comparing two plain files, so first make sure
    # there is a repository with a HEAD to compare against.
    head = subprocess.run(
        [git, "rev-parse", "--verify", "--quiet", "HEAD"], cwd=cwd, capture_output=True, check=False
    )
    if head.returncode != 0:
        return None
    completed = subprocess.run(
        [git, "diff", "--quiet", "HEAD", "-G", BAR_PREFIX, "--", str(path)],
        cwd=cwd,
        capture_output=True,
        check=False,
    )
    if completed.returncode == 0:
        return False
    return True if completed.returncode == 1 else None  # 1: a bar line differs; more: git failed


def bars_commit_time(path):
    """The commit time of the last commit that changed a bar line in ``path``, or None.

    None when git is not installed, the checkout is not a repository, or no commit changed a bar
    line yet. The time is the committer date, as an aware datetime. A bar line that differs from
    HEAD is a change made now, so the time is the current time (the gate also refuses it outright,
    see ``Evaluation.bars_dirty``). The committer date can be forged (``GIT_COMMITTER_DATE``), so
    it is a weak guard that catches honest mistakes, not a tamper-proof record.
    """
    git = shutil.which("git")
    if git is None:
        return None
    if bars_uncommitted(path):
        return datetime.now(timezone.utc)
    completed = subprocess.run(
        [git, "log", "-1", "--format=%cI", "-G", BAR_PREFIX, "--", str(path)],
        cwd=Path(path).resolve().parent,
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


# --- owner waivers ---------------------------------------------------------------------------


def parse_waivers(text):
    """``({requirement ID: date}, problems)`` from the owner's records in TEST-RESULTS.md.

    A record is a line ``- OWNER-WAIVER: YYYY-MM-DD | UI-03, UI-17 | words`` inside the "Known limits
    and waivers" section; the same line elsewhere is not a record. A malformed line, a date that is not
    a date, an ID the owner cannot waive or an ID waived twice is [invalid], and that ID is not waived.
    """
    waivers, problems = {}, []
    for line in _sections(text).get(WAIVERS_HEADING, "").splitlines():
        if not line.startswith(f"- {WAIVER_RECORD}"):
            continue
        found = _WAIVER_LINE.match(line)
        if found is None:
            problems.append(
                ("invalid", f"TEST-RESULTS.md: a waiver record is '- {WAIVER_RECORD}: YYYY-MM-DD | IDs | words'")
            )
            continue
        when, identifiers, _words = found.groups()
        try:
            date.fromisoformat(when)
        except ValueError:
            problems.append(("invalid", f"TEST-RESULTS.md: the waiver date '{when}' is not a date"))
            continue
        for identifier in (part.strip() for part in identifiers.split(",")):
            if identifier not in WAIVABLE:
                problems.append(
                    ("invalid", f"TEST-RESULTS.md: '{identifier}' cannot be waived (only {', '.join(WAIVABLE)})")
                )
            elif identifier in waivers:
                problems.append(("invalid", f"TEST-RESULTS.md: {identifier} is waived twice"))
            else:
                waivers[identifier] = when
    return waivers, problems


def parse_no_skeleton(text):
    """``(date or None, problems)`` from the owner's OWNER-NO-SKELETON record in TEST-RESULTS.md.

    A record is a line ``- OWNER-NO-SKELETON: YYYY-MM-DD | words`` inside the "Known limits and
    waivers" section; the same line elsewhere is not a record. A malformed line, a date that is not a
    date or a second record is [invalid] and nothing is recognised.
    """
    found, problems = [], []
    for line in _sections(text).get(WAIVERS_HEADING, "").splitlines():
        if not line.startswith(f"- {NO_SKELETON_RECORD}"):
            continue
        matched = _NO_SKELETON_LINE.match(line)
        if matched is None:
            problems.append(
                ("invalid", f"TEST-RESULTS.md: a skeleton record is '- {NO_SKELETON_RECORD}: YYYY-MM-DD | words'")
            )
            continue
        try:
            date.fromisoformat(matched.group(1))
        except ValueError:
            problems.append(("invalid", f"TEST-RESULTS.md: the skeleton record date '{matched.group(1)}' is not a date"))
            continue
        found.append(matched.group(1))
    if len(found) > 1:
        problems.append(("invalid", f"TEST-RESULTS.md: {NO_SKELETON_RECORD} is recorded twice"))
        found = []
    return (found[0] if found else None), problems


def _settle_waiver(result, declared, identifiers, marked, where):
    """Recognise a waiver only when the owner's record and the file's marker agree.

    A marker with no record, or a record with no marker, is an [invalid] item and waives nothing.
    A file that is merely blank or missing never reaches here as ``marked``.
    """
    missing_record = [name for name in identifiers if name not in declared]
    recorded = [name for name in identifiers if name in declared]
    if marked and not missing_record:
        for name in identifiers:
            result.waivers[name] = declared[name]
        return True
    if marked:
        result.items.append(
            ("invalid", f"{where} is marked waived but TEST-RESULTS.md has no owner waiver for {', '.join(missing_record)}")
        )
    elif recorded:
        result.items.append(
            ("invalid", f"TEST-RESULTS.md records an owner waiver for {', '.join(recorded)} but {where} is not marked waived")
        )
    return False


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
        elif row["status"] == WAIVER_MARK:
            filled = [name for name in SHEET_HEADER[2:] if row[name]]
            if filled:  # a waiver carries no data: nothing is invented for a session that did not run
                problems.append(("invalid", f"{tester}: a row waived by the owner holds data ({', '.join(filled)})"))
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


def min_successes(bars, required=FIVE):
    """The successes a timed task needs: the UI-03 "N of five" count, scaled up to ``required`` testers.

    Rounded up, so the five testers need exactly the bar (4 of 5) and the single R1 repeat needs its
    one success. The bar is read from ``BAR-UI03-MIN-CORRECT``: no separate bar exists for it.
    """
    needed = int(bars["BAR-UI03-MIN-CORRECT"][0])
    return -(-needed * required // FIVE)  # ceiling of needed * required / FIVE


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
    median and counted beside it (BAR-RULE-TASKS says failures count against task success). A task is
    met only with enough successes and a median within the bar: the success count is the same
    "N of five testers" bar as UI-03 (``BAR-UI03-MIN-CORRECT``), scaled to the number of testers
    (one of one for the R1 repeat), so no new bar is needed. A task with too few successes fails
    whatever its median, and a task with no success fails.
    """
    valid = _scored(rows, group)
    cap = Decimal(bars["BAR-TASK-CAP-S"][0])
    limit = bars["BAR-RT-MEDIAN-S"][0]
    minimum = min_successes(bars, required)
    tasks, complete = [], True
    for number in range(1, TASK_COUNT + 1):
        outcomes = [_task_outcome(row, number, key_b, cap) for row in valid]
        complete = complete and all(success is not None for success, _ in outcomes)
        times = [seconds for success, seconds in outcomes if success]
        median = statistics.median(times) if times else None
        if median is None or len(times) < minimum:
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
    return {
        "tasks": tasks, "n": len(valid), "limit_s": limit, "cap_s": cap,
        "min_successes": minimum, "verdict": verdict,
    }  # fmt: skip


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
    if bars_committed_at is not None:  # a test injects the time and skips git
        result.bars_committed_at = bars_committed_at
    else:
        result.bars_dirty = bars_uncommitted(paths.results) is True
        result.bars_committed_at = bars_commit_time(paths.results)
    bar_problems = validate_bars(result.bars)
    if bar_problems:  # scoring needs every bar: stop here with the reasons, never a traceback
        result.items.extend(bar_problems)
        return result
    status = result.bars.get("BAR-STATUS", ("", ""))[0]
    bars_confirmed = status.startswith("confirmed")
    if not bars_confirmed:
        shown = status or "missing"
        result.items.append(("human", f"bars not confirmed by the owner (BAR-STATUS is {shown})"))
    declared, problems = parse_waivers(text)
    result.items.extend(problems)
    no_skeleton, skeleton_problems = parse_no_skeleton(text)
    result.items.extend(skeleton_problems)
    _evaluate_sheet(paths, result, declared)
    requirements = _read(paths.requirements)
    known = known_requirement_ids(requirements) if requirements is not None else None
    if known is None:
        result.items.append(("human", "REQUIREMENTS.md not found, so finding IDs cannot be checked"))
    review = _evaluate_review(paths, result, known, declared)
    _evaluate_findings(text, result, known, declared)
    dates_ok = _check_dates(result, review)
    _evaluate_phase_files(paths, result, no_skeleton)
    _set_verdicts(result, bars_confirmed=bars_confirmed, dates_ok=dates_ok)
    return result


# --- the recording sheet, as the gate reads it -------------------------------------------------


def _sessions_waived(rows, result):
    """True when all of T1 to T5 are marked waived. A mix of waived and other rows is [invalid]."""
    waived = {row["tester"] for row in rows if row["status"] == WAIVER_MARK}
    wanted = {f"T{number}" for number in range(1, FIVE + 1)}
    if waived and not wanted <= waived:
        result.items.append(
            ("invalid", "the owner's waiver must mark all of T1 to T5 on the sheet; some rows are waived and some are not")
        )
    return wanted <= waived


def _evaluate_sheet(paths, result, declared):
    """Read the recording sheet: its problems, its open rows and the UI-03 and UI-17 scores."""
    text = _read(paths.sheet)
    missing = text is None
    if missing:
        result.items.append(("human", "USABILITY-RECORDING-SHEET.csv not written"))
        rows = []
    else:
        rows, problems = load_sheet(text)
        result.items.extend(problems)
    for row in rows:
        if row["status"] == PENDING:
            result.items.append(("human", f"{row['tester']}: session not recorded ({PENDING})"))
    waived = _settle_waiver(
        result, declared, SESSION_WAIVERS, _sessions_waived(rows, result), "the recording sheet"
    )
    if waived:
        when = ", ".join(sorted({declared[name] for name in SESSION_WAIVERS}))
        result.items.append(("waived", f"UI-03 and UI-17 sessions waived by the owner ({when})"))
    now = datetime.now(timezone.utc)
    key_a, key_b = answer_key("a", now), answer_key("b", now)
    starts = [r["start"] for r in rows if r["status"] == VALID and isinstance(r.get("start"), datetime)]
    result.scores.update(
        {
            "five_second": score_five_second(rows, key_a, result.bars),
            "tasks": score_tasks(rows, key_b, result.bars),
            "satisfaction": satisfaction_mean(rows, result.bars),
            "r1_tasks": score_tasks(rows, key_b, result.bars, required=1, group="R"),
            "r1_satisfaction": satisfaction_mean(rows, result.bars, required=1, group="R"),
            "rows": rows,
            "first_session": min(starts) if starts else None,
        }
    )
    count = result.scores["five_second"]["n"]
    if count > FIVE:
        result.items.append(
            ("invalid", f"{count} valid tester rows, expected five; mark the extra rows discarded")
        )
    if waived:
        for name in ("five_second", "tasks", "satisfaction"):
            result.scores[name]["verdict"] = WAIVED
    parts = {"UI-03": ("five_second",), "UI-17": ("tasks", "satisfaction")}
    for code, names in parts.items():
        if missing or count > FIVE or waived:
            break
        if any(result.scores[name]["verdict"] == NOT_RUN for name in names):
            result.items.append(
                ("human", f"{code} not run: {count} of {FIVE} valid tester rows complete")
            )


# --- findings and the domain review --------------------------------------------------------------


def known_requirement_ids(text):
    """The requirement IDs REQUIREMENTS.md writes in bold, exactly as written."""
    return set(_ID.findall(text))


def _sections(text):
    """``{level-2 heading: the text under it}``, sub-headings included."""
    found, current = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            found[current] = []
        elif current is not None:
            found[current].append(line)
    return {heading: "\n".join(lines) for heading, lines in found.items()}


def _table(section, header, label):
    """``(found, rows, problems)`` for the first table in ``section`` with exactly this header."""
    found, rows, problems = False, [], []
    for line in section.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if not found:
            found = cells == header
            continue
        if all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
            continue
        if len(cells) != len(header):
            problems.append(
                ("invalid", f"{label}: a finding row has {len(cells)} cells, expected {len(header)}")
            )
            continue
        rows.append(dict(zip(header, cells)))
    return found, rows, problems


def _is_placeholder(row):
    return any(cell == PENDING for cell in row.values())


def check_findings(rows, known, label, *, sources=None):
    """[invalid] items for every finding with an unknown source, an empty ID or an unknown ID.

    IDs match ``known`` exactly (ASCII hyphen, upper case), so ``ui-03`` or an ID typed with an en
    dash is unknown. Every bad finding is reported, in whatever order the rows are listed. Rows
    still holding the placeholder are left to the marker check. ``known`` of None skips the ID test.
    """
    items = []
    for position, row in enumerate(rows, 1):
        if _is_placeholder(row):
            continue
        number = row.get("#") or str(position)
        if sources is not None and row.get("Source") not in sources:
            items.append(("invalid", f"{label}: finding {number} has unknown Source '{row.get('Source')}'"))
        identifier = row.get("Requirement ID", "")
        if not identifier:
            items.append(("invalid", f"{label}: finding {number} has no requirement ID"))
        elif known is not None and identifier not in known:
            items.append(
                ("invalid", f"{label}: finding {number} cites unknown requirement ID '{identifier}'")
            )
    return items


@dataclass
class Findings:
    rows: list = field(default_factory=list)
    no_findings: bool = False
    pending: bool = False
    found_table: bool = False
    waived: bool = False
    items: list = field(default_factory=list)


def _read_findings(section, header, label):
    """A findings section as Findings: its rows, the explicit 'No findings.', and structure items.

    A line starting ``WAIVED-BY-OWNER:`` says no findings were collected because the owner waived the
    sessions or the review; it is not 'No findings.' and never reads as one.
    """
    found, rows, problems = _table(section, header, label)
    result = Findings(rows=rows, found_table=found, items=problems)
    lines = [line.strip() for line in section.splitlines()]
    result.no_findings = "No findings." in lines
    result.waived = any(line.startswith(f"{WAIVER_MARK}:") for line in lines)
    result.pending = any(_is_placeholder(row) for row in rows)
    if result.no_findings and rows:
        result.items.append(("invalid", f"{label}: has both 'No findings.' and finding rows"))
    elif result.no_findings and result.waived:
        result.items.append(("invalid", f"{label}: has both 'No findings.' and a waiver line"))
    elif not rows and not result.no_findings and not result.waived:
        result.items.append(("human", f"{label}: write 'No findings.' or add a finding row"))
    return result


def parse_findings(text):
    """The "Findings by requirement ID" table of TEST-RESULTS.md as Findings."""
    section = _sections(text).get(FINDINGS_HEADING)
    if section is None:
        missing = [("invalid", f"TEST-RESULTS.md has no '{FINDINGS_HEADING}' section")]
        return Findings(items=missing)
    return _read_findings(section, RESULTS_HEADER, f"TEST-RESULTS.md '{FINDINGS_HEADING}'")


@dataclass
class DomainReview:
    reviewer: str | None = None
    role: str | None = None
    start: datetime | None = None
    findings: list = field(default_factory=list)
    no_findings: bool = False
    waived: bool = False
    items: list = field(default_factory=list)


def _line_field(text, label):
    found = re.search(rf"^- {re.escape(label)}:[ \t]*(.*)$", text, re.MULTILINE)
    return None if found is None else found.group(1).strip()


def parse_domain_review(text):
    """DOMAIN-REVIEW.md as a DomainReview: reviewer, role, start, findings and its own items.

    A missing or PENDING-HUMAN field is [human]; a role other than the two D-04 roles, or a start
    without a date, time and offset, is [invalid]. The findings are a table or the explicit line
    "No findings." (UI-19).

    A ``- Waiver: WAIVED-BY-OWNER`` line marks the review as waived by the owner. The fields and the
    findings are then not read, but a Review start that is a real date and time contradicts the marker
    and is [invalid]: nothing is recorded for a review that did not happen.
    """
    review = DomainReview()
    name = "DOMAIN-REVIEW.md"
    marker = _line_field(text, "Waiver")
    if marker is not None and marker.startswith(WAIVER_MARK):
        review.waived = True
        start = _line_field(text, "Review start") or ""
        try:
            _start(start)
        except ValueError:
            return review
        review.waived = False  # a contradiction waives nothing
        review.items.append(("invalid", f"{name}: marked waived but holds a Review start ({start})"))
        return review
    for label, attribute in (("Reviewer", "reviewer"), ("Reviewer role", "role"), ("Review start", "start")):
        value = _line_field(text, label)
        if value is None:
            review.items.append(("human", f"{name}: the '{label}' line is missing"))
        elif value in ("", PENDING):
            review.items.append(("human", f"{name}: {label} is not filled in"))
        elif attribute == "role" and value not in REVIEW_ROLES:
            review.items.append(
                ("invalid", f"{name}: Reviewer role '{value}' is not one of: {'; '.join(REVIEW_ROLES)}")
            )
        elif attribute == "start":
            try:
                review.start = _start(value)
            except ValueError as why:
                review.items.append(("invalid", f"{name}: Review start {why}"))
        else:
            setattr(review, attribute, value)
    section = _sections(text).get("Findings")
    if section is None:
        review.items.append(("human", f"{name}: there is no '## Findings' section"))
    elif PENDING in section:
        review.items.append(("human", f"{name}: Findings is not filled in"))
    else:
        findings = _read_findings(section, REVIEW_HEADER, f"{name} Findings")
        review.findings = findings.rows
        review.no_findings = findings.no_findings
        review.items.extend(findings.items)
    return review


def _evaluate_review(paths, result, known, declared):
    text = _read(paths.review)
    if text is None:
        result.items.append(("human", "DOMAIN-REVIEW.md not written"))
        result.scores["review"] = None
        _settle_waiver(result, declared, (REVIEW_WAIVER,), False, "DOMAIN-REVIEW.md")
        return None
    review = parse_domain_review(text)
    result.items.extend(review.items)
    result.items.extend(check_findings(review.findings, known, "DOMAIN-REVIEW.md"))
    result.scores["review"] = review
    if _settle_waiver(result, declared, (REVIEW_WAIVER,), review.waived, "DOMAIN-REVIEW.md"):
        result.items.append(("waived", f"UI-19 domain review waived by the owner ({declared[REVIEW_WAIVER]})"))
    return review


def _evaluate_findings(text, result, known, declared):
    """The findings table of TEST-RESULTS.md, then every pending marker in the document."""
    parsed = parse_findings(text)
    result.items.extend(parsed.items)
    # The findings come from the sessions, so only the sessions' waiver explains a findings line that
    # says none were collected. A review-only waiver leaves real sessions whose findings must be written.
    missing = [name for name in SESSION_WAIVERS if name not in declared]
    if parsed.waived and missing:
        result.items.append(
            (
                "invalid",
                "TEST-RESULTS.md: the findings are marked waived but there is no owner waiver record "
                f"for the sessions ({', '.join(missing)})",
            )
        )
    result.items.extend(
        check_findings(parsed.rows, known, "TEST-RESULTS.md", sources=FINDING_SOURCES)
    )
    markers, detail = _marker_items(text)
    result.items.extend(markers)
    result.scores["pending_detail"] = detail


def _marker_items(text):
    """One item per marker and section outside the how-to and bars sections, and the detail count."""
    items, seen, detail = [], set(), 0
    heading, skipping = "(top of the document)", False
    for line in text.splitlines():
        if line.startswith("#"):
            heading = line.lstrip("#").strip()
            if line.startswith("## "):
                skipping = heading in (HOW_TO_HEADING, BARS_HEADING[3:])
            continue
        if skipping:
            continue
        for marker, tag in MARKERS.items():
            if marker not in line:
                continue
            detail += 1 if tag == "detail" else 0
            if (marker, heading) not in seen:
                seen.add((marker, heading))
                items.append((tag, f"TEST-RESULTS.md section '{heading}' still holds {marker}"))
    return items, detail


# --- date order (UI-17 and UI-19) ---------------------------------------------------------------


def _check_dates(result, review):
    """The bars and the review must both be strictly earlier than the first valid session start.

    Returns False when either is not, so the usability verdicts can never read as met.
    """
    first = result.scores.get("first_session")
    if first is None:
        return True
    ok = True
    committed = result.bars_committed_at
    if result.bars_dirty:
        result.items.append(
            (
                "invalid",
                "UI-17: a bar line in TEST-RESULTS.md differs from the last commit, so the bars changed "
                "now, after the first session; commit the bars before the sessions and do not edit them after",
            )
        )
        ok = False
    elif committed is None:
        result.items.append(
            ("human", "UI-17: the bars commit time is unavailable (is git installed and is this a repository?)")
        )
        ok = False
    elif committed >= first:
        result.items.append(
            (
                "invalid",
                f"UI-17: the bars last changed at {committed.isoformat()}, not strictly before the "
                f"first session at {first.isoformat()}",
            )
        )
        ok = False
    if review is not None and review.start is not None and review.start >= first:
        result.items.append(
            (
                "invalid",
                f"UI-19: the review started at {review.start.isoformat()}, not strictly before the "
                f"first session at {first.isoformat()}",
            )
        )
        ok = False
    return ok


# --- the phase files ---------------------------------------------------------------------------


def _line_value(text, label):
    found = re.search(rf"^{re.escape(label)}: (.*)$", text, re.MULTILINE)
    return None if found is None else found.group(1).strip()


def _line_count(text, label):
    """The whole number on a ``Label: N`` line, or None when the line is missing or not ASCII digits."""
    value = _line_value(text, label)
    return int(value) if value is not None and re.fullmatch(r"[0-9]+", value) else None


def _evaluate_phase_files(paths, result, no_skeleton=None):
    phase = Path(paths.phase_dir)
    result.scores["live"] = _read_live(_read(phase / LIVE_FILE), result.items)
    result.scores["observation"] = _read_observation(
        _read(phase / OBSERVATION_FILE), result.bars, result.items
    )
    skeleton = _read(phase / SKELETON_FILE)
    provided = skeleton is not None and bool(skeleton.strip())
    if provided:
        if no_skeleton:
            result.items.append(
                ("invalid", f"TEST-RESULTS.md records {NO_SKELETON_RECORD} but {SKELETON_FILE} exists")
            )
    elif no_skeleton:
        result.no_skeleton = no_skeleton
        result.items.append(
            (
                "waived",
                f"{SKELETON_FILE} not provided; owner record {NO_SKELETON_RECORD} ({no_skeleton}), "
                "generic tables in TEST-RESULTS.md",
            )
        )
    else:
        result.items.append(("human", f"{SKELETON_FILE} not provided by the owner (plan 03-07)"))


def _read_live(text, items):
    """The live value match (criterion 1): zero mismatches in a live run is the bar."""
    found = {"verdict": NOT_RUN, "source": None, "mismatches": None}
    if text is None:
        items.append(("human", f"{LIVE_FILE} not written"))
        return found
    if PENDING in text:
        items.append(("human", f"{LIVE_FILE} holds {PENDING}: the live value match has not run"))
        return found
    found["source"] = _line_value(text, "Source")
    if found["source"] != "live":
        items.append(("human", f"{LIVE_FILE} is not a live run (Source: {found['source'] or 'missing'})"))
        return found
    if _line_value(text, "Result") == "no observation":  # value_match ran but read nothing
        items.append(("human", f"{LIVE_FILE} has no Mismatches line (no observation)"))
        return found
    # Every integrity line must be there and numeric: a missing or truncated line is never read as 0.
    counts = {label: _line_count(text, label) for label in LIVE_COUNTS}
    absent = [label for label, count in counts.items() if count is None]
    if absent:
        items.append(("invalid", f"{LIVE_FILE} has no numeric line for: {', '.join(absent)}"))
        found["verdict"] = INVALID
        return found
    found["mismatches"] = counts["Mismatches"]
    if counts["Fields checked"] == 0:
        items.append(("invalid", f"{LIVE_FILE} checked zero fields, so it observed nothing"))
        found["verdict"] = INVALID
        return found
    found["verdict"] = FAIL if counts["Mismatches"] > 0 else PASS
    unreviewed = counts["Unclaimed"] + counts["Indeterminate"]
    if unreviewed:
        items.append(
            ("human", f"{LIVE_FILE} has {unreviewed} unclaimed or indeterminate field(s) for a person to review")
        )
    return found


def _observation_rows(text):
    """The (city, verdict) pairs of the observation table, in file order."""
    rows, in_table = [], False
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped.startswith("|"):
            in_table = False
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if cells[0] == "city":
            in_table = True
        elif in_table and not all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
            rows.append((cells[0], cells[-1]))
    return rows


def _pass_problem(text, observed, total):
    """Why an observation saying ``Result: pass`` does not hold up, or None when it does.

    It must say ``Observed N of M`` with M the four cities and N equal to M, and the table must agree:
    exactly one row per city, every row ``within bar``, as many as N.
    """
    if observed is None:
        return "says pass without an 'Observed N of M' line"
    if total != CITY_COUNT:
        return f"says pass but observed {observed} of {total}, not of the {CITY_COUNT} cities"
    if observed != total:
        return f"says pass with {observed} of {CITY_COUNT} cities observed"
    rows = _observation_rows(text)
    named = sorted(city.casefold() for city, _verdict in rows)
    if named != sorted(DISPLAY_NAMES):
        return f"says pass but its table does not list each of the {CITY_COUNT} cities exactly once"
    within = [verdict for _city, verdict in rows if verdict == "within bar"]
    if len(within) != observed:
        return f"says pass but only {len(within)} table row(s) read 'within bar' against {observed} observed"
    return None


def _read_observation(text, bars, items):
    """The SW-F12 observation: its bar must be the lag bar, and 'pass' needs all four cities."""
    found = {"verdict": NOT_RUN, "bar": None, "observed": None, "result": None}
    if text is None:
        items.append(("human", f"{OBSERVATION_FILE} not written (the hourly write has not been observed)"))
        return found
    bar_line = re.search(r"^Bar: (\d+) s$", text, re.MULTILINE)
    lag = bars.get("BAR-LAG-S", ("", ""))[0]
    if bar_line is None:
        items.append(("invalid", f"{OBSERVATION_FILE} has no 'Bar: N s' line"))
        found["verdict"] = INVALID
        return found
    found["bar"] = int(bar_line.group(1))
    if not lag.isdigit() or int(lag) != found["bar"]:
        items.append(
            ("invalid", f"{OBSERVATION_FILE}: Bar {found['bar']} s differs from the lag bar ({lag} s)")
        )
        found["verdict"] = INVALID
        return found
    seen = re.search(r"^Observed: ([0-9]+) of ([0-9]+)$", text, re.MULTILINE)
    found["observed"] = int(seen.group(1)) if seen else None
    total = int(seen.group(2)) if seen else None
    found["result"] = _line_value(text, "Result")
    if found["result"] == "pass":
        problem = _pass_problem(text, found["observed"], total)
        if problem:
            items.append(("invalid", f"{OBSERVATION_FILE} {problem}"))
            found["verdict"] = INVALID
        else:
            found["verdict"] = PASS
    elif found["result"] == "over bar":
        if found["observed"] is None or total != CITY_COUNT or found["observed"] != total:
            items.append(
                ("invalid", f"{OBSERVATION_FILE} says over bar without 'Observed {CITY_COUNT} of {CITY_COUNT}'")
            )
            found["verdict"] = INVALID
        else:
            found["verdict"] = FAIL
    else:
        items.append(("human", f"{OBSERVATION_FILE}: the Result is '{found['result'] or 'missing'}', not a pass"))
    return found


# --- verdicts ----------------------------------------------------------------------------------


def _set_verdicts(result, *, bars_confirmed, dates_ok):
    """The five verdicts. A bar that was not confirmed or was changed late is never reported as met."""
    scores = result.scores
    result.verdicts = {
        V_UI03: scores["five_second"]["verdict"],
        V_RESPONSE: scores["tasks"]["verdict"],
        V_SATISFACTION: scores["satisfaction"]["verdict"],
        V_LAG: scores["observation"]["verdict"],
        V_LIVE: scores["live"]["verdict"],
    }
    if not dates_ok:
        for name in USABILITY_VERDICTS:
            result.verdicts[name] = INVALID
    elif not bars_confirmed:
        for name in USABILITY_VERDICTS:
            if result.verdicts[name] != WAIVED:  # a waiver does not depend on the bars
                result.verdicts[name] = NOT_RUN
    if not result.open_items:
        for name, verdict in result.verdicts.items():
            if verdict in (NOT_RUN, INVALID):
                result.items.append(("human", f"{name} is {verdict}"))


# --- what the command prints -------------------------------------------------------------------


def waived_words(evaluation, identifier):
    """``waived by owner (date)`` for a recognised waiver; the only wording a waived row may show."""
    return f"waived by owner ({evaluation.waivers[identifier]})"


def _show(value, places=None):
    if value is None:
        return "-"
    if places is not None:
        return f"{value:.{places}f}"
    return format(value, "f") if isinstance(value, Decimal) else str(value)


def summary_lines(evaluation):
    """Plain lines for the terminal: the scores, then each verdict, then the detail count."""
    scores, lines = evaluation.scores, []
    if not scores:
        return lines
    five = scores["five_second"]
    if five["verdict"] == WAIVED:
        lines.append(f"UI-03: not run, {waived_words(evaluation, V_UI03)}")
    else:
        lines.append(
            f"UI-03: {five['correct']} of {five['n']} testers correct "
            f"(bar: at least {five['needed']} of {FIVE}): {five['verdict']}"
        )
    tasks = scores["tasks"]
    if tasks["verdict"] == WAIVED:
        lines.append(f"Timed tasks (UI-17): not run, {waived_words(evaluation, 'UI-17')}")
    else:
        lines.extend(
            f"Task {task['task']}: {task['successes']} of {task['attempts']} correct, "
            f"{task['failures']} failure(s), median {_show(task['median_s'])} s "
            f"(bar: median at most {tasks['limit_s']} s, at least {tasks['min_successes']} correct): "
            f"{task['verdict']}"
            for task in tasks["tasks"]
        )
    sat = scores["satisfaction"]
    if sat["verdict"] == WAIVED:
        lines.append(f"Satisfaction (UI-17): not run, {waived_words(evaluation, 'UI-17')}")
    else:
        lines.append(
            f"Satisfaction: mean {_show(sat['mean'], 2)} (bar: at least {sat['minimum']}): {sat['verdict']}"
        )
    live, seen = scores["live"], scores["observation"]
    lines.append(f"Live value match: mismatches {_show(live['mismatches'])}: {live['verdict']}")
    lines.append(
        f"SW-F12 lag: bar {_show(seen['bar'])} s, observed {_show(seen['observed'])} of {CITY_COUNT}, "
        f"result {seen['result'] or '-'}: {seen['verdict']}"
    )
    lines.append("Verdicts:")
    lines.extend(f"  {name}: {verdict}" for name, verdict in evaluation.verdicts.items())
    if evaluation.waivers:
        shown = "; ".join(f"{name} ({when})" for name, when in sorted(evaluation.waivers.items()))
        lines.append(f"Waived by the owner, not met: {shown}")
    if evaluation.no_skeleton:
        lines.append(f"{SKELETON_LABEL}: not provided, owner record {evaluation.no_skeleton}, not met")
    lines.append(f"Pending detail-view checks: {scores.get('pending_detail', 0)} (reported, never blocking)")
    return lines


def _cell(value):
    return str(value).replace("|", "/").replace("\n", " ")


def _table_lines(header, rows):
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
    lines.extend("| " + " | ".join(_cell(cell) for cell in row) + " |" for row in rows)
    return [*lines, ""]


def _mark(mark):
    return "not run" if mark is None else ("yes" if mark else "no")


def report_markdown(evaluation):
    """The result tables as Markdown, ready to paste into TEST-RESULTS.md (plan 03-08).

    The text holds no bar prefix, no PENDING marker and no dash that TEST-RESULTS.md forbids, so it
    can be pasted without breaking the checks on that document.
    """
    scores = evaluation.scores
    out = ["### Verdicts", ""]
    verdict_rows = [
        [name, waived_words(evaluation, WAIVER_OF.get(name, name)) if verdict == WAIVED else verdict]
        for name, verdict in evaluation.verdicts.items()
    ] or [["All checks", NOT_RUN]]
    if REVIEW_WAIVER in evaluation.waivers:
        verdict_rows.append(["Domain review (UI-19)", waived_words(evaluation, REVIEW_WAIVER)])
    if evaluation.no_skeleton:
        verdict_rows.append([SKELETON_LABEL, f"not provided, owner record ({evaluation.no_skeleton})"])
    out += _table_lines(["Check", "Verdict"], verdict_rows)
    if not scores:
        return "\n".join(out)
    out += _five_second_report(scores, evaluation)
    out += _tasks_report(scores, evaluation)
    out += _repeat_report(scores, evaluation)
    out += _review_report(scores, evaluation)
    out += _phase_report(scores)
    return "\n".join(out)


def _not_run_waived(evaluation, identifier):
    return f"Not run: {waived_words(evaluation, identifier)}."


def _five_second_report(scores, evaluation):
    five, rows = scores["five_second"], scores["rows"]
    out = ["### Five-second test (UI-03)", ""]
    if five["verdict"] == WAIVED:
        return [*out, _not_run_waived(evaluation, V_UI03), ""]
    marks = {t["tester"]: t for t in five["testers"]}
    per_tester = []
    for row in (r for r in rows if r["tester"].startswith("T")):
        mark = marks.get(row["tester"], {})
        answers = [_mark(mark.get(question)) for question in ("normal", "late", "above")]
        per_tester.append([row["tester"], *answers, _mark(mark.get("correct"))])
    if per_tester:
        out += _table_lines(["Tester", "Normal rating", "Late", "Above normal", "All three right"], per_tester)
    ran = five["verdict"] != NOT_RUN
    questions = [
        [text, f"{five['questions'][name]} of {five['n']}" if ran else "not run", "reported"]
        for text, name in zip(QUESTIONS_A, ("normal", "late", "above"))
    ]
    all_three = f"All three right (at least {five['needed']} of {FIVE})"
    questions.append([all_three, f"{five['correct']} of {five['n']}" if ran else "not run", five["verdict"]])
    return out + _table_lines(["Question", "Testers correct", "Verdict"], questions)


def _task_rows(block):
    names = dict(enumerate(TASKS_B, 1))
    return [
        [
            names[t["task"]],
            t["attempts"] or "-",
            t["successes"] if t["attempts"] else "-",
            t["failures"] if t["attempts"] else "-",
            _show(t["median_s"]),
            block["limit_s"],
            t["verdict"],
        ]
        for t in block["tasks"]
    ]


TASK_HEADER = ["Task", "Attempts", "Correct", "Failures", "Median (s)", "Bar (s)", "Verdict"]
TASK_NOTE = (
    "A wrong answer, no answer or a time over the cap is a failure. Failures count against the "
    "correct answers and are left out of the median."
)


def _task_note(block):
    needed = block["min_successes"]
    return f"{TASK_NOTE} A task is met only with at least {needed} correct and a median within the bar."


def _tasks_report(scores, evaluation):
    out = ["### Timed tasks (UI-17)", ""]
    if scores["tasks"]["verdict"] == WAIVED:
        note = _not_run_waived(evaluation, "UI-17")
        return [*out, note, "", "### Satisfaction (UI-17)", "", note, ""]
    out += _table_lines(TASK_HEADER, _task_rows(scores["tasks"]))
    out += [_task_note(scores["tasks"]), "", "### Satisfaction (UI-17)", ""]
    sat = scores["satisfaction"]
    rows = [[t["tester"], t["rating"], ""] for t in sat["testers"]]
    rows.append([f"Mean (at least {sat['minimum']})", _show(sat["mean"], 2), sat["verdict"]])
    return out + _table_lines(["Tester", "Rating (1 to 5)", "Verdict"], rows)


def _repeat_report(scores, evaluation):
    out = ["### Repeat at 1366 by 768 (R1, reported separately)", ""]
    block = scores["r1_tasks"]
    if not block["n"]:
        waived = any(r["tester"] == "R1" and r["status"] == WAIVER_MARK for r in scores["rows"])
        if waived and "UI-17" in evaluation.waivers:
            return [*out, f"R1 {_not_run_waived(evaluation, 'UI-17').lower()}", ""]
        return [*out, "R1 not run.", ""]
    out += _table_lines(TASK_HEADER, _task_rows(block))
    rating = scores["r1_satisfaction"]["testers"][0]["rating"]
    return [*out, f"R1 satisfaction rating: {rating}. R1 is not part of the UI-03 or UI-17 figures.", ""]


def _review_report(scores, evaluation):
    review = scores.get("review")
    out = ["### Domain review (UI-19)", ""]
    if review is not None and review.waived and REVIEW_WAIVER in evaluation.waivers:
        words = waived_words(evaluation, REVIEW_WAIVER)
        return out + _table_lines(
            ["Field", "Value"], [[label, words] for label in ("Reviewer", "Reviewer role", "Review start", "Findings")]
        )

    def shown(value):
        return value if value else "not run"

    start = review.start.isoformat() if review and review.start else None
    if review is None:
        findings = "not run"
    elif review.no_findings:
        findings = "No findings."
    else:
        findings = f"{len(review.findings)} finding(s)" if review.findings else "not run"
    rows = [
        ["Reviewer", shown(review and review.reviewer)],
        ["Reviewer role", shown(review and review.role)],
        ["Review start", shown(start)],
        ["Findings", findings],
    ]
    out += _table_lines(["Field", "Value"], rows)
    if review and review.findings:
        out += _table_lines(REVIEW_HEADER, [[f[h] for h in REVIEW_HEADER] for f in review.findings])
    return out


def _phase_report(scores):
    live, seen = scores["live"], scores["observation"]
    out = ["### Live value match (criterion 1)", ""]
    out += _table_lines(
        ["Source", "Mismatches", "Verdict"],
        [[live["source"] or "not run", _show(live["mismatches"]), live["verdict"]]],
    )
    out += ["### SW-F12 end to end (hourly write)", ""]
    observed = f"{seen['observed']} of {CITY_COUNT}" if seen["observed"] is not None else "not run"
    out += _table_lines(
        ["Bar (s)", "Cities observed", "Result", "Verdict"],
        [[_show(seen["bar"]), observed, seen["result"] or "not run", seen["verdict"]]],
    )
    return out
