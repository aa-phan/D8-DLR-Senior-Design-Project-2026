# Vendored test file: axe-core

| Field | Value |
|-------|-------|
| Name and version | axe-core 4.14.1 (Deque Systems, Inc.) |
| File | `axe.min.js` (653780 bytes, committed unchanged) |
| Licence | MPL-2.0, full text in `LICENSE-axe-core.txt` beside it |
| Download URL | https://registry.npmjs.org/axe-core/-/axe-core-4.14.1.tgz (registry tarball, fetched once with curl; no npm tool, no install, no archive script run) |
| Extracted | `package/axe.min.js`, `package/LICENSE`, `package/package.json` only |
| File SRI | `sha256-KTSJmUUM3yhJqOcLeRL8LahahJ2jnA0NU5T1HUqe2Vw=` |
| Hash source | `sri-history.json` at the dequelabs/axe-core GitHub tag v4.14.1, entry "4.14.1", key "axe.min.js" (the GitHub release v4.14.1 carries no file asset and no checksum) |
| Tarball integrity | `sha512-FHfa+lmNjQZfJz1q8wKqIDwC6DExcHt/pkjNQb09a3NPjCKg2rhu5qb2S4r76ASyFNNtuFooJpZe37OgudVGtQ==`, equal to dist.integrity in https://registry.npmjs.org/axe-core/4.14.1 |
| Fetch date | 2026-11-28 (local), 2026-11-29 UTC |
| Owner approval | approved, 2026-11-29 UTC, plan 02-02 blocking checkpoint (D-19), including the source change (registry tarball checked against the GitHub tag hash) |

## Use

Test only. `frontend/dlrcore/tests/axe.py` injects the file into the test browser with
Playwright `page.add_script_tag(path=...)` to scan pages for WCAG 2.1 level A and AA failures
(UI-16). The file is never served: it is not a static source, no template or static file names
it, and `test_axe_vendor.py` checks that. `AxeVendorTests` also recomputes the file SRI and
fails if the file changes.

## How to update

1. Repeat plan 02-02 Task 1's check for the new version: download the registry tarball and the
   version record with curl into a new empty directory outside the repository, extract only
   `package/axe.min.js`, `package/LICENSE` and `package/package.json`, and compare the file SRI
   with `sri-history.json` at the new GitHub tag, and the tarball SRI with dist.integrity.
2. Get the owner's approval of the new file and hash.
3. Replace `axe.min.js` and `LICENSE-axe-core.txt`, then change `AXE_SRI` and `AXE_VERSION` in
   `frontend/dlrcore/tests/axe.py`, and the values in this file.
