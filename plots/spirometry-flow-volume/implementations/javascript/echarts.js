// anyplot.ai
// spirometry-flow-volume: Spirometry Flow-Volume Loop
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const theme = window.ANYPLOT_THEME;

// Imprint palette + theme-adaptive chrome
const BRAND = t.palette[0]; // #009E73 — measured loop (first series)
const MUTED = theme === "dark" ? "#A8A79F" : "#6B6A63"; // predicted reference (muted anchor)

// Constants
const FEV1_SECONDS = 1; // FEV1 is the volume exhaled in the first second

// Columns: set these to your data's column names
const VOLUME = "Volume (L)"; // role: volume
const FLOW_EXP = "Expiratory flow (L/s)"; // role: flow_expiratory
const FLOW_INSP = "Inspiratory flow (L/s)"; // role: flow_inspiratory
const VOLUME_PRED = "Predicted volume (L)"; // role: volume_predicted
const FLOW_PRED_EXP = "Predicted expiratory flow (L/s)"; // role: flow_predicted_expiratory
const FLOW_PRED_INSP = "Predicted inspiratory flow (L/s)"; // role: flow_predicted_inspiratory

// Data: replace this block with your own records, one object per row
// Pulmonary function test, healthy adult. The expiratory limb rises sharply to
// Peak Expiratory Flow (PEF) then declines; the inspiratory limb is a
// symmetric U below the zero-flow line. A tiny fixed-seed LCG adds
// breath-to-breath jitter so the measured trace reads as real data.
const data = (() => {
  let seed = 20260617;
  const rand = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff - 0.5;
  };
  const N = 140;
  const xPef = 0.5; // exhaled volume (L) at which PEF occurs
  const expFlow = (x, fvc, pef) =>
    x <= xPef
      ? pef * Math.sin((Math.PI / 2) * (x / xPef))
      : pef * Math.pow(Math.max((fvc - x) / (fvc - xPef), 0), 1.15);
  const inspFlow = (x, fvc, pif) => -pif * Math.sin(Math.PI * (x / fvc));
  const fvc = 4.8, pef = 9.6, pif = 5.4; // measured
  const fvcP = 5.1, pefP = 10.2, pifP = 5.9; // predicted normal, slightly larger
  const rows = [];
  for (let i = 0; i <= N; i++) {
    const x = (fvc * i) / N;
    const xp = (fvcP * i) / N;
    rows.push({
      [VOLUME]: x,
      [FLOW_EXP]: expFlow(x, fvc, pef) + rand() * 0.18,
      [FLOW_INSP]: inspFlow(x, fvc, pif) + rand() * 0.15,
      [VOLUME_PRED]: xp,
      [FLOW_PRED_EXP]: expFlow(xp, fvcP, pefP),
      [FLOW_PRED_INSP]: inspFlow(xp, fvcP, pifP),
    });
  }
  return rows;
})();

// Plot: reads only data and the constants above
// Closed loops: expiratory limb 0 → FVC, then inspiratory limb FVC → 0
const loop = (volCol, expCol, inspCol) => [
  ...data.map((d) => [d[volCol], d[expCol]]),
  ...data.map((d) => [d[volCol], d[inspCol]]).reverse(),
];
const measured = loop(VOLUME, FLOW_EXP, FLOW_INSP);
const predicted = loop(VOLUME_PRED, FLOW_PRED_EXP, FLOW_PRED_INSP);

