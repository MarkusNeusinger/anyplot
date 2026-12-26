// anyplot.ai
// circos-basic: Circos Plot
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "Chromosome";  // role: source
const TARGET = "Linked chromosome";  // role: target
const VALUE = "Supporting reads";  // role: value
const SIZE = "Size (Mb)";  // role: segment_size
const DENSITY = "Gene density (genes per Mb)";  // role: track_data

// Data: replace this block with your own records, one object per link. The
// size and the gene density of a segment repeat on each row of that source.
// Sizes are approximate human karyotype lengths for chr1-chr8; links are
// undirected structural variants (supporting read count).
const data = [
  { [SOURCE]: "Chr1", [TARGET]: "Chr2", [VALUE]: 45, [SIZE]: 248, [DENSITY]: 8.3 },
  { [SOURCE]: "Chr1", [TARGET]: "Chr3", [VALUE]: 12, [SIZE]: 248, [DENSITY]: 8.3 },
  { [SOURCE]: "Chr1", [TARGET]: "Chr5", [VALUE]: 30, [SIZE]: 248, [DENSITY]: 8.3 },
  { [SOURCE]: "Chr1", [TARGET]: "Chr7", [VALUE]: 8, [SIZE]: 248, [DENSITY]: 8.3 },
  { [SOURCE]: "Chr2", [TARGET]: "Chr4", [VALUE]: 55, [SIZE]: 242, [DENSITY]: 5.4 },
  { [SOURCE]: "Chr2", [TARGET]: "Chr6", [VALUE]: 22, [SIZE]: 242, [DENSITY]: 5.4 },
  { [SOURCE]: "Chr3", [TARGET]: "Chr4", [VALUE]: 18, [SIZE]: 198, [DENSITY]: 5.4 },
  { [SOURCE]: "Chr3", [TARGET]: "Chr6", [VALUE]: 40, [SIZE]: 198, [DENSITY]: 5.4 },
  { [SOURCE]: "Chr3", [TARGET]: "Chr7", [VALUE]: 10, [SIZE]: 198, [DENSITY]: 5.4 },
  { [SOURCE]: "Chr4", [TARGET]: "Chr5", [VALUE]: 25, [SIZE]: 190, [DENSITY]: 4.0 },
  { [SOURCE]: "Chr4", [TARGET]: "Chr8", [VALUE]: 33, [SIZE]: 190, [DENSITY]: 4.0 },
  { [SOURCE]: "Chr5", [TARGET]: "Chr6", [VALUE]: 15, [SIZE]: 181, [DENSITY]: 4.9 },
  { [SOURCE]: "Chr5", [TARGET]: "Chr7", [VALUE]: 48, [SIZE]: 181, [DENSITY]: 4.9 },
  { [SOURCE]: "Chr6", [TARGET]: "Chr8", [VALUE]: 20, [SIZE]: 170, [DENSITY]: 6.2 },
  { [SOURCE]: "Chr7", [TARGET]: "Chr8", [VALUE]: 28, [SIZE]: 159, [DENSITY]: 5.8 },
  { [SOURCE]: "Chr8", [TARGET]: "Chr2", [VALUE]: 14, [SIZE]: 145, [DENSITY]: 4.8 },
];

// Plot: reads only data and the constants above
// Segments in the order of their source rows, then any only ever a target.
const chromNames = [...new Set([...data.map((d) => d[SOURCE]), ...data.map((d) => d[TARGET])])];
const segmentSizes = chromNames.map((name) => data.find((d) => d[SOURCE] === name)?.[SIZE] ?? 0);
const density = chromNames.map((name) => data.find((d) => d[SOURCE] === name)?.[DENSITY] ?? 0);
const links = data.map((d) => [chromNames.indexOf(d[SOURCE]), chromNames.indexOf(d[TARGET]), d[VALUE]]);

const n = chromNames.length;
const linkMatrix = Array.from({ length: n }, () => new Array(n).fill(0));
for (const [i, j, value] of links) {
  linkMatrix[i][j] = value;
  linkMatrix[j][i] = value;
}
const nodeTotal = linkMatrix.map((row) => row.reduce((a, b) => a + b, 0));

