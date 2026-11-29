"""Test-only axe-core helper for the browser accessibility scans (D-19, UI-16).

The vendored ``vendor/axe.min.js`` (axe-core 4.14.1, MPL-2.0) is injected into a Playwright page
with ``add_script_tag(path=...)``. It is a test asset: it is never served to operators, and
``test_axe_vendor.py`` pins its hash. The module name does not start with ``test`` so test
discovery skips it.
"""

import base64
import hashlib
from pathlib import Path

AXE_VERSION = "4.14.1"
AXE_PATH = Path(__file__).resolve().parent / "vendor" / "axe.min.js"
# From sri-history.json at the dequelabs/axe-core GitHub tag v4.14.1 (see vendor/SOURCE.md).
AXE_SRI = "sha256-KTSJmUUM3yhJqOcLeRL8LahahJ2jnA0NU5T1HUqe2Vw="
AXE_TAGS = ("wcag2a", "wcag2aa", "wcag21a", "wcag21aa")

_RUN_AXE = """async (tags) => {
  const r = await axe.run(document, {runOnly: {type: 'tag', values: tags}});
  return {
    violations: r.violations.map(v => ({
      id: v.id,
      impact: v.impact,
      targets: v.nodes.map(n => n.target.join(' ')).join(', '),
    })),
    incomplete: r.incomplete.map(v => v.id),
    passes: r.passes.length,
  };
}"""


def sri_of(path):
    """The subresource-integrity string of a file: ``sha256-`` plus the base64 SHA-256 digest."""
    digest = hashlib.sha256(Path(path).read_bytes()).digest()
    return "sha256-" + base64.b64encode(digest).decode("ascii")


def axe_findings(page):
    """Scan the page's current document for WCAG 2.1 A and AA failures.

    Returns ``{"violations": [{"id", "impact", "targets"}], "incomplete": [rule ids],
    "passes": count}``.
    """
    page.add_script_tag(path=str(AXE_PATH))
    return page.evaluate(_RUN_AXE, list(AXE_TAGS))
