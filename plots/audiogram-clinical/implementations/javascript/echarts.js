// anyplot.ai
// audiogram-clinical: Clinical Audiogram
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-15

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants — clinical conventions that hold for any audiogram
// Clinical convention: right=red, left=blue (semantic exception from canonical palette order)
const RED  = "#AE3030";  // Imprint matte red — right ear
const BLUE = "#4467A3";  // Imprint steel blue — left ear

// Standard audiometric range, dB HL (inverted axis: 0 at the top)
const DB_MIN = -10;
const DB_MAX = 120;

// Severity grading bands (WHO/ASHA, dB HL ranges)
const severityBands = [
  { name: "Normal (≤25 dB)",       yMin: DB_MIN, yMax: 25,     fill: "rgba(0,158,115,0.07)"   },
  { name: "Mild (26–40 dB)",        yMin: 25,     yMax: 40,     fill: "rgba(189,130,51,0.09)"  },
  { name: "Moderate (41–55 dB)",    yMin: 40,     yMax: 55,     fill: "rgba(221,204,119,0.12)" },
  { name: "Mod. Severe (56–70 dB)", yMin: 55,     yMax: 70,     fill: "rgba(196,117,253,0.09)" },
  { name: "Severe (71–90 dB)",      yMin: 70,     yMax: 90,     fill: "rgba(174,48,48,0.09)"   },
  { name: "Profound (>90 dB)",      yMin: 90,     yMax: DB_MAX, fill: "rgba(68,103,163,0.10)"  },
];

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
    axisLine: { lineStyle: { color: t.inkSoft } },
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
      name: RIGHT,
      type: "line",
      data: data.map((d) => d[RIGHT]),
      symbol: "circle",
      symbolSize: 16,
      lineStyle: { color: RED, width: 2.5 },
      itemStyle: { color: "transparent", borderColor: RED, borderWidth: 2.5 },
      markArea: {
        silent: true,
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
      name: LEFT,
      type: "line",
      data: data.map((d) => d[LEFT]),
      symbol: crossPath,
      symbolSize: 20,
      lineStyle: { color: BLUE, width: 2.5, type: "dashed" },
      itemStyle: { color: "transparent", borderColor: BLUE, borderWidth: 2.5 },
    },
  ],
});
