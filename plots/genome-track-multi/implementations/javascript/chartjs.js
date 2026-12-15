// anyplot.ai
// genome-track-multi: Genome Track Viewer
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-25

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

// Data: replace this block with your own records, one object per row
const rng = makeLcg(42);
const REGION_START = 140720000;
const REGION_END = 140880000;
const exonRows = [
  ["MYCT2", "+", [[140720000, 140722500], [140730000, 140731200], [140740000, 140741800], [140758000, 140760000]]],
  ["PALB3", "-", [[140800000, 140802000], [140815000, 140816500], [140830000, 140832000], [140848000, 140850000]]],
].flatMap(([label, strand, exons]) =>
  exons.map(([s, e]) => ({ [CHROM]: "chr7", [START]: s, [END]: e, [TRACK]: "genes", [FEATURE]: "exon", [VALUE]: null, [STRAND]: strand, [LABEL]: label })),
);
const regulatoryRows = [
  [140717200, 140719700, "promoter", "MYCT2 promoter"],
  [140762200, 140764600, "enhancer", "Enh-1"],
  [140795800, 140799200, "promoter", "PALB3 promoter"],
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
  return { [CHROM]: "chr7", [START]: pos, [END]: pos, [TRACK]: "variants", [FEATURE]: type, [VALUE]: quality, [STRAND]: null, [LABEL]: `${type === "SNP" ? "rs" : "in"}${1000 + i}` };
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
const maxDepth = Math.max(...covRows.map((d) => d[VALUE]));
const qualityScale = Math.max(QUALITY_SCALE, ...varRows.map((d) => d[VALUE]));
const chromosome = data[0][CHROM];

// Chart.js ships no genome-track geometry (exon boxes, strand chevrons,
// lollipop markers), so this plugin paints the tracks directly onto the
// scale's coordinate system while Chart.js owns axes, ticks and legend.
const genomeTracksPlugin = {
  id: "genomeTracks",
  beforeDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const y = scales.y;
    ctx.save();
    // Alternating subtle band shading to separate adjacent tracks.
    tracks.filter((_, i) => i % 2 === 0).forEach((name) => {
      const row = ROW[name];
      const top = y.getPixelForValue(row + 1);
      const bottom = y.getPixelForValue(row);
      ctx.fillStyle = BAND_FILL;
      ctx.fillRect(chartArea.left, top, chartArea.right - chartArea.left, bottom - top);
    });
    // Thin separator rules between tracks.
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
    const x = scales.x;
    const y = scales.y;
    const px = (pos) => x.getPixelForValue(pos);
    const py = (row) => y.getPixelForValue(row);

    // --- Genes: backbone line, exon boxes, strand chevrons -----------------
    ctx.save();
    genes.forEach((gene) => {
      const spanStart = gene.exons[0][0];
      const spanEnd = gene.exons[gene.exons.length - 1][1];
      const rowPx = py(GENES_Y);

      ctx.strokeStyle = NEUTRAL;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(px(spanStart), rowPx);
      ctx.lineTo(px(spanEnd), rowPx);
      ctx.stroke();

      // Strand chevrons at each intron midpoint.
      for (let i = 0; i < gene.exons.length - 1; i++) {
        const midPos = (gene.exons[i][1] + gene.exons[i + 1][0]) / 2;
        const cx = px(midPos);
        const dir = gene.strand === FORWARD_STRAND ? 1 : -1;
        ctx.fillStyle = NEUTRAL;
        ctx.beginPath();
        ctx.moveTo(cx - dir * 6, rowPx - 7);
        ctx.lineTo(cx + dir * 6, rowPx);
        ctx.lineTo(cx - dir * 6, rowPx + 7);
        ctx.closePath();
        ctx.fill();
      }

      // Exon boxes.
      ctx.fillStyle = EXON_COLOR;
      gene.exons.forEach(([s, e]) => {
        const width = Math.max(px(e) - px(s), 2);
        ctx.fillRect(px(s), rowPx - 18, width, 36);
      });

      // Gene label with strand arrow.
      ctx.fillStyle = t.ink;
      ctx.font = "600 15px sans-serif";
      ctx.textAlign = "left";
      ctx.textBaseline = "bottom";
      ctx.fillText(`${gene.label} (${gene.strand})`, px(spanStart), rowPx - 24);
    });
    ctx.restore();

    // --- Regulatory: colored boxes ------------------------------------------
    ctx.save();
    regRows.forEach((r) => {
      const rowPx = py(REG_Y);
      const width = Math.max(px(r[END]) - px(r[START]), 2);
      ctx.fillStyle = REG_COLOR[r[FEATURE]];
      ctx.fillRect(px(r[START]), rowPx - 15, width, 30);
    });
    ctx.restore();

    // --- Coverage: filled area plot -----------------------------------------
    ctx.save();
    const covY = (c) => py(COV_BASE + (c[VALUE] / maxDepth) * (COV_TOP - COV_BASE));
    ctx.beginPath();
    covRows.forEach((c, i) => {
      if (i === 0) ctx.moveTo(px(c[START]), py(COV_BASE));
      ctx.lineTo(px(c[START]), covY(c));
      if (i === covRows.length - 1) ctx.lineTo(px(c[START]), py(COV_BASE));
    });
    ctx.closePath();
    ctx.fillStyle = COVERAGE_COLOR + "8c"; // ~55% alpha fill
    ctx.fill();

    ctx.beginPath();
    covRows.forEach((c, i) => {
      const fn = i === 0 ? "moveTo" : "lineTo";
      ctx[fn](px(c[START]), covY(c));
    });
    ctx.strokeStyle = COVERAGE_COLOR;
    ctx.lineWidth = 2.5;
    ctx.stroke();
    ctx.restore();

    // --- Variants: lollipop markers -----------------------------------------
    ctx.save();
    varRows.forEach((v) => {
      const cx = px(v[START]);
      const topY = py(VAR_BASE + (v[VALUE] / qualityScale) * (VAR_TOP - VAR_BASE));
      const baseY = py(VAR_BASE);
      const color = VARIANT_COLOR[v[FEATURE]];

      ctx.strokeStyle = color;
      ctx.lineWidth = 3;
      ctx.beginPath();
      ctx.moveTo(cx, baseY);
      ctx.lineTo(cx, topY);
      ctx.stroke();

      ctx.beginPath();
      ctx.arc(cx, topY, 7.5, 0, Math.PI * 2);
      ctx.fillStyle = color;
      ctx.fill();
      ctx.lineWidth = 1.5;
      ctx.strokeStyle = t.pageBg;
      ctx.stroke();
    });
    ctx.restore();
  },
};

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ---------------------------------------------------------------------
// Chart.js supplies axes, legend and title; the plugin above paints the actual
// genome-track geometry. Legend entries are color-only proxy datasets (empty
// `data`) since Chart.js has no native exon/lollipop/area-band chart type.
new Chart(canvas, {
  type: "bar",
  data: {
    datasets: [
      ...(geneRows.length ? [{ label: cap(geneRows[0][FEATURE]), data: [], backgroundColor: EXON_COLOR }] : []),
      ...regTypes.map((ty) => ({ label: cap(ty), data: [], backgroundColor: REG_COLOR[ty] })),
      ...(covRows.length ? [{ label: "Coverage depth", data: [], backgroundColor: COVERAGE_COLOR }] : []),
      ...varTypes.map((ty) => ({ label: cap(ty), data: [], backgroundColor: VARIANT_COLOR[ty] })),
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 24, bottom: 4, left: 4 } },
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
        labels: { color: t.inkSoft, font: { size: 14 }, boxWidth: 18, boxHeight: 14 },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: regionStart - regionSpan * 0.01,
        max: regionEnd + regionSpan * 0.01,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (value) => (value / 1e6).toFixed(2) + " Mb",
          maxTicksLimit: 8,
        },
        grid: { color: t.grid },
        border: { color: t.grid },
        title: { display: true, text: `Genomic Position — ${chromosome} (Mb)`, color: t.ink, font: { size: 16 } },
      },
      y: {
        type: "linear",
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
        grid: { display: false },
        border: { display: false },
      },
    },
  },
  plugins: [genomeTracksPlugin],
});
