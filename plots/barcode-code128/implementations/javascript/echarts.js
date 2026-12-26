// anyplot.ai
// barcode-code128: Code 128 Barcode
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;

// Constants
// --- Code 128 Subset B pattern table -----------------------------------------
// Standard-compliant bar/space module widths for symbol values 0-102 (each sums
// to 11 modules). Used both for character data (value = ASCII code - 32) and for
// looking up the modulo-103 check symbol. Start-B and Stop are fixed patterns.
const PATTERNS = [
  [2,1,2,2,2,2], [2,2,2,1,2,2], [2,2,2,2,2,1], [1,2,1,2,2,3], [1,2,1,3,2,2],
  [1,3,1,2,2,2], [1,2,2,2,1,3], [1,2,2,3,1,2], [1,3,2,2,1,2], [2,2,1,2,1,3],
  [2,2,1,3,1,2], [2,3,1,2,1,2], [1,1,2,2,3,2], [1,2,2,1,3,2], [1,2,2,2,3,1],
  [1,1,3,2,2,2], [1,2,3,1,2,2], [1,2,3,2,2,1], [2,2,3,2,1,1], [2,2,1,1,3,2],
  [2,2,1,2,3,1], [2,1,3,2,1,2], [2,2,3,1,1,2], [3,1,2,1,3,1], [3,1,1,2,2,2],
  [3,2,1,1,2,2], [3,2,1,2,2,1], [3,1,2,2,1,2], [3,2,2,1,1,2], [3,2,2,2,1,1],
  [2,1,2,1,2,3], [2,1,2,3,2,1], [2,3,2,1,2,1], [1,1,1,3,2,3], [1,3,1,1,2,3],
  [1,3,1,3,2,1], [1,1,2,3,1,3], [1,3,2,1,1,3], [1,3,2,3,1,1], [2,1,1,3,1,3],
  [2,3,1,1,1,3], [2,3,1,3,1,1], [1,1,2,1,3,3], [1,1,2,3,3,1], [1,3,2,1,3,1],
  [1,1,3,1,2,3], [1,1,3,3,2,1], [1,3,3,1,2,1], [3,1,3,1,2,1], [2,1,1,3,3,1],
  [2,3,1,1,3,1], [2,1,3,1,1,3], [2,1,3,3,1,1], [2,1,3,1,3,1], [3,1,1,1,2,3],
  [3,1,1,3,2,1], [3,3,1,1,2,1], [3,1,2,1,1,3], [3,1,2,3,1,1], [3,3,2,1,1,1],
  [3,1,4,1,1,1], [2,2,1,4,1,1], [4,3,1,1,1,1], [1,1,1,2,2,4], [1,1,1,4,2,2],
  [1,2,1,1,2,4], [1,2,1,4,2,1], [1,4,1,1,2,2], [1,4,1,2,2,1], [1,1,2,2,1,4],
  [1,1,2,4,1,2], [1,2,2,1,1,4], [1,2,2,4,1,1], [1,4,2,1,1,2], [1,4,2,2,1,1],
  [2,4,1,2,1,1], [2,2,1,1,1,4], [4,1,3,1,1,1], [2,4,1,1,1,2], [1,3,4,1,1,1],
  [1,1,1,2,4,2], [1,2,1,1,4,2], [1,2,1,2,4,1], [1,1,4,2,1,2], [1,2,4,1,1,2],
  [1,2,4,2,1,1], [4,1,1,2,1,2], [4,2,1,1,1,2], [4,2,1,2,1,1], [2,1,2,1,4,1],
  [2,1,4,1,2,1], [4,1,2,1,2,1], [1,1,1,1,4,3], [1,1,1,3,4,1], [1,3,1,1,4,1],
  [1,1,4,1,1,3], [1,1,4,3,1,1], [4,1,1,1,1,3], [4,1,1,3,1,1], [1,1,3,1,4,1],
  [1,1,4,1,3,1], [3,1,1,1,4,1], [4,1,1,1,3,1],
];
const START_B = [2, 1, 1, 2, 1, 4];
const START_B_VALUE = 104;
const STOP = [2, 3, 3, 1, 1, 1, 2];
const QUIET_MODULES = 10; // >=10x per the Code 128 spec's minimum quiet-zone width

// Data: replace this block with your own text, for example a shipping label code
const content = "PKG-48213-RX";

// Plot: everything below derives from content and the constants above
// --- Encode: Start B + data symbols + check symbol (mod 103) + Stop ----------
const symbolPatterns = [START_B];
let checksum = START_B_VALUE;
for (let i = 0; i < content.length; i++) {
  const value = content.charCodeAt(i) - 32;
  symbolPatterns.push(PATTERNS[value]);
  checksum += value * (i + 1);
}
const checkValue = checksum % 103;
symbolPatterns.push(PATTERNS[checkValue]);
symbolPatterns.push(STOP);

// --- Flatten to a module-width sequence, keep only the drawn bar segments ----
const widths = symbolPatterns.flat();
const bars = [];
let isBar = true;
let pos = QUIET_MODULES;
for (const width of widths) {
  if (isBar) bars.push([pos, width]);
  pos += width;
  isBar = !isBar;
}
const totalModules = pos + QUIET_MODULES;

