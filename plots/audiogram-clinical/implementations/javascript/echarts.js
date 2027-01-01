// anyplot.ai
// audiogram-clinical: Clinical Audiogram
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-01

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants — clinical conventions that hold for any audiogram
// Clinical convention: right=red, left=blue (semantic exception from canonical palette order)
const RED  = "#AE3030";  // Imprint matte red — right ear
const BLUE = "#4467A3";  // Imprint steel blue — left ear

// Standard audiometric range, dB HL (inverted axis: 0 at the top)
const DB_MIN = -10;
const DB_MAX = 120;

// Severity grading bands (WHO/ASHA, dB HL ranges): opaque tints stepping from
// Imprint green through ochre to red as the loss deepens (light / dark page)
const BAND_TINTS = {
  light: ["#D4EADE", "#E1E6D5", "#ECDFCA", "#E9D2BF", "#E5C4B7", "#E0B4AF"],
  dark:  ["#162B23", "#272B1D", "#33291A", "#3F2A1C", "#48261E", "#562221"],
}[window.ANYPLOT_THEME === "dark" ? "dark" : "light"];
const severityBands = [
  { name: "Normal (≤25 dB)",       yMin: DB_MIN, yMax: 25     },
  { name: "Mild (26–40 dB)",        yMin: 25,     yMax: 40     },
  { name: "Moderate (41–55 dB)",    yMin: 40,     yMax: 55     },
  { name: "Mod. Severe (56–70 dB)", yMin: 55,     yMax: 70     },
  { name: "Severe (71–90 dB)",      yMin: 70,     yMax: 90     },
  { name: "Profound (>90 dB)",      yMin: 90,     yMax: DB_MAX },
].map((b, i) => ({ ...b, fill: BAND_TINTS[i] }));

// Ear traces: line and symbol stroke width, px
const TRACE_WIDTH = 3.5;

// X-cross symbol: two diagonal strokes — faithful to clinical audiogram convention
const crossPath = "path://M-8,-8 L8,8 M8,-8 L-8,8";

// Columns: set these to your data's column names
const FREQ = "Frequency (Hz)";  // role: frequency
const RIGHT = "Right Ear (O)";  // role: threshold_right
const LEFT = "Left Ear (X)";  // role: threshold_left

// Data: noise-induced high-frequency sensorineural notch (classic 4 kHz dip), thresholds in dB HL
const data = [
  { [FREQ]: "125", [RIGHT]: 15, [LEFT]: 10 },
  { [FREQ]: "250", [RIGHT]: 15, [LEFT]: 15 },
  { [FREQ]: "500", [RIGHT]: 20, [LEFT]: 25 },
  { [FREQ]: "1k",  [RIGHT]: 25, [LEFT]: 30 },
  { [FREQ]: "2k",  [RIGHT]: 35, [LEFT]: 45 },
  { [FREQ]: "4k",  [RIGHT]: 60, [LEFT]: 65 },
  { [FREQ]: "8k",  [RIGHT]: 50, [LEFT]: 55 },
];

// Plot: reads only data and the constants above
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: "audiogram-clinical · javascript · echarts · anyplot.ai",
    left: "center",
    top: 28,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
  },

  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink },
    formatter: (p) => `${p.seriesName}<br/>${p.name} Hz: ${p.value} dB HL`,
  },

  legend: {
    data: [RIGHT, LEFT],
    bottom: 32,
    itemGap: 40,
    textStyle: { color: t.ink, fontSize: 16 },
  },

  grid: {
    left: 100,
    right: 50,
    top: 100,
    bottom: 140,
  },

  xAxis: {
    type: "category",
    data: data.map((d) => d[FREQ]),
    name: FREQ,
    nameLocation: "middle",
    nameGap: 52,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { show: false },
  },

  yAxis: {
    type: "value",
    inverse: true,
    min: DB_MIN,
    max: DB_MAX,
    interval: 10,
    name: "Hearing Level (dB HL)",
    nameLocation: "middle",
    nameGap: 68,
    nameRotate: 90,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: "{value}" },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },

  series: [
    {
      // Carrier of the bands and the seven frequency lines; drawn under the
      // grid, kept out of the legend so hiding an ear leaves both in place
      name: "Severity bands",
      type: "line",
      data: [],
      silent: true,
      markLine: {
        silent: true,
        z: -1,
        symbol: "none",
        label: { show: false },
        lineStyle: { color: t.grid, width: 1, type: "solid" },
        data: data.map((d) => ({ xAxis: d[FREQ] })),
      },
      markArea: {
        silent: true,
        z: -2,
        itemStyle: { borderWidth: 0 },
        data: severityBands.map(b => [
          {
            yAxis: b.yMin,
            itemStyle: { color: b.fill },
            label: {
              show: true,
              position: "insideTopLeft",
              color: t.inkSoft,
              fontSize: 12,
              formatter: b.name,
            },
          },
          { yAxis: b.yMax },
        ]),
      },
    },
    {
      name: RIGHT,
      type: "line",
      data: data.map((d) => d[RIGHT]),
      symbol: "circle",
      symbolSize: 16,
      lineStyle: { color: RED, width: TRACE_WIDTH },
      itemStyle: { color: "transparent", borderColor: RED, borderWidth: TRACE_WIDTH },
    },
    {
      name: LEFT,
      type: "line",
      data: data.map((d) => d[LEFT]),
      symbol: crossPath,
      symbolSize: 20,
      lineStyle: { color: BLUE, width: TRACE_WIDTH, type: "dashed" },
      itemStyle: { color: "transparent", borderColor: BLUE, borderWidth: TRACE_WIDTH },
    },
  ],
});