// Each chromosome keeps a distinct Imprint hue (brand green leads at slot 0).
const segmentColors = chromNames.map((_, i) => t.palette[i % t.palette.length]);

// Bars grow from zero; a full bar is 10 genes per Mb, or the next whole number above the data.
const fullBar = Math.max(10, Math.ceil(Math.max(...density)));
const barColor = t.divMarks[Math.floor(t.divMarks.length / 2)][1]; // the neutral gray of the marks ramp

const lowerFirst = (text) => text.charAt(0).toLowerCase() + text.slice(1);
const captionLines = [
  `Arc length: ${lowerFirst(SIZE)} · ribbon width: ${lowerFirst(VALUE)}`,
  `Inner bars: gene density, full bar = ${fullBar} genes per Mb`,
];

const hexToRgba = (hex, alpha) => {
  const h = hex.replace("#", "");
  return `rgba(${parseInt(h.slice(0, 2), 16)}, ${parseInt(h.slice(2, 4), 16)}, ${parseInt(h.slice(4, 6), 16)}, ${alpha})`;
};

// --- Circos plugin: names, density bars, ribbons, caption -------------------
// Chart.js has no native circos/chord type, but its plugin API exposes the
// live canvas plus the doughnut's computed arc geometry. Dataset 0 is the
// segment ring and dataset 1 the pale band that carries the density bars;
// ribbons anchor to the band's inner edge and bow through the centre, and
// their end-width is proportional to the supporting reads on one global scale.
// Each ribbon is kept as a Path2D so hovering it can name the link.
let ribbonPaths = [];
let hovered = null;

