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
const EXPRESSION = "Expression (log2FC)";  // role: track_data

// Data: replace this block with your own records, one object per link. The
// size and the expression of a segment repeat on each row of that source.
// Sizes are approximate human karyotype lengths for chr1-chr8; links are
// undirected structural variants (supporting read count).
const data = [
  { [SOURCE]: "Chr1", [TARGET]: "Chr2", [VALUE]: 45, [SIZE]: 248, [EXPRESSION]: 1.8 },
  { [SOURCE]: "Chr1", [TARGET]: "Chr3", [VALUE]: 12, [SIZE]: 248, [EXPRESSION]: 1.8 },
  { [SOURCE]: "Chr1", [TARGET]: "Chr5", [VALUE]: 30, [SIZE]: 248, [EXPRESSION]: 1.8 },
  { [SOURCE]: "Chr1", [TARGET]: "Chr7", [VALUE]: 8, [SIZE]: 248, [EXPRESSION]: 1.8 },
  { [SOURCE]: "Chr2", [TARGET]: "Chr4", [VALUE]: 55, [SIZE]: 242, [EXPRESSION]: -1.4 },
  { [SOURCE]: "Chr2", [TARGET]: "Chr6", [VALUE]: 22, [SIZE]: 242, [EXPRESSION]: -1.4 },
  { [SOURCE]: "Chr3", [TARGET]: "Chr4", [VALUE]: 18, [SIZE]: 198, [EXPRESSION]: 0.6 },
  { [SOURCE]: "Chr3", [TARGET]: "Chr6", [VALUE]: 40, [SIZE]: 198, [EXPRESSION]: 0.6 },
  { [SOURCE]: "Chr3", [TARGET]: "Chr7", [VALUE]: 10, [SIZE]: 198, [EXPRESSION]: 0.6 },
  { [SOURCE]: "Chr4", [TARGET]: "Chr5", [VALUE]: 25, [SIZE]: 190, [EXPRESSION]: -2.2 },
  { [SOURCE]: "Chr4", [TARGET]: "Chr8", [VALUE]: 33, [SIZE]: 190, [EXPRESSION]: -2.2 },
  { [SOURCE]: "Chr5", [TARGET]: "Chr6", [VALUE]: 15, [SIZE]: 181, [EXPRESSION]: 1.1 },
  { [SOURCE]: "Chr5", [TARGET]: "Chr7", [VALUE]: 48, [SIZE]: 181, [EXPRESSION]: 1.1 },
  { [SOURCE]: "Chr6", [TARGET]: "Chr8", [VALUE]: 20, [SIZE]: 170, [EXPRESSION]: -0.5 },
  { [SOURCE]: "Chr7", [TARGET]: "Chr8", [VALUE]: 28, [SIZE]: 159, [EXPRESSION]: 2.4 },
  { [SOURCE]: "Chr8", [TARGET]: "Chr2", [VALUE]: 14, [SIZE]: 145, [EXPRESSION]: -1.7 },
];

// Plot: reads only data and the constants above
// Segments in the order of their source rows, then any only ever a target.
const chromNames = [...new Set([...data.map((d) => d[SOURCE]), ...data.map((d) => d[TARGET])])];
const segmentSizes = chromNames.map((name) => data.find((d) => d[SOURCE] === name)?.[SIZE] ?? 0);
const expression = chromNames.map((name) => data.find((d) => d[SOURCE] === name)?.[EXPRESSION] ?? 0);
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

// --- Diverging colormap (imprint_div) for the expression track --------------
const hexToRgb = (hex) => {
  const h = hex.replace("#", "");
  return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];
};
const rgbToHex = ([r, g, b]) =>
  `#${[r, g, b].map((v) => Math.round(v).toString(16).padStart(2, "0")).join("")}`;
const lerpRgb = (a, b, f) => a.map((v, i) => v + (b[i] - v) * f);

// The color at v (0..1) along [position, hex] stops, blended linearly in sRGB.
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  return rgbToHex(lerpRgb(hexToRgb(c0), hexToRgb(c1), (x - p0) / (p1 - p0)));
};
const maxAbsExpression = Math.max(...expression.map(Math.abs));
const divergingColor = (value) => rampAt(t.divMarks, 0.5 + 0.5 * (value / maxAbsExpression)); // 0.5 = midpoint
const trackColors = expression.map(divergingColor);

const hexToRgba = (hex, alpha) => {
  const [r, g, b] = hexToRgb(hex);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
};

