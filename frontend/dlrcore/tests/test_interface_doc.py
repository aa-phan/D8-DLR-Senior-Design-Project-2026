"""Doc-to-code checks for FOUNDATION-INTERFACE.md (plan 01-09, D-01).

The interface document is what the dashboard-detail workstream reads instead of the code. These
checks tie it to the code in both directions: every key ``build_payload`` produces is named in the
document, and the document names no key the payload does not produce.
"""

import re
from datetime import datetime, timezone
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from dlrcore.datalayer import LatestRatings
from dlrcore.payload import build_payload

from .fixtures import rows_all_four

WORKSTREAM = Path(settings.BASE_DIR).parent / ".planning" / "workstreams" / "software-dashboard"
INTERFACE_PATH = WORKSTREAM / "docs" / "FOUNDATION-INTERFACE.md"

EM_DASH = "—"
EN_DASH = "–"
NOW = datetime(2026, 11, 26, 20, 2, tzinfo=timezone.utc)


def section(text, heading):
    """The text under one heading, up to the next heading of the same or a higher level."""
    level = len(heading) - len(heading.lstrip("#"))
    start = text.index(f"\n{heading}\n") + 1
    rest = text[start + len(heading) + 1:]
    following = re.search(rf"^#{{1,{level}}} ", rest, flags=re.MULTILINE)
    return rest if following is None else rest[: following.start()]


def table_names(block):
    """The backticked first cell of every table row in a block of text."""
    return re.findall(r"^\| `([^`]+)` \|", block, flags=re.MULTILINE)


def healthy_payload():
    result = LatestRatings(
        rows_by_city={r["city"]: r for r in rows_all_four()},
        elapsed_s=0.0,
        db_ok=True,
        last_success_utc=NOW,
        never_had_data=False,
        timed_out=False,
    )
    return build_payload(result, now_utc=NOW)


def never_had_data_payload():
    result = LatestRatings(
        rows_by_city={},
        elapsed_s=0.0,
        db_ok=False,
        last_success_utc=None,
        never_had_data=True,
        timed_out=False,
    )
    return build_payload(result, now_utc=NOW)


def all_keys(value):
    """Every key of every dict inside a JSON value, at any depth."""
    if isinstance(value, dict):
        for key, inner in value.items():
            yield key
            yield from all_keys(inner)
    elif isinstance(value, list):
        for inner in value:
            yield from all_keys(inner)


class JsonContractDocumentTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.text = INTERFACE_PATH.read_text(encoding="utf-8")
        cls.payloads = (healthy_payload(), never_had_data_payload())

    def test_every_payload_key_is_named_in_backticks(self):
        for payload in self.payloads:
            for key in set(all_keys(payload)):
                with self.subTest(key=key):
                    self.assertIn(f"`{key}`", self.text)

    def test_each_field_table_matches_the_payload_exactly(self):
        fields = section(self.text, "### Fields")
        tables = (
            ("#### Top level", lambda p: set(p)),
            ("#### database", lambda p: set(p["database"])),
            ("#### cities[]", lambda p: set(p["cities"][0])),
            ("#### late", lambda p: set(p["cities"][0]["late"])),
        )
        for heading, keys_of in tables:
            documented = table_names(section(fields, heading))
            self.assertEqual(len(documented), len(set(documented)), f"{heading} repeats a field")
            for payload in self.payloads:
                with self.subTest(heading=heading):
                    self.assertEqual(set(documented), keys_of(payload))

    def test_every_city_entry_has_the_same_keys(self):
        for payload in self.payloads:
            self.assertEqual(len(payload["cities"]), 4)
            first = payload["cities"][0]
            for entry in payload["cities"]:
                self.assertEqual(set(entry), set(first))
                self.assertEqual(set(entry["late"]), set(first["late"]))

    def test_the_endpoint_and_the_schema_are_named(self):
        self.assertIn("/api/ratings/", self.text)
        self.assertIn("schema", self.text)
        self.assertEqual(self.payloads[0]["schema"], 1)

    def test_no_em_or_en_dash_in_the_document(self):
        self.assertNotIn(EM_DASH, self.text)
        self.assertNotIn(EN_DASH, self.text)
