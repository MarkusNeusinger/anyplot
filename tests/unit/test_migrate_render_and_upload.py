"""scripts/migrate_render_and_upload.py uploads and promotes as the pipeline does.

It promotes the `plot-*` renders only: its staging folder is the pipeline's,
which may also hold `render.sha256` and the `adapt/` records, and neither may
reach production. An interactive page goes up with its charset named.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest


SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "migrate_render_and_upload.py"


@pytest.fixture
def script(monkeypatch: pytest.MonkeyPatch) -> tuple[ModuleType, list[list[str]]]:
    """The script as a module, and the list its gsutil calls land in."""
    spec = importlib.util.spec_from_file_location("migrate_render_and_upload", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)  # its dataclasses look the module up
    spec.loader.exec_module(module)
    calls: list[list[str]] = []
    monkeypatch.setattr(module, "_gsutil", lambda args, check=True: calls.append(args))
    return module, calls


def test_promotion_copies_only_the_renders(script: tuple[ModuleType, list[list[str]]]) -> None:
    module, calls = script
    module.promote_to_production("gs://b/staging/s/python/l", "gs://b/plots/s/python/l")
    (copy,) = [args for args in calls if "cp" in args]
    assert copy[copy.index("cp") + 1 :] == ["gs://b/staging/s/python/l/plot-*", "gs://b/plots/s/python/l/"]
    assert "-r" not in copy


def test_the_interactive_page_is_uploaded_with_its_charset(
    script: tuple[ModuleType, list[list[str]]], tmp_path: Path
) -> None:
    module, calls = script
    for name in ("plot-light.png", "plot-dark.png", "plot-light.html", "plot-dark.html"):
        (tmp_path / name).write_bytes(b"x")
    module.upload_to_staging(tmp_path, "gs://b/staging/s/python/l")
    uploads = [args for args in calls if "cp" in args and args[-1].endswith(".html")]
    assert uploads == [
        [
            "-h",
            "Cache-Control:public, max-age=604800",
            "-h",
            "Content-Type:text/html; charset=utf-8",
            "cp",
            str(tmp_path / f"plot-{theme}.html"),
            f"gs://b/staging/s/python/l/plot-{theme}.html",
        ]
        for theme in ("light", "dark")
    ]
