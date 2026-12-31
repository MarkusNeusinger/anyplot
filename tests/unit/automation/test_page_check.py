"""The check of a plot's interactive page (`automation/scripts/page_check.mjs`), run through Node and Chromium.

Each case is a small page with one fault or none, opened the way the pipeline opens a rendered `plot-light.html`.
Chart.js and ECharts draw their tooltip or legend into a canvas, which the check reads through the library's own
objects, so those two are rendered with the real library through the render harness. All pages are checked at once in
one fixture: a page takes seconds, and the test job is close to its time limit.
"""

import json
import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import pytest

from core.constants import INTERACTIVE_LIBRARIES
from tests.libraries import skip_or_fail_js_runtime


REPO_ROOT = Path(__file__).resolve().parents[3]
HARNESS = Path("automation/js-render/render.mjs")
PAGE_CHECK = Path("automation/scripts/page_check.mjs")
COLORS = ("#009E73", "#C475FD", "#4467A3", "#BD8233", "#AE3030", "#2ABCCD", "#954477", "#99B314")
HOVER = "const tip = document.getElementById('tip'); marks.forEach((mark) => {{ mark.onmouseenter = () => {{ {on} }}; mark.onmouseleave = () => {{ tip.textContent = ''; }}; }});"
SHOW = "tip.textContent = {text};"

CHARTJS = """
const t = window.ANYPLOT_TOKENS;
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);
new Chart(canvas, {
  type: "bar",
  data: { labels: ["a", "b", "c"], datasets: [
    { label: "North", data: [3, 5, 4], backgroundColor: t.palette[0] },
    { label: "South", data: [4, 3, 5], backgroundColor: t.palette[1] },
  ] },
  options: { responsive: true, maintainAspectRatio: false, animation: false },
});
"""
ECHARTS = """
const t = window.ANYPLOT_TOKENS;
const chart = echarts.init(document.getElementById("container"));
chart.setOption({
  animation: false,
  color: t.palette,
  legend: { top: 20 },
  tooltip: { trigger: "item" },
  xAxis: { type: "category", data: ["a", "b", "c"] },
  yAxis: { type: "value" },
  series: [{ name: "North", type: "bar", data: [3, 5, 4] }, { name: "South", type: "bar", data: [4, 3, 5] }],
});
"""


def page(script: str = "", *, legend: str = "", head: str = "") -> str:
    """A page with eight columns, `marks` in the script, and an empty tooltip element."""
    columns = "".join(
        f'<rect class="mark" x="{60 + 110 * i}" y="{500 - 50 * (i + 1)}" width="90" height="{50 * (i + 1)}" fill="{color}"/>'
        for i, color in enumerate(COLORS)
    )
    return (
        f'<!DOCTYPE html><html><head><meta charset="utf-8">{head}</head><body style="margin:0;background:#FAF8F1">'
        f'<svg width="1000" height="600">{columns}<line x1="50" y1="500" x2="960" y2="500" stroke="#1A1A17"/>{legend}</svg>'
        f'<div id="tip" style="position:absolute;left:400px;top:520px"></div>'
        f"<script>const marks = document.querySelectorAll('.mark'); {script}</script></body></html>"
    )


def hover(text: str) -> str:
    return HOVER.format(on=SHOW.format(text=json.dumps(text)))


def legend_page(on_click: str) -> str:
    """A page with one legend entry in Plotly's markup, whose click runs `on_click`."""
    entry = '<g class="legend"><g class="traces"><rect class="legendtoggle" x="700" y="20" width="120" height="24" fill="#4A4A44"/></g></g>'
    click = f"let clicks = 0; document.querySelector('.legendtoggle').onclick = () => {{ clicks += 1; {on_click} }};"
    return page(hover("North: 12.5") + click, legend=entry)


