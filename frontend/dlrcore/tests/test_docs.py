"""Doc-to-code consistency checks for DASHBOARD-REQUIREMENTS.md (plan 01-08, D-09).

The requirements document is the contract both workstreams and the Phase 3 review read. These
checks tie the restated text to the code so the two cannot drift apart silently: the column list
of DATA-02 against the data layer's select, and (later in this file) the banner sentences of
UI-14 against the banner template as it renders.
"""

import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

from dlrcore.datalayer import LATEST_SELECT

WORKSTREAM = Path(settings.BASE_DIR).parent / ".planning" / "workstreams" / "software-dashboard"
DOCUMENT_PATH = WORKSTREAM / "docs" / "DASHBOARD-REQUIREMENTS.md"


def requirement_bullet(text, requirement_id):
    """Return a requirement's bullet: from its '- **ID**' line to the next bullet or heading."""
    start = re.search(rf"^- \*\*{re.escape(requirement_id)}\b", text, flags=re.MULTILINE)
    if start is None:
        raise AssertionError(f"{requirement_id} has no bullet in the document")
    rest = text[start.start():]
    following = re.search(r"^(?:- \*\*|#{1,6} )", rest[1:], flags=re.MULTILINE)
    return rest if following is None else rest[: following.start() + 1]


class RequirementsDocumentTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.text = DOCUMENT_PATH.read_text(encoding="utf-8")

    def test_data_02_column_list_equals_the_data_layer_select(self):
        bullet = requirement_bullet(self.text, "DATA-02")
        listed = re.search(r"columns the cards need:(.*?)\.(?:\s|$)", bullet, flags=re.DOTALL)
        self.assertIsNotNone(listed, "DATA-02 must introduce its list with 'columns the cards need:'")
        names = re.findall(r"`([^`]+)`", listed.group(1))
        self.assertEqual(names, LATEST_SELECT.split(","))

    def test_no_em_or_en_dash_in_the_document(self):
        self.assertNotIn("—", self.text)
        self.assertNotIn("–", self.text)
