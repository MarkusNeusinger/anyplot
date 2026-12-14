// anyplot.ai
// sequence-logo-basic: Sequence Logo for Motif Visualization
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const POSITION = "Position"; // role: position
const LETTER = "Letter"; // role: letter
const FREQUENCY = "Frequency"; // role: frequency

// Data: 12-position DNA motif, degenerate flanks around a conserved CACGTG (E-box) core
const data = [
  { [POSITION]: 1, [LETTER]: "A", [FREQUENCY]: 0.28 },
  { [POSITION]: 1, [LETTER]: "C", [FREQUENCY]: 0.24 },
  { [POSITION]: 1, [LETTER]: "G", [FREQUENCY]: 0.22 },
  { [POSITION]: 1, [LETTER]: "T", [FREQUENCY]: 0.26 },
  { [POSITION]: 2, [LETTER]: "A", [FREQUENCY]: 0.32 },
  { [POSITION]: 2, [LETTER]: "C", [FREQUENCY]: 0.2 },
  { [POSITION]: 2, [LETTER]: "G", [FREQUENCY]: 0.18 },
  { [POSITION]: 2, [LETTER]: "T", [FREQUENCY]: 0.3 },
  { [POSITION]: 3, [LETTER]: "A", [FREQUENCY]: 0.15 },
  { [POSITION]: 3, [LETTER]: "C", [FREQUENCY]: 0.55 },
  { [POSITION]: 3, [LETTER]: "G", [FREQUENCY]: 0.1 },
  { [POSITION]: 3, [LETTER]: "T", [FREQUENCY]: 0.2 },
  { [POSITION]: 4, [LETTER]: "A", [FREQUENCY]: 0.05 },
  { [POSITION]: 4, [LETTER]: "C", [FREQUENCY]: 0.85 },
  { [POSITION]: 4, [LETTER]: "G", [FREQUENCY]: 0.05 },
  { [POSITION]: 4, [LETTER]: "T", [FREQUENCY]: 0.05 },
  { [POSITION]: 5, [LETTER]: "A", [FREQUENCY]: 0.8 },
  { [POSITION]: 5, [LETTER]: "C", [FREQUENCY]: 0.07 },
  { [POSITION]: 5, [LETTER]: "G", [FREQUENCY]: 0.07 },
  { [POSITION]: 5, [LETTER]: "T", [FREQUENCY]: 0.06 },
  { [POSITION]: 6, [LETTER]: "A", [FREQUENCY]: 0.04 },
  { [POSITION]: 6, [LETTER]: "C", [FREQUENCY]: 0.88 },
  { [POSITION]: 6, [LETTER]: "G", [FREQUENCY]: 0.04 },
  { [POSITION]: 6, [LETTER]: "T", [FREQUENCY]: 0.04 },
  { [POSITION]: 7, [LETTER]: "A", [FREQUENCY]: 0.05 },
  { [POSITION]: 7, [LETTER]: "C", [FREQUENCY]: 0.05 },
  { [POSITION]: 7, [LETTER]: "G", [FREQUENCY]: 0.85 },
  { [POSITION]: 7, [LETTER]: "T", [FREQUENCY]: 0.05 },
  { [POSITION]: 8, [LETTER]: "A", [FREQUENCY]: 0.06 },
  { [POSITION]: 8, [LETTER]: "C", [FREQUENCY]: 0.06 },
  { [POSITION]: 8, [LETTER]: "G", [FREQUENCY]: 0.06 },
  { [POSITION]: 8, [LETTER]: "T", [FREQUENCY]: 0.82 },
  { [POSITION]: 9, [LETTER]: "A", [FREQUENCY]: 0.04 },
  { [POSITION]: 9, [LETTER]: "C", [FREQUENCY]: 0.05 },
  { [POSITION]: 9, [LETTER]: "G", [FREQUENCY]: 0.87 },
  { [POSITION]: 9, [LETTER]: "T", [FREQUENCY]: 0.04 },
  { [POSITION]: 10, [LETTER]: "A", [FREQUENCY]: 0.2 },
  { [POSITION]: 10, [LETTER]: "C", [FREQUENCY]: 0.3 },
  { [POSITION]: 10, [LETTER]: "G", [FREQUENCY]: 0.25 },
  { [POSITION]: 10, [LETTER]: "T", [FREQUENCY]: 0.25 },
  { [POSITION]: 11, [LETTER]: "A", [FREQUENCY]: 0.3 },
  { [POSITION]: 11, [LETTER]: "C", [FREQUENCY]: 0.22 },
  { [POSITION]: 11, [LETTER]: "G", [FREQUENCY]: 0.2 },
  { [POSITION]: 11, [LETTER]: "T", [FREQUENCY]: 0.28 },
  { [POSITION]: 12, [LETTER]: "A", [FREQUENCY]: 0.27 },
  { [POSITION]: 12, [LETTER]: "C", [FREQUENCY]: 0.25 },
  { [POSITION]: 12, [LETTER]: "G", [FREQUENCY]: 0.23 },
  { [POSITION]: 12, [LETTER]: "T", [FREQUENCY]: 0.25 },
];

// Plot: reads only data and the constants above
// DNA colors — semantic exception: standard A/C/G/T convention mapped onto Imprint
const LETTER_COLOR = {
  A: t.palette[0],
  C: t.palette[2],
  G: t.palette[3],
  T: t.palette[4],
};