MARKERS = [90 + 110 * i for i in range(8)]
LINE_WITH_TITLES = '<path d="M60 45H900" stroke="#009E73" stroke-width="4"/>' + "".join(
    f'<circle cx="{x}" cy="45" r="5" fill="{{fill}}"><title>Week {i}: 12.5</title></circle>'
    for i, x in enumerate(MARKERS)
)
LINE_IN_CANVAS = f"""
const canvas = document.body.appendChild(document.createElement("canvas"));
canvas.width = 1000; canvas.height = 90; canvas.style.cssText = "position:absolute;left:0;top:0";
const pen = canvas.getContext("2d"); pen.fillStyle = "#009E73"; pen.fillRect(60, 43, 840, 4);
const spots = {MARKERS};
spots.forEach((x) => {{ pen.beginPath(); pen.arc(x, 45, 6, 0, 7); pen.fill(); }});
canvas.onmousemove = (event) => {{
  const near = spots.some((x) => Math.hypot(event.offsetX - x, event.offsetY - 45) <= 6);
  document.getElementById("tip").textContent = near ? "Week: 12.5" : "";
}};
"""

PAGES = {
    "answers": page(hover("North: 12.5")),
    "markers-on-a-line": page(legend=LINE_WITH_TITLES.format(fill="#009E73")),
    "transparent-markers": page(legend=LINE_WITH_TITLES.format(fill="transparent")),
    "markers-in-a-canvas": page(LINE_IN_CANVAS),
    "null-with-unit": page(hover("Weight: null kg")),
    "undefined-with-unit": page(hover("Weight: undefined kg")),
    "infinity-with-unit": page(hover("Distance: Infinity km")),
    "labels-pass-the-mouse": page(
        hover("North: 12.5") + "document.getElementById('entry').onclick = () => { missingName(); };",
        legend="".join(
            f'<text x="{60 + 100 * i}" y="30" style="pointer-events: none">Label {i}</text>' for i in range(4)
        )
        + '<rect id="entry" style="cursor: pointer" x="700" y="20" width="120" height="24" fill="#4A4A44"/>',
    ),
    "silent": page(),
    "only-chart-title": page(
        legend='<svg x="650" y="10" width="300" height="80"><title>Pygal</title><rect width="300" height="80" fill="#4A4A44"/></svg>'
    ),
    "only-page-control": page(
        "document.body.insertAdjacentHTML('beforeend', '<details title=\"Click to view actions\""
        ' style="position:absolute;left:650px;top:10px;width:300px;height:80px;background:#4A4A44"><summary></summary></details>\');'
    ),
    "undefined": page(hover("North: undefined")),
    "null": page(hover("Share: null")),
    "words-not-values": page(hover("Null model: 0.04, null hypothesis kept, undefined behavior, Infinity Pool")),
    "nan": page(hover("Count: NaN")),
    "placeholder": page(hover("Distance: ???")),
    "unfilled": page(hover("@{Month name}")),
    "raw-number": page(hover("29.16308366")),
    "doubled-unit": page(hover("$$18,900")),
    "markup": page(hover("<b>North</b>")),
    "throws-on-hover": page(HOVER.format(on="tip.textContent = 'North'; missingName();")),
    "file-missing": page(hover("North: 12.5"), head='<script src="not-there.js"></script>'),
    "tile-missing": page(hover("North: 12.5") + "new Image().src = 'tiles/3/2/1.png';"),
    "button-next": page(
        hover("North: 12.5") + "document.getElementById('next').onclick = () => { marks[7].style.display = 'none'; };",
        legend='<rect id="next" style="cursor:pointer" x="700" y="20" width="120" height="24" fill="#4A4A44"/>',
    ),
    "leaves-window": page(hover("North: 12.5") + "tip.style.left = '-40px';"),
    "in-shadow": page(
        "const tip = document.body.appendChild(document.createElement('div')).attachShadow({ mode: 'open' })"
        ".appendChild(document.createElement('div')); tip.style.cssText = 'position:absolute;left:400px;top:520px';"
        " marks.forEach((mark) => { mark.onmouseenter = () => { tip.textContent = 'North: 12.5'; }; mark.onmouseleave = () => { tip.textContent = ''; }; });"
    ),
    "opens-late": page(
        "let timer; const tip = document.getElementById('tip'); document.onmousemove = (event) => { clearTimeout(timer); tip.textContent = '';"
        " if (event.target.classList.contains('mark')) timer = setTimeout(() => { tip.textContent = 'North: 12.5'; }, 250); };"
    ),
    "empty": '<!DOCTYPE html><html><body style="background:#FAF8F1"></body></html>',
    "svg-title": page("marks.forEach((mark, i) => { mark.innerHTML = `<title>Column ${i}</title>`; });"),
    "in-frame": f'<!DOCTYPE html><html><body style="margin:0"><iframe style="border:0;width:1000px;height:620px" srcdoc="{page(hover("North: 12.5")).replace("&", "&amp;").replace(chr(34), "&quot;")}"></iframe></body></html>',
    "legend-toggles": legend_page("marks[7].style.display = clicks % 2 ? 'none' : '';"),
    "legend-dead": legend_page(""),
    "legend-stuck": legend_page("marks[7].style.display = 'none';"),
    "legend-throws": legend_page("missingName();"),
}