const circosPlugin = {
  id: "circosPlugin",
  afterDatasetsDraw(chart) {
    const segmentArcs = chart.getDatasetMeta(0).data;
    const trackArcs = chart.getDatasetMeta(1).data;
    if (!segmentArcs.length || !trackArcs.length) return;

    const { x: cx, y: cy, outerRadius } = segmentArcs[0].getProps(["x", "y", "outerRadius"], true);
    const { innerRadius: innerR, outerRadius: bandOuterR } = trackArcs[0].getProps(["innerRadius", "outerRadius"], true);
    const ctx = chart.ctx;
    const pointAt = (angle, r) => [cx + r * Math.cos(angle), cy + r * Math.sin(angle)];
    ctx.save();

    // Chromosome names beside their arcs, level, never rotated.
    ctx.font = "600 21px sans-serif";
    ctx.fillStyle = t.ink;
    let lowestName = cy + outerRadius;
    segmentArcs.forEach((arc, i) => {
      const { startAngle, endAngle } = arc.getProps(["startAngle", "endAngle"], true);
      const mid = (startAngle + endAngle) / 2;
      const [x, y] = pointAt(mid, outerRadius + 16);
      const cos = Math.cos(mid);
      const sin = Math.sin(mid);
      ctx.textAlign = Math.abs(cos) < 0.3 ? "center" : cos > 0 ? "left" : "right";
      ctx.textBaseline = sin > 0.5 ? "top" : sin < -0.5 ? "bottom" : "middle";
      ctx.fillText(chromNames[i], x, y);
      lowestName = Math.max(lowestName, y + (sin > 0.5 ? 24 : sin > -0.5 ? 12 : 0));
    });

    // Density bars in the pale band, growing from the band's inner edge.
    const pad = 0.012;
    ctx.fillStyle = barColor;
    trackArcs.forEach((arc, i) => {
      const { startAngle, endAngle } = arc.getProps(["startAngle", "endAngle"], true);
      const top = innerR + (bandOuterR - innerR) * Math.min(1, density[i] / fullBar);
      ctx.beginPath();
      ctx.arc(cx, cy, top, startAngle + pad, endAngle - pad);
      ctx.arc(cx, cy, innerR, endAngle - pad, startAngle + pad, true);
      ctx.closePath();
      ctx.fill();
    });

    // One global scale for every slot: radians per supporting read, the largest
    // that still fits each segment's links inside its own arc (with a margin).
    const arcProps = segmentArcs.map((arc) => arc.getProps(["startAngle", "endAngle"], true));
    const radPerRead = 0.88 * Math.min(...arcProps.map((p, i) => (p.endAngle - p.startAngle) / nodeTotal[i]));

    // Angular interval [a0, a1] of every ordered slot (i -> j), packed in the
    // middle of arc i; its width is the link value times the global scale.
    const slot = arcProps.map(({ startAngle, endAngle }, i) => {
      let a = (startAngle + endAngle) / 2 - (nodeTotal[i] * radPerRead) / 2;
      return linkMatrix[i].map((value) => {
        const a0 = a;
        a += value * radPerRead;
        return [a0, a];
      });
    });

    // Strongest first, weakest last, all with the same opacity.
    ribbonPaths = [...links]
      .sort((a, b) => b[2] - a[2])
      .map(([i, j, value]) => {
        const [si0, si1] = slot[i][j];
        const [sj0, sj1] = slot[j][i];
        const [xi, yi] = pointAt(si0, innerR);
        const [xj, yj] = pointAt(sj0, innerR);

        const path = new Path2D();
        path.moveTo(xi, yi);
        path.arc(cx, cy, innerR, si0, si1);    // ride segment i's inner edge
        path.quadraticCurveTo(cx, cy, xj, yj); // bow through the centre to j
        path.arc(cx, cy, innerR, sj0, sj1);    // ride segment j's inner edge
        path.quadraticCurveTo(cx, cy, xi, yi); // bow back through the centre
        path.closePath();

        const color = segmentColors[Math.min(i, j)];
        ctx.lineJoin = "round";
        ctx.lineWidth = 1.5;
        ctx.fillStyle = hexToRgba(color, 0.55);
        ctx.strokeStyle = hexToRgba(color, 0.9);
        ctx.fill(path);
        ctx.stroke(path);
        return { path, text: `${chromNames[i]} – ${chromNames[j]}: ${value} ${lowerFirst(VALUE)}` };
      });

    // Caption, with a clear gap below the lowest name.
    ctx.fillStyle = t.inkSoft;
    ctx.font = "19px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    captionLines.forEach((line, k) => ctx.fillText(line, cx, lowestName + 34 + k * 28));
    ctx.restore();
  },
  // Name the link under the pointer through the chart's own tooltip.
  afterEvent(chart, args) {
    const { event } = args;
    if (args.replay || event.type !== "mousemove" || event.x == null) return;
    const index = ribbonPaths.map((r) => chart.ctx.isPointInPath(r.path, event.x * (chart.currentDevicePixelRatio || 1), event.y * (chart.currentDevicePixelRatio || 1))).lastIndexOf(true);
    hovered = index >= 0 ? ribbonPaths[index].text : null;
    if (hovered) {
      chart.tooltip.setActiveElements([{ datasetIndex: 0, index: 0 }], { x: event.x, y: event.y });
      chart.update();
    }
  },
};

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart: two concentric doughnut rings (segments + pale band for the bars)
// plus the circos plugin above.
new Chart(canvas, {
  type: "doughnut",
  data: {
    labels: chromNames,
    datasets: [
      {
        label: SOURCE,
        data: segmentSizes,
        backgroundColor: segmentColors,
        borderWidth: 0,
        spacing: 8,
        radius: "100%",
        cutout: "80%",
      },
      {
        label: DENSITY,
        data: segmentSizes,
        backgroundColor: hexToRgba(t.ink, 0.1),
        borderWidth: 0,
        spacing: 8,
        radius: "78%",
        cutout: "64%",
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 30, bottom: 130, left: 80, right: 80 } },
    plugins: {
      title: {
        display: true,
        text: "circos-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 4, bottom: 48 },
      },
      legend: { display: false },
      tooltip: {
        callbacks: {
          title: (items) => (hovered ? "" : items[0].label),
          label: (item) =>
            hovered
              ? hovered
              : item.datasetIndex === 0
                ? `${SIZE}: ${item.parsed}`
                : `${DENSITY}: ${density[item.dataIndex].toFixed(1)}`,
        },
      },
    },
  },
  plugins: [circosPlugin],
});
