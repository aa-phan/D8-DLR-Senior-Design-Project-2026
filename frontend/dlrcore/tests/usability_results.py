"""Aggregation of the usability evidence for criterion 3 (UI-03, UI-17, UI-19, SW-NF3; D-08, D-13).

``manage.py check_results`` is the phase gate for criterion 3. It stays non-zero until the human
sessions, the domain review and the live checks are recorded, and it cannot be satisfied by bars
that were edited after the first session. Everything that parses, dates, scores or compares lives
here, so the command stays thin and every rule can be tested without a browser or a database.

The pre-registered bars are the lines starting ``- BAR-`` inside the "Pre-registered bars" section
of TEST-RESULTS.md. The literal prefix appears nowhere else in that document, so the time of the
last commit that changed such a line (``git log -G``) is the time the bars last changed (UI-17).
"""

import re
import shutil
import subprocess
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from django.conf import settings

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
    return result
