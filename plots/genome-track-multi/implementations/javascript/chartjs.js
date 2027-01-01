// anyplot.ai
// genome-track-multi: Genome Track Viewer
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01

const t = window.ANYPLOT_TOKENS;
const THEME = window.ANYPLOT_THEME;
const NEUTRAL = t.ink; // structural/reference elements (Imprint "neutral" anchor == INK)
const BAND_FILL = THEME === "light" ? "rgba(26,26,23,0.035)" : "rgba(240,239,232,0.035)";

// Tiny fixed-seed LCG — the browser has no seeded RNG.
function makeLcg(seed) {
  let state = seed >>> 0;
  return function () {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

// Columns: set these to your data's column names
const CHROM = "chromosome"; // role: chromosome
const START = "start"; // role: start
const END = "end"; // role: end
const TRACK = "track"; // role: track
const FEATURE = "feature_type"; // role: feature_type
const VALUE = "value"; // role: value
const STRAND = "strand"; // role: strand
const LABEL = "label"; // role: label

// Constants
const COVERAGE_POINTS = 90;
const FORWARD_STRAND = "+"; // strand value drawn with right-pointing chevrons
const QUALITY_SCALE = 100; // variant quality is a Phred-like score out of 100
const TICK_INTERVALS = 8; // evenly spaced position ticks across the region
const DEPTH_STEP = 40; // the read-depth scale ends at a multiple of this
const DEPTH_TITLE = "Read depth (×)";
const QUALITY_TITLE = "Quality score";
const SCALE_FONT = "14px sans-serif";

// Data: replace this block with your own records, one object per row
const rng = makeLcg(42);
const REGION_START = 140720000;
const REGION_END = 140880000;
const exonRows = [
  ["MYCT2", "+", [[140723000, 140725500], [140732000, 140733200], [140741000, 140742800], [140758000, 140760000]]],
  ["PALB3", "-", [[140800000, 140802000], [140815000, 140816500], [140830000, 140832000], [140848000, 140850000]]],
].flatMap(([label, strand, exons]) =>
  exons.map(([s, e]) => ({ [CHROM]: "chr7", [START]: s, [END]: e, [TRACK]: "genes", [FEATURE]: "exon", [VALUE]: null, [STRAND]: strand, [LABEL]: label })),
);
const regulatoryRows = [
  [140720400, 140723000, "promoter", "MYCT2 promoter"],
  [140762200, 140764600, "enhancer", "Enh-1"],
  [140850000, 140853400, "promoter", "PALB3 promoter"], // minus strand: upstream is the higher-coordinate side
  [140835800, 140838900, "enhancer", "Enh-2"],
  [140860200, 140863500, "enhancer", "Enh-3"],
].map(([s, e, type, label]) => ({ [CHROM]: "chr7", [START]: s, [END]: e, [TRACK]: "regulatory", [FEATURE]: type, [VALUE]: null, [STRAND]: null, [LABEL]: label }));
// Sequencing read depth, enriched over exons.
const coverageRows = Array.from({ length: COVERAGE_POINTS + 1 }, (_, i) => {
  const pos = REGION_START + (i / COVERAGE_POINTS) * (REGION_END - REGION_START);
  let depth = 26 + 13 * Math.sin(i / 5.5) + rng() * 9;
  if (exonRows.some((r) => pos >= r[START] && pos <= r[END])) depth += 34;
  return { [CHROM]: "chr7", [START]: pos, [END]: pos, [TRACK]: "coverage", [FEATURE]: "depth", [VALUE]: Math.max(5, depth), [STRAND]: null, [LABEL]: null };
});
const VARIANT_TYPES = [
  "SNP", "SNP", "indel", "SNP", "SNP", "indel", "SNP", "SNP",
  "indel", "SNP", "SNP", "indel", "SNP", "indel", "SNP", "SNP",
];
const variantRows = VARIANT_TYPES.map((type, i) => {
  const pos = REGION_START + 6000 + rng() * (REGION_END - REGION_START - 12000);
  const quality = 22 + rng() * 78;
  return { [CHROM]: "chr7", [START]: pos, [END]: pos, [TRACK]: "variants", [FEATURE]: type, [VALUE]: quality, [STRAND]: null, [LABEL]: `var${1000 + i}` };
});
const data = [...exonRows, ...regulatoryRows, ...coverageRows, ...variantRows];

// Plot: reads only data and the constants above
const uniq = (arr) => [...new Set(arr)];
const cap = (s) => (s == null ? "" : String(s).charAt(0).toUpperCase() + String(s).slice(1));
const rowsOf = (track) => data.filter((d) => d[TRACK] === track);

// Row layout: the tracks in order of appearance, first track on top.
const tracks = uniq(data.map((d) => d[TRACK]));
const nRows = tracks.length;
const ROW = Object.fromEntries(tracks.map((name, i) => [name, nRows - 1 - i]));
const ROW_LABELS = Object.fromEntries(tracks.map((name) => [ROW[name] + 0.5, cap(name)]));

// What a track draws follows from its rows: strand -> gene structure,
// no value -> regulatory boxes, otherwise the denser value track is the
// coverage area and the sparser one the variant lollipops.
const hasValue = (d) => d[VALUE] != null;
const geneTrack = tracks.find((name) => rowsOf(name).some((d) => d[STRAND] != null));
const regTrack = tracks.find((name) => name !== geneTrack && !rowsOf(name).some(hasValue));
const valueTracks = tracks
  .filter((name) => name !== geneTrack && name !== regTrack)
  .sort((a, b) => rowsOf(b).length - rowsOf(a).length);
const covTrack = valueTracks[0];
const varTrack = valueTracks[1];
const rowBase = (name) => (name === undefined ? 0 : ROW[name]);
const GENES_Y = rowBase(geneTrack) + 0.5;
const REG_Y = rowBase(regTrack) + 0.5;
const COV_BASE = rowBase(covTrack) + 0.08;
const COV_TOP = rowBase(covTrack) + 0.92;
const VAR_BASE = rowBase(varTrack) + 0.12;
const VAR_TOP = rowBase(varTrack) + 0.88;

const geneRows = rowsOf(geneTrack);
const regRows = rowsOf(regTrack);
const covRows = rowsOf(covTrack).filter(hasValue);
const varRows = rowsOf(varTrack).filter(hasValue);
const genes = uniq(geneRows.map((d) => d[LABEL])).map((label) => {
  const exons = geneRows.filter((d) => d[LABEL] === label).sort((a, b) => a[START] - b[START]);
  return { label, strand: exons[0][STRAND], exons: exons.map((d) => [d[START], d[END]]) };
});
const regTypes = uniq(regRows.map((d) => d[FEATURE]));
const varTypes = uniq(varRows.map((d) => d[FEATURE]));

const pal = (i) => t.palette[i % t.palette.length];
const EXON_COLOR = pal(0); // Imprint palette position 1 — always first series
const REG_COLOR = Object.fromEntries(regTypes.map((ty, i) => [ty, pal(1 + i)]));
const COVERAGE_COLOR = pal(3);
const VARIANT_COLOR = Object.fromEntries(varTypes.map((ty, i) => [ty, pal(5 + i)]));

// The x range follows the coverage track (it spans the whole region).
const spanRows = covRows.length ? covRows : data;
const regionStart = Math.min(...spanRows.map((d) => d[START]));
const regionEnd = Math.max(...spanRows.map((d) => d[END]));
const regionSpan = regionEnd - regionStart;
const maxDepth = Math.ceil(Math.max(...covRows.map((d) => d[VALUE])) / DEPTH_STEP) * DEPTH_STEP;
const qualityScale = Math.max(QUALITY_SCALE, ...varRows.map((d) => d[VALUE]));
const chromosome = data[0][CHROM];

// Coverage and variant heights, mapped into each track's own row band.
const covY = (d) => COV_BASE + (d[VALUE] / maxDepth) * (COV_TOP - COV_BASE);
const varY = (d) => VAR_BASE + (d[VALUE] / qualityScale) * (VAR_TOP - VAR_BASE);

// Tooltip texts, one per mark.
const mb = (pos) => (pos / 1e6).toFixed(4) + " Mb";
const span = (d, name) => `${name}: ${mb(d[START])} – ${mb(d[END])}`;
const varInfo = (d) => `${d[FEATURE]} at ${mb(d[START])}, quality ${d[VALUE].toFixed(0)}`;

// Datasets carry every mark; `legendHidden` keeps helper datasets (backbone,
// stems, chevrons, lollipop heads) out of the legend.
const datasets = [
  // Intron backbone: one line per gene across its span.
  ...genes.map((g) => ({
    type: "line",
    label: `${g.label} backbone`,
    data: [
      { x: g.exons[0][0], y: GENES_Y },
      { x: g.exons[g.exons.length - 1][1], y: GENES_Y },
    ],
    borderColor: NEUTRAL,
    borderWidth: 2,
    pointRadius: 0,
    legendHidden: true,
    order: 6,
  })),
  // Strand chevrons at each intron midpoint, pointing along the gene's strand.
  ...genes.map((g) => ({
    type: "scatter",
    label: `${g.label} strand`,
    data: g.exons.slice(0, -1).map((ex, i) => ({ x: (ex[1] + g.exons[i + 1][0]) / 2, y: GENES_Y })),
    pointStyle: "triangle",
    pointRadius: 7,
    rotation: g.strand === FORWARD_STRAND ? 90 : -90,
    backgroundColor: NEUTRAL,
    borderWidth: 0,
    legendHidden: true,
    order: 5,
  })),
  // Exons: floating bars from start to end.
  {
    type: "bar",
    indexAxis: "y",
    label: cap(geneRows[0][FEATURE]),
    data: geneRows.map((d) => ({ x: [d[START], d[END]], y: GENES_Y })),
    info: geneRows.map((d) => span(d, `${d[LABEL]} (${d[STRAND]}) exon`)),
    backgroundColor: EXON_COLOR,
    barThickness: 36,
    grouped: false,
    borderSkipped: false,
    order: 4,
  },
  // Regulatory elements: floating bars, one dataset per element type.
  ...regTypes.map((ty) => ({
    type: "bar",
    indexAxis: "y",
    label: cap(ty),
    data: regRows.filter((d) => d[FEATURE] === ty).map((d) => ({ x: [d[START], d[END]], y: REG_Y })),
    info: regRows.filter((d) => d[FEATURE] === ty).map((d) => span(d, d[LABEL])),
    backgroundColor: REG_COLOR[ty],
    barThickness: 30,
    grouped: false,
    borderSkipped: false,
    order: 4,
  })),
  // Coverage: filled area from the track's own baseline.
  {
    type: "line",
    label: "Coverage depth",
    data: covRows.map((d) => ({ x: d[START], y: covY(d) })),
    info: covRows.map((d) => `Read depth ${d[VALUE].toFixed(0)}× at ${mb(d[START])}`),
    pointHitRadius: 10,
    borderColor: COVERAGE_COLOR,
    backgroundColor: COVERAGE_COLOR + "8c",
    borderWidth: 2.5,
    pointRadius: 0,
    tension: 0,
    fill: { target: { value: COV_BASE } },
    order: 4,
  },
  // Lollipop stems and heads, per variant type; height encodes quality.
  ...varTypes.map((ty) => ({
    type: "bar",
    label: ty === ty.toUpperCase() ? ty : cap(ty),
    group: ty,
    data: varRows.filter((d) => d[FEATURE] === ty).map((d) => ({ x: d[START], y: [VAR_BASE, varY(d)] })),
    info: varRows.filter((d) => d[FEATURE] === ty).map((d) => varInfo(d)),
    backgroundColor: VARIANT_COLOR[ty],
    barThickness: 3,
    grouped: false,
    borderSkipped: false,
    order: 4,
  })),
  ...varTypes.map((ty) => ({
    type: "scatter",
    label: `${ty} heads`,
    group: ty,
    data: varRows.filter((d) => d[FEATURE] === ty).map((d) => ({ x: d[START], y: varY(d) })),
    info: varRows.filter((d) => d[FEATURE] === ty).map((d) => varInfo(d)),
    pointRadius: 7.5,
    backgroundColor: VARIANT_COLOR[ty],
    borderColor: t.pageBg,
    borderWidth: 1.5,
    legendHidden: true,
    order: 3,
  })),
];

// Chart.js has no per-track band or text-on-data feature, so this plugin only
// shades the track bands, draws the separator rules and writes gene names;
// every data mark above is a dataset.
const trackChromePlugin = {
  id: "trackChrome",
  beforeDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const y = scales.y;
    ctx.save();
    tracks.filter((_, i) => i % 2 === 0).forEach((name) => {
      const row = ROW[name];
      const top = y.getPixelForValue(row + 1);
      const bottom = y.getPixelForValue(row);
      ctx.fillStyle = BAND_FILL;
      ctx.fillRect(chartArea.left, top, chartArea.right - chartArea.left, bottom - top);
    });
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1;
    for (let row = 1; row < nRows; row++) {
      const py = y.getPixelForValue(row);
      ctx.beginPath();
      ctx.moveTo(chartArea.left, py);
      ctx.lineTo(chartArea.right, py);
      ctx.stroke();
    }
    ctx.restore();
  },
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();
    ctx.fillStyle = t.ink;
    ctx.font = "600 15px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "bottom";
    genes.forEach((gene) => {
      ctx.fillText(`${gene.label} (${gene.strand})`, scales.x.getPixelForValue(gene.exons[0][0]), scales.y.getPixelForValue(GENES_Y) - 24);
    });
    ctx.restore();

    // Value axes at the right edge, level with each track's own band.
    const axes = [
      { title: DEPTH_TITLE, top: maxDepth, base: COV_BASE, high: COV_TOP },
      { title: QUALITY_TITLE, top: qualityScale, base: VAR_BASE, high: VAR_TOP },
    ];
    const axisX = chart.chartArea.right + 14;
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.fillStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.font = SCALE_FONT;
    axes.forEach((ax) => {
      const yAt = (v) => scales.y.getPixelForValue(ax.base + (v / ax.top) * (ax.high - ax.base));
      ctx.beginPath();
      ctx.moveTo(axisX, yAt(0));
      ctx.lineTo(axisX, yAt(ax.top));
      [0, ax.top / 2, ax.top].forEach((v) => {
        ctx.moveTo(axisX, yAt(v));
        ctx.lineTo(axisX + 6, yAt(v));
      });
      ctx.stroke();
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      [0, ax.top / 2, ax.top].forEach((v) => ctx.fillText(String(v), axisX + 10, yAt(v)));
      ctx.save();
      ctx.translate(axisX + 62, (yAt(0) + yAt(ax.top)) / 2);
      ctx.rotate(Math.PI / 2);
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(ax.title, 0, 0);
      ctx.restore();
    });
    ctx.restore();
  },
};

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ---------------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "nearest", intersect: true },
    layout: { padding: { top: 8, right: 100, bottom: 4, left: 4 } },
    plugins: {
      title: {
        display: true,
        text: "genome-track-multi · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { bottom: 4 },
      },
      subtitle: {
        display: true,
        text: "Marker height and lollipop stem length encode variant quality score",
        color: t.inkSoft,
        font: { size: 13, style: "italic" },
        padding: { bottom: 14 },
      },
      legend: {
        position: "bottom",
        // A variant entry stands for its stems and its heads: show or hide both.
        onClick: (e, item, legend) => {
          const chart = legend.chart;
          const ds = chart.data.datasets[item.datasetIndex];
          const show = !chart.isDatasetVisible(item.datasetIndex);
          chart.data.datasets.forEach((other, i) => {
            if (i === item.datasetIndex || (ds.group != null && other.group === ds.group)) chart.setDatasetVisibility(i, show);
          });
          chart.update();
        },
        labels: {
          color: t.inkSoft,
          font: { size: 14 },
          boxWidth: 18,
          boxHeight: 14,
          filter: (item, chartData) => !chartData.datasets[item.datasetIndex].legendHidden,
        },
      },
      tooltip: {
        filter: (item) => item.dataset.info != null,
        callbacks: { title: () => "", label: (item) => item.dataset.info[item.dataIndex] },
      },
    },
    scales: {
      x: {
        type: "linear",
        offset: false,
        min: regionStart,
        max: regionEnd,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: regionSpan / TICK_INTERVALS,
          callback: (value) => (value / 1e6).toFixed(2) + " Mb",
        },
        grid: { color: t.grid, offset: false },
        border: { color: t.grid },
        title: { display: true, text: `Genomic Position — ${chromosome} (Mb)`, color: t.ink, font: { size: 16 } },
      },
      y: {
        type: "linear",
        offset: false,
        min: 0,
        max: nRows,
        afterBuildTicks: (axis) => {
          axis.ticks = tracks.map((name) => ({ value: ROW[name] + 0.5 }));
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 15, weight: "600" },
          callback: (value) => ROW_LABELS[value] ?? "",
        },
        grid: { display: false, offset: false },
        border: { display: false },
      },
    },
  },
  plugins: [trackChromePlugin],
});
