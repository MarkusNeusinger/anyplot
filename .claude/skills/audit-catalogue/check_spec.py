"""Gather everything about one spec's implementations for the check after its first full run; read-only.

Run it from the repository root when the spec has all its libraries, or some of them again after a repair:

    git fetch origin main
    uv run --extra agents python .claude/skills/audit-catalogue/check_spec.py timetable-weekly --out "$DIR"

`$DIR` lies outside every checkout. The script writes there:

- `specification.md`, `code/<library>.<ext>` and `meta/<library>.yaml` from `--ref` (default `origin/main`)
- `img/<library>-<theme>.png`, the production renders, fetched with a cache-busting query
- `sheet-light.png` and `sheet-dark.png`, one contact sheet per theme
- `table.json`, one record per library: the stored score and lost points, the form check, stale or missing renders

It prints one line per library. `check_spec.js` reads the same directory: pass it as the workflow's `dir`.

Exit codes: 0 when every library is there with fresh renders, 1 when a library or a render is missing or stale, 2 for
bad arguments or an output inside a checkout.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import catalogue
from catalogue import Pair
from PIL import Image, ImageDraw, ImageFont
from select_candidates import check_renders, gcs_reasons


FORM_CHECKERS = {
    "python": "core.adaptability",
    "r": "agents.anyplot.code.profiles.r.form",
    "julia": "agents.anyplot.code.profiles.julia.form",
    "javascript": "agents.anyplot.code.profiles.javascript.form",
}
"""The form check of each language; the four share one command line and one JSON record."""
TILE = (760, 470)
COLUMNS = 4


def all_pairs(spec: str) -> list[Pair]:
    """The spec in every registered library, grouped by language in the registry's order."""
    from core.constants import LANGUAGES_METADATA, LIBRARIES_METADATA

    order = [str(language["id"]) for language in LANGUAGES_METADATA]
    rows = sorted(LIBRARIES_METADATA, key=lambda library: order.index(str(library["language_id"])))
    return [Pair(spec, str(library["language_id"]), str(library["id"])) for library in rows]


def lost_points(metadata: dict[str, Any]) -> list[str]:
    """The stored review's items below their maximum, as `VQ-01 6/8`."""
    return [
        f"{item['id']} {item['score']}/{item['max']}"
        for item in catalogue.checklist_items(metadata)
        if item["score"] < item["max"]
    ]


def form_record(pair: Pair, code: Path, specification: Path) -> tuple[str, list[str]]:
    """The form check's status and its findings without the advisory ones; `error` when the checker gave no record."""
    command = [sys.executable, "-m", FORM_CHECKERS[pair.language], "check", str(code)]
    command += ["--spec", str(specification), "--spec-id", pair.spec]
    result = subprocess.run(command, cwd=catalogue.REPO_ROOT, capture_output=True, text=True, check=False)
    try:
        record = json.loads(result.stdout.splitlines()[0])
        findings = [f"line {f.get('line')}: {f.get('observed')}" for f in record["findings"] if not f.get("advisory")]
        return str(record["status"]), findings
    except IndexError, KeyError, ValueError:
        return "error", [(result.stdout + result.stderr).strip()[-300:]]


def download(url: str, target: Path) -> bool:
    """Fetch one render; False when the bucket has none or no attempt got through."""
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=60) as response:
                target.write_bytes(response.read())
            return True
        except urllib.error.HTTPError as error:
            if error.code < 500:
                return False
        except OSError:
            pass
        time.sleep(attempt + 1)
    return False


