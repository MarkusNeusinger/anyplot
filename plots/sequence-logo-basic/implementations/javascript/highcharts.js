// anyplot.ai
// sequence-logo-basic: Sequence Logo for Motif Visualization
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26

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
const LETTER_COLOR = { A: t.palette[0], C: t.palette[2], G: t.palette[3], T: t.palette[4] };

// Letters are drawn as SVG glyphs scaled to fill their box (translate + scale),
// so a letter's drawn height is its value in bits.
let glyphs = [];
const INK_PX = 100;
const inkCtx = document.createElement("canvas").getContext("2d");
inkCtx.font = `700 ${INK_PX}px Arial, Helvetica, sans-serif`;

function drawLetters(chart) {
  glyphs.forEach((el) => el.destroy());
  glyphs = [];

  const xAxis = chart.xAxis[0];
  const yAxis = chart.yAxis[0];
  const letterWidth = (xAxis.toPixels(1) - xAxis.toPixels(0)) * 0.8;

  stacks.forEach((stack, i) => {
    const boxLeft = xAxis.toPixels(i) - letterWidth / 2;
    let bottomBits = 0;

    stack.forEach(({ letter, height }) => {
      if (height > MIN_DRAWN_BITS) {
        const yTop = yAxis.toPixels(bottomBits + height);
        const boxHeight = yAxis.toPixels(bottomBits) - yTop;

        const glyph = chart.renderer
          .text(letter, 0, 0)
          .attr({ x: 0, y: 0, fill: LETTER_COLOR[letter] })
          .css({ fontFamily: "Arial, Helvetica, sans-serif", fontWeight: "700", fontSize: `${INK_PX}px` })
          .add();

        // Scale by the glyph's ink extent (not the padded text box), so the
        // drawn letter spans exactly its allocated height.
        const ink = inkCtx.measureText(letter);
        const inkWidth = ink.actualBoundingBoxLeft + ink.actualBoundingBoxRight;
        const inkHeight = ink.actualBoundingBoxAscent + ink.actualBoundingBoxDescent;
        const scaleX = letterWidth / inkWidth;
        const scaleY = boxHeight / inkHeight;
        glyph.attr({
          translateX: boxLeft + scaleX * ink.actualBoundingBoxLeft,
          translateY: yTop + scaleY * ink.actualBoundingBoxAscent,
          scaleX,
          scaleY,
        });
        glyphs.push(glyph);
      }
      bottomBits += height;
    });
  });
}

Highcharts.chart("container", {
  chart: {
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: { render() { drawLetters(this); } },
  },
  credits: { enabled: false },
  title: {
    text: "sequence-logo-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories: positions.map(String),
    min: 0,
    max: positions.length - 1,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: POSITION, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    min: 0,
    max: MAX_BITS,
    tickInterval: 0.5,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: "Information content (bits)", style: { color: t.inkSoft, fontSize: "16px" } },
  },
  legend: { enabled: false },
  plotOptions: { series: { animation: false } },
  // Invisible series: gives Highcharts real data extremes so it reserves
  // proper margins for the axis titles/labels (letters are drawn separately).
  series: [
    {
      type: "scatter",
      data: positions.map((_, i) => [i, 0]),
      marker: { enabled: false },
      lineWidth: 0,
      enableMouseTracking: false,
      showInLegend: false,
    },
  ],
});