@dataclass
class Report:
    code: int
    lines: list[str]
    data: dict[str, object]

    def kinds(self, *, advisory: bool = False) -> list[str]:
        return [line["kind"] for line in self.data["findings"] if line["advisory"] is advisory]


@dataclass
class Checkout:
    root: Path
    node: str

    def run(self, script: Path, *args: str, cwd: Path, theme: str = "light") -> subprocess.CompletedProcess[str]:
        environment = {key: value for key, value in os.environ.items() if not key.startswith("ANYPLOT_")}
        return subprocess.run(
            [self.node, str(self.root / script), *args],
            cwd=cwd,
            env=environment | {"ANYPLOT_THEME": theme},
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )

    def check(self, html: Path, library: str) -> Report:
        out = html.with_suffix(".json")
        done = self.run(PAGE_CHECK, str(html), f"--library={library}", f"--out={out}", cwd=html.parent)
        assert out.is_file(), done.stderr
        return Report(done.returncode, done.stdout.splitlines(), json.loads(out.read_text(encoding="utf-8")))


@pytest.fixture(scope="module")
def checkout(tmp_path_factory: pytest.TempPathFactory) -> Checkout:
    node = shutil.which("node")
    modules = Path(os.environ.get("ANYPLOT_NODE_MODULES", REPO_ROOT / "node_modules"))
    if node is None or not (modules / "playwright" / "package.json").is_file():
        skip_or_fail_js_runtime("needs node on PATH and the lock's node_modules (npm ci, or ANYPLOT_NODE_MODULES)")
    root = tmp_path_factory.mktemp("checkout")
    for script in (HARNESS, PAGE_CHECK):
        (root / script).parent.mkdir(parents=True)
        shutil.copy(REPO_ROOT / script, root / script)
    (root / "node_modules").symlink_to(modules.resolve(), target_is_directory=True)
    made = Checkout(root, node)
    probe = root / "chartjs.js"
    probe.write_text(CHARTJS, encoding="utf-8")
    done = made.run(HARNESS, probe.name, cwd=root)
    if done.returncode != 0:
        skip_or_fail_js_runtime(f"the harness cannot render here (no browser?): {done.stderr.strip()[-300:]}")
    return made


@pytest.fixture(scope="module")
def reports(checkout: Checkout, tmp_path_factory: pytest.TempPathFactory) -> dict[str, Report]:
    work = tmp_path_factory.mktemp("pages")
    jobs: list[tuple[str, Path, str]] = []
    for name, html in PAGES.items():
        (work / f"{name}.html").write_text(html, encoding="utf-8")
        jobs.append((name, work / f"{name}.html", "plotly" if name.startswith("legend") else "d3"))
    for library, source in (("chartjs", CHARTJS), ("echarts", ECHARTS)):
        (work / library).mkdir()
        (work / library / f"{library}.js").write_text(source, encoding="utf-8")
        done = checkout.run(HARNESS, f"{library}.js", cwd=work / library)
        assert done.returncode == 0, done.stderr
        jobs.append((library, work / library / "plot-light.html", library))
    with ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
        done_jobs = pool.map(lambda job: (job[0], checkout.check(job[1], job[2])), jobs)
        return dict(done_jobs)


@pytest.mark.parametrize(
    "name",
    [
        "answers",
        "svg-title",
        "in-frame",
        "in-shadow",
        "opens-late",
        "words-not-values",
        "legend-toggles",
        "markers-on-a-line",
        "transparent-markers",
        "markers-in-a-canvas",
    ],
)
def test_a_page_that_works_is_clean(reports: dict[str, Report], name: str) -> None:
    report = reports[name]
    assert (report.code, report.data["findings"]) == (0, [])
    assert report.data["hover"]["answered"] > 0
    assert any(line.startswith("page check: clean") for line in report.lines)


