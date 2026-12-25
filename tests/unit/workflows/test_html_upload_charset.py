"""Interactive pages are uploaded with their charset named.

lets-plot writes a page that starts with an `<iframe srcdoc=...>` and names no
charset. Served as plain `text/html`, a browser reads it as windows-1252, so
the title's "·" shows as "Â·" and a sharp sign as three stray letters. The
type set at the first upload is enough: a copy inside the bucket keeps it.
"""

from __future__ import annotations

from pathlib import Path

import pytest


WORKFLOWS = Path(__file__).resolve().parents[3] / ".github" / "workflows"
UPLOADS = 'cp "$IMPL_DIR/plot-${theme}.html"'


@pytest.mark.parametrize("name", ["impl-generate.yml", "impl-repair.yml"])
def test_the_html_upload_names_its_charset(name: str) -> None:
    lines = [line for line in (WORKFLOWS / name).read_text(encoding="utf-8").splitlines() if UPLOADS in line]
    assert lines, f"{name} no longer uploads the interactive pages where this test looks"
    for line in lines:
        assert '-h "Content-Type:text/html; charset=utf-8"' in line
