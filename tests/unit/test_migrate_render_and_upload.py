"""scripts/migrate_render_and_upload.py uploads and promotes as the pipeline does.

It promotes the `plot-*` renders only: its staging folder is the pipeline's,
which may also hold `render.sha256` and the `adapt/` records, and neither may
reach production. Each promoted render carries the hash of its code, and an
interactive page goes up with its charset named.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

from automation.scripts import render_hash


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
    module.promote_to_production("gs://b/staging/s/python/l", "gs://b/plots/s/python/l", "x-goog-meta-a:b")
    (copy,) = [args for args in calls if "cp" in args]
    assert copy[copy.index("cp") + 1 :] == ["gs://b/staging/s/python/l/plot-*", "gs://b/plots/s/python/l/"]
    assert "-r" not in copy


def test_the_pictures_carry_the_hash_of_the_code_that_was_rendered(
    script: tuple[ModuleType, list[list[str]]], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The hash is taken before the render: an edit during it must not lend its hash to the old code's pictures."""
    module, calls = script
    impl = tmp_path / "bokeh.py"
    impl.write_text("x = 1\n", encoding="utf-8")

    def render(spec: str, language: str, library: str) -> tuple[Path, Path]:
        impl.write_text("x = 2\n", encoding="utf-8")
        return tmp_path / "plot-light.png", tmp_path / "plot-dark.png"

    monkeypatch.setattr(module, "_impl_path", lambda spec, language, library: impl)
    monkeypatch.setattr(module, "_preview_dir", lambda spec, language, library: tmp_path / "preview")
    monkeypatch.setattr(module, "render", render)
    monkeypatch.setattr(module, "_process_image", lambda png: None)
    monkeypatch.setattr(module, "upload_to_staging", lambda preview, staging: None)
    module.process_one("bar-basic", "python", "bokeh", dry_run=False, console=None)
    (copy,) = [args for args in calls if "cp" in args]
    expected = f"{render_hash.FINGERPRINT_HEADER}:{render_hash.code_hash(b'x = 1', 'python')}"
    assert copy[copy.index("cp") - 1] == expected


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
