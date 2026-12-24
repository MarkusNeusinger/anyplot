// anyplot.ai
// sequence-logo-basic: Sequence Logo for Motif Visualization
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const POSITION = "Position";  // role: position
const LETTER = "Base";  // role: letter
const FREQUENCY = "Frequency";  // role: frequency

// Data: replace this block with your own records, one object per row.
// A 10-position DNA binding motif (TATA-box-like core), conserved at
// positions 2-6, variable at the flanks, with a flat position 8.
const data = [
  [0.7, 0.1, 0.1, 0.1],
  [0.05, 0.05, 0.05, 0.85],
  [0.85, 0.05, 0.05, 0.05],
  [0.05, 0.05, 0.05, 0.85],
  [0.8, 0.05, 0.05, 0.1],
  [0.75, 0.08, 0.07, 0.1],
  [0.4, 0.15, 0.15, 0.3],
  [0.25, 0.25, 0.25, 0.25],
  [0.4, 0.2, 0.15, 0.25],
  [0.45, 0.25, 0.15, 0.15],
].flatMap((freqs, i) =>
  ["A", "C", "G", "T"].map((base, j) => ({ [POSITION]: i + 1, [LETTER]: base, [FREQUENCY]: freqs[j] })),
);

// Plot: reads only data and the constants above
const positions = [...new Set(data.map((d) => d[POSITION]))];
const alphabet = [...new Set(data.map((d) => d[LETTER]))];
const MAX_BITS = Math.log2(alphabet.length); // information ceiling for the alphabet
const MIN_DRAWN_BITS = 0.01; // stack heights below this are not drawn

// Shannon information content per position, then each letter's stack height
// (frequency * information content), sorted ascending so the most frequent
// letter lands on top of the stack.
const stacks = positions.map((pos) => {
  const rows = data.filter((d) => d[POSITION] === pos);
  const entropy = rows.reduce((sum, d) => (d[FREQUENCY] > 0 ? sum - d[FREQUENCY] * Math.log2(d[FREQUENCY]) : sum), 0);
  const infoContent = Math.max(0, MAX_BITS - entropy);
  return rows.map((d) => ({ letter: d[LETTER], height: d[FREQUENCY] * infoContent })).sort((a, b) => a.height - b.height);
});

// Standard DNA colors (A green / C blue / G orange / T red) on the closest
// Imprint hues (semantic exception), keyed by the alphabet's own order.
const DNA_COLOR = { A: t.palette[0], C: t.palette[2], G: t.palette[3], T: t.palette[4] };
const LETTER_COLOR = Object.fromEntries(alphabet.map((l, i) => [l, DNA_COLOR[l] ?? t.palette[i % t.palette.length]]));

// Each letter is a stacked-column segment whose data label is an HTML glyph
// scaled (CSS transform) from its measured ink box to the segment's box,
// so a letter's drawn height is its value in bits.
const INK_PX = 100;
const inkCtx = document.createElement("canvas").getContext("2d");
inkCtx.font = `700 ${INK_PX}px Arial, Helvetica, sans-serif`;

function glyphLabel() {
  const { letter, ink: fill } = this.point.options;
  const width = this.series.columnMetrics.width;
  // The column's own drawn box: Highcharts snaps each stacked segment to whole
  // pixels, so the glyph takes that height to meet its neighbours exactly.
  const height = this.point.shapeArgs.height;
  if (!letter || height < 1) return "";
  const ink = inkCtx.measureText(letter);
  const inkWidth = ink.actualBoundingBoxLeft + ink.actualBoundingBoxRight;
  const inkHeight = ink.actualBoundingBoxAscent + ink.actualBoundingBoxDescent;
  // The glyph's ink box is moved to the origin and stretched to width x height.
  const lineHeight = ink.fontBoundingBoxAscent + ink.fontBoundingBoxDescent;
  const shiftY = ink.fontBoundingBoxAscent - ink.actualBoundingBoxAscent;
  return (
    `<div style="position:relative;width:${width}px;height:${height}px;overflow:visible">` +
    `<div style="position:absolute;left:0;top:0;white-space:nowrap;color:${fill};` +
    `font:700 ${INK_PX}px/${lineHeight}px Arial,Helvetica,sans-serif;transform-origin:0 0;` +
    `transform:scale(${width / inkWidth},${height / inkHeight}) translate(${ink.actualBoundingBoxLeft}px,${-shiftY}px)">${letter}</div></div>`
  );
}

// One series per stack rank (lowest letter first); each point is one letter.
const series = Array.from({ length: Math.max(...stacks.map((s) => s.length)) }, (_, rank) => ({
  type: "column",
  name: `Rank ${rank + 1}`,
  data: stacks.map((stack, i) => {
    const { letter, height } = stack[rank] ?? { letter: null, height: 0 };
    return { x: i, y: height > MIN_DRAWN_BITS ? height : 0, letter, ink: LETTER_COLOR[letter] };
  }),
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "column",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  title: {
    text: "sequence-logo-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories: positions.map(String),
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: POSITION, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    min: 0,
    max: MAX_BITS,
    tickInterval: 0.5,
    reversedStacks: false,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: "Information content (bits)", style: { color: t.inkSoft, fontSize: "16px" } },
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false, enableMouseTracking: false },
    column: {
      stacking: "normal",
      groupPadding: 0.1,
      pointPadding: 0,
      borderWidth: 0,
      colorByPoint: false,
      color: "transparent",
      dataLabels: {
        enabled: true,
        useHTML: true,
        inside: true,
        crop: false,
        overflow: "allow",
        allowOverlap: true,
        padding: 0,
        distance: 0,
        verticalAlign: "top",
        style: { fontSize: "0px" },
        align: "center",
        formatter: glyphLabel,
      },
    },
  },
  series,
});