def gather(pair: Pair, code: str | None, meta: str | None, heads: dict[str, Any], out: Path) -> dict[str, Any]:
    """Write one library's files into `out` and return its record for `table.json`."""
    row: dict[str, Any] = {"library": pair.library, "language": pair.language}
    code_path = out / "code" / Path(pair.impl_path).name
    meta_path = out / "meta" / f"{pair.library}.yaml"
    renders = {theme: out / "img" / f"{pair.library}-{theme}.png" for theme in catalogue.THEMES}
    # A second run into the same directory must not leave the first run's file where this one finds none.
    for path in (code_path, meta_path, *renders.values()):
        path.unlink(missing_ok=True)
    if code is None or meta is None:
        return row | {"missing": True}
    code_path.write_text(code, encoding="utf-8")
    meta_path.write_text(meta, encoding="utf-8")
    metadata = catalogue.load_metadata(meta)
    form, findings = form_record(pair, code_path, out / "specification.md")
    stale = [reason.detail for reason in gcs_reasons(heads, catalogue.parse_time(metadata.get("updated")))]
    for theme, target in renders.items():
        if not download(pair.render_url(theme, cache_buster=int(time.time())), target):
            stale.append(f"{target.name}: not downloaded")
    return row | {
        "score": metadata.get("quality_score"),
        "generated_by": metadata.get("generated_by"),
        "updated": str(metadata.get("updated")),
        "lines": code.count("\n"),
        "lost": lost_points(metadata),
        "defects": catalogue.defect_lines(metadata),
        "form": form,
        "form_findings": findings,
        "stale": stale,
    }


def contact_sheet(rows: list[dict[str, Any]], theme: str, out: Path) -> None:
    """One picture with every library's render of a theme, in the order of `rows`."""
    width, height = TILE
    font = ImageFont.load_default(28)
    sheet = Image.new("RGB", (width * COLUMNS, height * -(-len(rows) // COLUMNS)), "#777")
    draw = ImageDraw.Draw(sheet)
    for index, row in enumerate(rows):
        x, y = index % COLUMNS * width, index // COLUMNS * height
        render = out / "img" / f"{row['library']}-{theme}.png"
        if render.exists() and not row.get("missing"):
            with Image.open(render) as picture:
                tile = picture.convert("RGB")
            tile.thumbnail((width - 12, height - 44))
            sheet.paste(tile, (x + (width - tile.width) // 2, y + 38))
        draw.text((x + 10, y + 3), f"{row['library']} {row.get('score', 'missing')}", fill="white", font=font)
    sheet.save(out / f"sheet-{theme}.png")


def line(row: dict[str, Any]) -> str:
    if row.get("missing"):
        return f"{row['library']:11} MISSING"
    lost, stale = ",".join(row["lost"]) or "-", "; ".join(row["stale"]) or "-"
    return f"{row['library']:11} {row['score']} form={row['form']} lines={row['lines']} lost={lost} stale={stale}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("spec")
    parser.add_argument("--out", type=Path, required=True, help="a directory outside every checkout")
    parser.add_argument("--ref", default="origin/main")
    args = parser.parse_args(argv)
    if not catalogue.outside_repository(args.out):
        print(f"{args.out} lies inside a git checkout; keep a check's files outside", file=sys.stderr)
        return 2
    out = args.out.expanduser().resolve()
    tree = catalogue.GitTree(catalogue.REPO_ROOT, args.ref)
    pairs = all_pairs(args.spec)
    files = tree.read_many([pairs[0].spec_path, *(path for p in pairs for path in (p.impl_path, p.metadata_path))])
    specification = files[pairs[0].spec_path]
    if specification is None:
        print(f"no spec {args.spec} at {args.ref}", file=sys.stderr)
        return 2
    for name in ("code", "meta", "img"):
        (out / name).mkdir(parents=True, exist_ok=True)
    (out / "specification.md").write_text(specification, encoding="utf-8")
    present = [pair for pair in pairs if files[pair.metadata_path] is not None]
    heads = check_renders(present, int(time.time()))
    with ThreadPoolExecutor(max_workers=6) as pool:
        rows = list(
            pool.map(lambda p: gather(p, files[p.impl_path], files[p.metadata_path], heads.get(p, {}), out), pairs)
        )
    (out / "table.json").write_text(json.dumps(rows, indent=1), encoding="utf-8")
    for theme in catalogue.THEMES:
        contact_sheet(rows, theme, out)
    print("\n".join(line(row) for row in rows))
    return 1 if any(row.get("missing") or row["stale"] for row in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