@pytest.mark.parametrize(
    ("name", "kind", "words"),
    [
        ("silent", "silent", "answers a hover"),
        ("only-chart-title", "silent", "answers a hover"),
        ("only-page-control", "silent", "answers a hover"),
        ("undefined", "text", "undefined"),
        ("null", "text", "null"),
        ("undefined-with-unit", "text", "undefined"),
        ("null-with-unit", "text", "null"),
        ("infinity-with-unit", "text", "Infinity"),
        ("nan", "text", "NaN"),
        ("placeholder", "text", "a placeholder"),
        ("unfilled", "text", "an unfilled placeholder"),
        ("raw-number", "text", "a raw number"),
        ("doubled-unit", "text", "a doubled unit"),
        ("markup", "text", "visible markup"),
        ("throws-on-hover", "script-error", "missingName"),
        ("file-missing", "not-loaded", "not-there.js"),
        ("empty", "blank", "next to nothing"),
        ("legend-stuck", "legend", "doesn't bring the picture back"),
    ],
)
def test_a_fault_is_named(reports: dict[str, Report], name: str, kind: str, words: str) -> None:
    report = reports[name]
    assert report.code == 1
    assert report.kinds() == [kind]
    assert any(line.startswith(f"page-check ({kind}): ") and words in line for line in report.lines)


def test_every_marker_of_a_line_is_hovered(reports: dict[str, Report]) -> None:
    for name in ("markers-on-a-line", "transparent-markers"):
        assert len(reports[name].data["hover"]["answers"]) == len(MARKERS)


@pytest.mark.parametrize("name", ["legend-throws", "labels-pass-the-mouse"])
def test_a_legend_click_that_throws_is_named_with_its_entry(reports: dict[str, Report], name: str) -> None:
    report = reports[name]
    assert report.code == 1
    assert report.kinds() == ["script-error", "legend"]
    assert len(report.data["legend"]) == 1


@pytest.mark.parametrize(
    ("name", "kind"),
    [("legend-dead", "legend"), ("button-next", "legend"), ("tile-missing", "not-loaded"), ("leaves-window", "cut")],
)
def test_a_doubtful_case_is_only_a_hint(reports: dict[str, Report], name: str, kind: str) -> None:
    report = reports[name]
    assert (report.code, report.kinds(), report.kinds(advisory=True)) == (0, [], [kind])
    assert any(line.startswith(f"page-check ({kind}): ") and line.endswith("(advisory)") for line in report.lines)


@pytest.mark.parametrize("library", ["chartjs", "echarts"])
def test_a_canvas_library_is_read_through_its_own_objects(reports: dict[str, Report], library: str) -> None:
    report = reports[library]
    assert (report.code, report.data["findings"]) == (0, [])
    assert any("North" in answer["text"] for answer in report.data["hover"]["answers"])
    assert len(report.data["legend"]) == 2
    assert all(click["changed"] > 2000 > click["left"] for click in report.data["legend"])


@pytest.mark.parametrize("args", [["plot.html", "--library=matplotlib"], ["not-there.html", "--library=d3"], []])
def test_a_check_that_cannot_run_exits_2(checkout: Checkout, tmp_path: Path, args: list[str]) -> None:
    (tmp_path / "plot.html").write_text(PAGES["answers"], encoding="utf-8")
    done = checkout.run(PAGE_CHECK, *args, cwd=tmp_path)
    assert done.returncode == 2
    assert done.stderr.startswith("page check: not run (")


def test_a_page_that_hangs_ends_at_the_time_limit(checkout: Checkout, tmp_path: Path) -> None:
    (tmp_path / "plot.html").write_text(page(HOVER.format(on="while (true) {}")), encoding="utf-8")
    done = checkout.run(PAGE_CHECK, "plot.html", "--library=d3", "--limit=8", cwd=tmp_path)
    assert done.returncode == 2
    assert "took longer than 8 seconds" in done.stderr


def test_the_check_knows_every_interactive_library() -> None:
    source = (REPO_ROOT / PAGE_CHECK).read_text(encoding="utf-8")
    line = next(line for line in source.splitlines() if line.startswith("const LIBRARIES = "))
    assert set(json.loads(line.removeprefix("const LIBRARIES = ").rstrip(";"))) == set(INTERACTIVE_LIBRARIES)