// Approximate Helvetica/Arial-Bold uppercase glyph metrics (AFM widths, cap height)
// as a fraction of font size — used to stretch each glyph to fill its cell exactly.
const GLYPH_WIDTH_RATIO = { A: 0.722, C: 0.722, G: 0.778, T: 0.611 };
const CAP_HEIGHT_RATIO = 0.718;
// textVerticalAlign 'middle' centers the font's em box, which sits above the
// cap-height midpoint; measured on the flat-topped T, the capital rides this
// fraction of the font size high, so the anchor is moved down by it.
const CAP_CENTER_OFFSET = 0.059;
const REFERENCE_FONT_SIZE = 100;

// Below this rendered height, four stacked glyphs smear into an illegible
// band — draw a thin color-coded sliver instead so the stack stays honest.
const MIN_LETTER_HEIGHT = 8;
// Below this, the letter is still drawn but gets an ink-color stroke: the
// muted ochre/matte-red hues fall under the WCAG contrast floor and need the
// extra edge right where the small scale already strains legibility.
const MIN_STROKE_HEIGHT = 24;

// Per position: Shannon-entropy information content (bits), letters stacked
// bottom-to-top in ascending frequency order (so the most frequent letter is on top).
const positions = [...new Set(data.map((d) => d[POSITION]))];
const alphabetSize = new Set(data.map((d) => d[LETTER])).size;
const MAX_BITS = Math.log2(alphabetSize); // DNA: 2 bits
const stackData = [];
positions.forEach((pos, posIdx) => {
  const rows = data
    .filter((d) => d[POSITION] === pos)
    .sort((a, b) => a[FREQUENCY] - b[FREQUENCY]);
  const entropy = rows.reduce(
    (sum, d) => (d[FREQUENCY] > 0 ? sum - d[FREQUENCY] * Math.log2(d[FREQUENCY]) : sum),
    0,
  );
  const infoContent = MAX_BITS - entropy;
  let cumulative = 0;
  rows.forEach((d) => {
    const freq = d[FREQUENCY];
    const y0 = cumulative;
    const y1 = cumulative + infoContent * freq;
    cumulative = y1;
    stackData.push([posIdx, y0, y1, d[LETTER], freq]);
  });
});

// --- Custom render: stretch each letter glyph to fill its stack cell ------------
function renderItem(params, api) {
  const posIdx = api.value(0);
  const y0 = api.value(1);
  const y1 = api.value(2);
  const letter = api.value(3);

  const bottomLeft = api.coord([posIdx, y0]);
  const topLeft = api.coord([posIdx, y1]);
  const bandWidth = api.size([1, 0])[0];

  const targetHeight = bottomLeft[1] - topLeft[1];
  const targetWidth = bandWidth * 0.82;
  if (targetHeight < 0.5 || targetWidth < 1) {
    return { type: "text", style: { text: "" } };
  }

  const centerX = bottomLeft[0];
  const centerY = (bottomLeft[1] + topLeft[1]) / 2;

  // Near-zero-information positions: four glyphs this small would overlap
  // into a muddy smear, so show a plain color-coded sliver instead.
  if (targetHeight < MIN_LETTER_HEIGHT) {
    return {
      type: "rect",
      shape: {
        x: centerX - targetWidth / 2,
        y: topLeft[1],
        width: targetWidth,
        height: targetHeight,
      },
      style: { fill: LETTER_COLOR[letter] },
    };
  }

  const scaleX =
    targetWidth / (REFERENCE_FONT_SIZE * GLYPH_WIDTH_RATIO[letter]);
  const scaleY = targetHeight / (REFERENCE_FONT_SIZE * CAP_HEIGHT_RATIO);
  // Stroke width is drawn in the pre-transform coordinate space, so
  // compensate for the scaleY shrink to keep the rendered edge ~1px.
  const needsStroke = targetHeight < MIN_STROKE_HEIGHT;
  const strokeWidth = needsStroke ? 1 / scaleY : 0;

  return {
    type: "text",
    x: centerX,
    y: centerY + CAP_CENTER_OFFSET * REFERENCE_FONT_SIZE * scaleY,
    scaleX: scaleX,
    scaleY: scaleY,
    style: {
      text: letter,
      fontSize: REFERENCE_FONT_SIZE,
      fontWeight: "bold",
      fontFamily: "Arial, Helvetica, sans-serif",
      fill: LETTER_COLOR[letter],
      stroke: needsStroke ? t.ink : "none",
      lineWidth: strokeWidth,
      textAlign: "center",
      textVerticalAlign: "middle",
    },
  };
}

// --- Init ---------------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option ---------------------------------------------------------------------
chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "sequence-logo-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink },
    formatter: (params) => {
      const [posIdx, , , letter, freq] = params.value;
      return `${POSITION} ${positions[posIdx]}<br/>${letter}: ${Math.round(freq * 100)}%`;
    },
  },
  grid: { left: 100, right: 60, top: 110, bottom: 100, containLabel: true },
  xAxis: {
    type: "category",
    data: positions.map(String),
    name: POSITION,
    nameLocation: "middle",
    nameGap: 40,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },
  yAxis: {
    type: "value",
    min: 0,
    max: MAX_BITS,
    name: "Information content (bits)",
    nameLocation: "middle",
    nameGap: 55,
    nameRotate: 90,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      type: "custom",
      coordinateSystem: "cartesian2d",
      renderItem: renderItem,
      clip: true,
      data: stackData,
    },
  ],
});