// --- Structural-variant ribbon plugin ---------------------------------------
// Chart.js has no native circos/chord type, but its plugin API exposes the
// live canvas plus the doughnut's computed arc geometry. Ribbons anchor to
// the inner edge of the expression track (dataset 1) and bow through the
// centre; ribbon end-width is proportional to link strength. Weak links get
// an opacity/stroke floor so they stay legible under denser overlaps, and
// links are layered strongest first. No external library, no community plugin: pure
// Chart.js extensibility (same technique used for chord-basic's ribbons,
// generalised here to a sparse link list plus a second concentric data
// track).
const linkValues = links.map(([, , value]) => value);
const lowValueThreshold = Math.min(...linkValues) + (Math.max(...linkValues) - Math.min(...linkValues)) * 0.25;
const circosRibbons = {
  id: "circosRibbons",
  afterDatasetsDraw(chart) {
    const segmentArcs = chart.getDatasetMeta(0).data;
    const trackArcs = chart.getDatasetMeta(1).data;
    if (!segmentArcs.length || !trackArcs.length) return;

    const { x: cx, y: cy } = segmentArcs[0].getProps(["x", "y"], true);
    const innerR = trackArcs[0].getProps(["innerRadius"], true).innerRadius;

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

    const pointAt = (angle, r) => [cx + r * Math.cos(angle), cy + r * Math.sin(angle)];

    const pairsByValue = [...links].sort((a, b) => b[2] - a[2]);

    const ctx = chart.ctx;
    ctx.save();
    ctx.lineJoin = "round";

    const drawRibbon = (i, j, { fillAlpha, strokeAlpha, lineWidth }) => {
      const [si0, si1] = slot[i][j];
      const [sj0, sj1] = slot[j][i];
      const [xi, yi] = pointAt(si0, innerR);
      const [xj, yj] = pointAt(sj0, innerR);

      ctx.beginPath();
      ctx.moveTo(xi, yi);
      ctx.arc(cx, cy, innerR, si0, si1);    // ride segment i's inner edge
      ctx.quadraticCurveTo(cx, cy, xj, yj); // bow through the centre to j
      ctx.arc(cx, cy, innerR, sj0, sj1);    // ride segment j's inner edge
      ctx.quadraticCurveTo(cx, cy, xi, yi); // bow back through the centre
      ctx.closePath();

      const dominant = Math.min(i, j);
      ctx.fillStyle = hexToRgba(segmentColors[dominant], fillAlpha);
      ctx.lineWidth = lineWidth;
      ctx.strokeStyle = hexToRgba(segmentColors[dominant], strokeAlpha);
      ctx.fill();
      ctx.stroke();
    };

    // Strongest first, weakest last; each weak link gets an opacity/stroke
    // floor so it does not disappear under denser overlaps.
    for (const [i, j, value] of pairsByValue) {
      const isFaint = value <= lowValueThreshold;
      drawRibbon(i, j, {
        fillAlpha: isFaint ? 0.65 : 0.5,
        strokeAlpha: isFaint ? 0.95 : 0.85,
        lineWidth: isFaint ? 2 : 1.5,
      });
    }
    ctx.restore();
  },
};

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart: two concentric doughnut rings (segments + expression track) ----
// plus the structural-variant ribbon plugin bowing through the centre.
new Chart(canvas, {
  type: "doughnut",
  data: {
    labels: chromNames,
    datasets: [
      {
        label: SOURCE,
        data: segmentSizes,
        backgroundColor: segmentColors,
        borderColor: t.pageBg,
        borderWidth: 3,
        radius: "100%",
        cutout: "80%",
      },
      {
        label: EXPRESSION,
        data: segmentSizes,
        backgroundColor: trackColors,
        borderColor: t.pageBg,
        borderWidth: 2,
        radius: "78%",
        cutout: "64%",
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 28 },
    plugins: {
      title: {
        display: true,
        text: "circos-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { top: 4, bottom: 18 },
      },
      legend: {
        position: "bottom",
        labels: {
          color: t.ink,
          font: { size: 16 },
          padding: 18,
          boxWidth: 16,
          boxHeight: 16,
          // Chromosome entries plus a key for the diverging expression track.
          generateLabels: (chart) => [
            ...Chart.overrides.doughnut.plugins.legend.labels.generateLabels(chart),
            ...[
              [`${EXPRESSION} < 0`, t.divMarks[0][1]],
              [`${EXPRESSION} > 0`, t.divMarks[t.divMarks.length - 1][1]],
            ].map(([text, color]) => ({
              text,
              fillStyle: color,
              strokeStyle: color,
              fontColor: t.ink,
              lineWidth: 0,
              hidden: false,
              datasetIndex: 1,
            })),
          ],
        },
        onClick: () => {},
      },
      tooltip: {
        callbacks: {
          label: (item) =>
            item.datasetIndex === 0
              ? `${item.label}: ${item.parsed} Mb`
              : `${item.label} expression: ${expression[item.dataIndex].toFixed(1)} log2FC`,
        },
      },
    },
  },
  plugins: [circosRibbons],
});