// Clinical values computed from the measured loop
const fvc = Math.max(...data.map((d) => d[VOLUME]));
const peak = data.reduce((best, d) => (d[FLOW_EXP] > best[FLOW_EXP] ? d : best));
const pef = peak[FLOW_EXP];
// FEV1: integrate time (dV / flow) along the expiratory limb until 1 s has passed.
// The flow is floored at 0.5 L/s so the start of the rise (flow ≈ 0) stays finite.
let elapsed = 0;
let fev1 = fvc;
for (let i = 1; i < data.length; i++) {
  const dv = data[i][VOLUME] - data[i - 1][VOLUME];
  const flow = Math.max((data[i][FLOW_EXP] + data[i - 1][FLOW_EXP]) / 2, 0.5);
  const dt = dv / flow;
  if (elapsed + dt >= FEV1_SECONDS) {
    fev1 = data[i - 1][VOLUME] + dv * ((FEV1_SECONDS - elapsed) / dt);
    break;
  }
  elapsed += dt;
}

// Axis limits from the data, with a little room around the loops
const allX = [...measured, ...predicted].map((p) => p[0]);
const allY = [...measured, ...predicted].map((p) => p[1]);
// (snapped outward to whole ticks so the axis ends on a round label)
const Y_STEP = 2;
const xMax = Math.ceil(Math.max(...allX) * 1.03);
const yMax = Math.ceil((Math.max(...allY) * 1.1) / Y_STEP) * Y_STEP;
const yMin = Math.floor((Math.min(...allY) * 1.1) / Y_STEP) * Y_STEP;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  color: t.palette,
  title: {
    text: "spirometry-flow-volume · javascript · echarts · anyplot.ai",
    left: "center",
    top: 16,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 600 },
  },
  legend: {
    data: ["Measured", "Predicted normal"],
    top: 52,
    left: "center",
    textStyle: { color: t.inkSoft, fontSize: 16 },
    itemWidth: 34,
    itemGap: 28,
  },
  grid: { left: 92, right: 64, top: 104, bottom: 78 },
  xAxis: {
    type: "value",
    name: VOLUME,
    nameLocation: "center",
    nameGap: 42,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    min: 0,
    max: xMax,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    name: "Flow (L/s)",
    nameLocation: "center",
    nameGap: 56,
    nameTextStyle: { color: t.ink, fontSize: 18 },
    min: yMin,
    max: yMax,
    interval: Y_STEP,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    {
      name: "Measured",
      type: "line",
      data: measured,
      showSymbol: false,
      smooth: 0.2,
      itemStyle: { color: BRAND },
      lineStyle: { color: BRAND, width: 3.5 },
      // Zero-flow divider between expiratory (up) and inspiratory (down) limbs
      markLine: {
        silent: true,
        symbol: "none",
        lineStyle: { color: t.inkSoft, type: "solid", width: 1, opacity: 0.45 },
        label: { show: false },
        data: [{ yAxis: 0 }],
      },
      // Peak Expiratory Flow marker on the highest measured point
      markPoint: {
        symbol: "circle",
        symbolSize: 13,
        data: [{ coord: [peak[VOLUME], pef], name: "PEF" }],
        itemStyle: { color: BRAND, borderColor: t.pageBg, borderWidth: 2 },
        label: {
          formatter: "PEF",
          color: t.ink,
          fontSize: 14,
          fontWeight: 600,
          position: "bottom",
          distance: 22,
        },
      },
    },
    {
      name: "Predicted normal",
      type: "line",
      data: predicted,
      showSymbol: false,
      smooth: 0.2,
      itemStyle: { color: MUTED },
      lineStyle: { color: MUTED, width: 2.5, type: "dashed" },
    },
  ],
  // Clinical values callout (text box, per spec)
  graphic: {
    type: "text",
    right: 70,
    top: 128,
    style: {
      text: `FVC   = ${fvc.toFixed(2)} L\nFEV1  = ${fev1.toFixed(2)} L\nFEV1/FVC = ${(fev1 / fvc).toFixed(2)}\nPEF   = ${pef.toFixed(1)} L/s`,
      fill: t.ink,
      font: "500 16px sans-serif",
      lineHeight: 25,
      backgroundColor: t.elevatedBg,
      borderColor: t.grid,
      borderWidth: 1,
      borderRadius: 8,
      padding: [14, 18],
    },
  },
});