// --- Structural segments (Start B / data / check / Stop), for the bracket
// annotations below the human-readable text -----------------------------------
const symbolWidths = symbolPatterns.map((p) => p.reduce((a, b) => a + b, 0));
const dataWidths = symbolWidths.slice(1, 1 + content.length);
const startBEnd = QUIET_MODULES + symbolWidths[0];
const dataStart = startBEnd;
const dataEnd = dataStart + dataWidths.reduce((a, b) => a + b, 0);
const checkStart = dataEnd;
const checkEnd = checkStart + symbolWidths[1 + content.length];
const stopStart = checkEnd;
const stopEnd = stopStart + symbolWidths[2 + content.length];
const segments = [
  { label: "Start B", start: QUIET_MODULES, end: startBEnd },
  { label: `data (${content.length} chars)`, start: dataStart, end: dataEnd },
  { label: "check", start: checkStart, end: checkEnd },
  { label: "Stop", start: stopStart, end: stopEnd },
];

// --- Layout (1600x900 CSS mount -> 3200x1800 px) ------------------------------
const AREA_LEFT = 220;
const AREA_RIGHT = 220;
const BAR_TOP = 150;
const BAR_BOTTOM_GAP = 250; // grid "bottom" = distance from mount bottom to bar baseline
const barBaselineY = 900 - BAR_BOTTOM_GAP;
const pxPerModule = (1600 - AREA_LEFT - AREA_RIGHT) / totalModules;
const toPx = (moduleValue) => AREA_LEFT + moduleValue * pxPerModule;
// Light tile behind the symbol (bars, quiet zones, human-readable text): dark bars on a light ground in both themes
const TILE_BG = "#FAF8F1";
const BAR_INK = "#1A1A17";

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "barcode-code128 · javascript · echarts · anyplot.ai",
    subtext: `Code 128, Subset B of 3 switchable subsets (A/B/C)  ·  check digit ${checkValue} (mod 103)  ·  ${content.length} data characters`,
    left: "center",
    top: 34,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
    subtextStyle: { color: t.inkSoft, fontSize: 14 },
  },
  grid: {
    left: AREA_LEFT,
    right: AREA_RIGHT,
    top: BAR_TOP,
    bottom: BAR_BOTTOM_GAP,
  },
  xAxis: { type: "value", min: 0, max: totalModules, show: false },
  yAxis: { type: "value", min: 0, max: 1, show: false },
  graphic: [
    {
      type: "rect",
      shape: { x: toPx(0), y: BAR_TOP - 20, width: toPx(totalModules) - toPx(0), height: barBaselineY + 95 - (BAR_TOP - 20) },
      style: { fill: TILE_BG, stroke: t.grid, lineWidth: 1.5 },
      z: 1,
    },
    {
      type: "text",
      bounding: "raw",
      x: toPx(QUIET_MODULES / 2),
      y: BAR_TOP - 44,
      style: { text: "quiet zone", fill: t.inkSoft, fontSize: 13, fontStyle: "italic", textAlign: "center" },
      z: 40,
    },
    {
      type: "text",
      bounding: "raw",
      x: toPx(totalModules - QUIET_MODULES / 2),
      y: BAR_TOP - 44,
      style: { text: "quiet zone", fill: t.inkSoft, fontSize: 13, fontStyle: "italic", textAlign: "center" },
      z: 40,
    },
    {
      type: "text",
      bounding: "raw",
      x: 800,
      y: barBaselineY + 36,
      style: {
        text: content.split("").join(" "),
        fill: BAR_INK,
        fontSize: 30,
        fontWeight: "bold",
        fontFamily: "monospace",
        textAlign: "center",
      },
      z: 40,
    },
    // Per-segment bracket annotations: a tick-and-line bracket under each
    // structural group (Start B / data / check / Stop), labeled directly
    // below the bar range it covers.
    ...segments.flatMap(({ label, start, end }) => {
      const x1 = toPx(start);
      const x2 = toPx(end);
      const bracketY = barBaselineY + 140;
      const tickTop = bracketY - 10;
      return [
        {
          type: "line",
          shape: { x1, y1: bracketY, x2, y2: bracketY },
          style: { stroke: t.inkSoft, lineWidth: 1.5 },
          z: 35,
        },
        {
          type: "line",
          shape: { x1, y1: tickTop, x2: x1, y2: bracketY },
          style: { stroke: t.inkSoft, lineWidth: 1.5 },
          z: 35,
        },
        {
          type: "line",
          shape: { x1: x2, y1: tickTop, x2, y2: bracketY },
          style: { stroke: t.inkSoft, lineWidth: 1.5 },
          z: 35,
        },
        {
          type: "text",
          bounding: "raw",
          x: (x1 + x2) / 2,
          y: bracketY + 10,
          style: { text: label, fill: t.inkSoft, fontSize: 14, textAlign: "center" },
          z: 35,
        },
      ];
    }),
  ],
  series: [
    {
      type: "custom",
      clip: true,
      renderItem: (params, api) => {
        const start = api.value(0);
        const width = api.value(1);
        const topLeft = api.coord([start, 1]);
        const bottomRight = api.coord([start + width, 0]);
        return {
          type: "rect",
          shape: {
            x: topLeft[0],
            y: topLeft[1],
            width: bottomRight[0] - topLeft[0],
            height: bottomRight[1] - topLeft[1],
          },
          style: { fill: BAR_INK },
        };
      },
      data: bars,
    },
  ],
});
