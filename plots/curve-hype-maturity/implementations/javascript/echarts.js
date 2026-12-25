// anyplot.ai
// curve-hype-maturity: Technology Hype Curve with Maturity Phases
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-25
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";

// Imprint marks ramp sampled at a position in [0, 1]
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Constants
// The hype curve: a narrow bell for the peak on top of a slow logistic rise to the plateau
const hype = (x) => 0.08 + 0.85 * Math.exp(-(((x - 0.2) / 0.075) ** 2)) + 0.5 / (1 + Math.exp(-(x - 0.62) / 0.07));
const PHASES = ["Trigger", "Peak", "Trough", "Recovery", "Plateau"];
const PHASE_LIMITS = [0.11, 0.28, 0.48, 0.78];
const CLASSES = ["Under 2 years", "2 to 5 years", "5 to 10 years", "Over 10 years"];
const SYMBOLS = ["circle", "rect", "triangle", "diamond"];

// Columns: set these to your data's column names
const TECHNOLOGY = "Technology"; // role: technology
const POSITION = "Position along the curve"; // role: position
const YEARS_TO_PLATEAU = "Years to plateau"; // role: years_to_plateau

// Data: replace this block with your own records, one object per row
const data = [
  { [TECHNOLOGY]: "Underground cargo tunnels", [POSITION]: 0.04, [YEARS_TO_PLATEAU]: "Over 10 years" },
  { [TECHNOLOGY]: "Quantum route optimization", [POSITION]: 0.08, [YEARS_TO_PLATEAU]: "Over 10 years" },
  { [TECHNOLOGY]: "Drone parcel delivery", [POSITION]: 0.15, [YEARS_TO_PLATEAU]: "5 to 10 years" },
  { [TECHNOLOGY]: "Autonomous long-haul trucks", [POSITION]: 0.2, [YEARS_TO_PLATEAU]: "Over 10 years" },
  { [TECHNOLOGY]: "Blockchain bills of lading", [POSITION]: 0.245, [YEARS_TO_PLATEAU]: "5 to 10 years" },
  { [TECHNOLOGY]: "Truck platooning", [POSITION]: 0.305, [YEARS_TO_PLATEAU]: "5 to 10 years" },
  { [TECHNOLOGY]: "Sidewalk delivery robots", [POSITION]: 0.38, [YEARS_TO_PLATEAU]: "2 to 5 years" },
  { [TECHNOLOGY]: "Hydrogen fuel-cell trucks", [POSITION]: 0.43, [YEARS_TO_PLATEAU]: "Over 10 years" },
  { [TECHNOLOGY]: "Digital freight matching", [POSITION]: 0.54, [YEARS_TO_PLATEAU]: "2 to 5 years" },
  { [TECHNOLOGY]: "Predictive fleet maintenance", [POSITION]: 0.61, [YEARS_TO_PLATEAU]: "Under 2 years" },
  { [TECHNOLOGY]: "Electric delivery vans", [POSITION]: 0.69, [YEARS_TO_PLATEAU]: "2 to 5 years" },
  { [TECHNOLOGY]: "RFID pallet tracking", [POSITION]: 0.83, [YEARS_TO_PLATEAU]: "Under 2 years" },
  { [TECHNOLOGY]: "Warehouse picking robots", [POSITION]: 0.89, [YEARS_TO_PLATEAU]: "Under 2 years" },
  { [TECHNOLOGY]: "GPS fleet telematics", [POSITION]: 0.95, [YEARS_TO_PLATEAU]: "Under 2 years" },
];

// Plot: reads only data and the constants above
const curvePoints = Array.from({ length: 401 }, (_, k) => [k / 400, hype(k / 400)]);
const yTop = Math.max(...curvePoints.map(([, y]) => y)) * 1.12;
const bounds = [0, ...PHASE_LIMITS, 1];
const phaseMids = PHASES.map((_, i) => (bounds[i] + bounds[i + 1]) / 2);
const slope = (x) => (hype(x + 0.002) - hype(x - 0.002)) / 0.004;

// Label side from the curve's shape: beside a rise or a fall (left where a label fits
// before it, else right), above a crest; elsewhere neighbours alternate above and below
const rows = data
  .filter((d) => d[POSITION] != null)
  .sort((a, b) => a[POSITION] - b[POSITION])
  .reduce((placed, d) => {
    const x = d[POSITION];
    const s = slope(x);
    const prev = placed.length ? placed[placed.length - 1].side : "top";
    let side;
    if (x < 0.06) side = "start";
    else if (s > 0.8) side = x > 0.12 ? "left" : "right";
    else if (s < -0.8) side = "right";
    else if (hype(x - 0.03) + hype(x + 0.03) - 2 * hype(x) < -0.02) side = "top";
    else side = prev === "bottom" ? "top" : "bottom";
    return [...placed, { ...d, side }];
  }, []);

const sideStyle = {
  left: { position: "left", distance: 10, align: "right", offset: [0, -10] },
  right: { position: "right", distance: 10, align: "left", offset: [0, 8] },
  top: { position: "top", distance: 10, align: "center" },
  bottom: { position: "bottom", distance: 10, align: "center" },
  // first name sits under its marker, starting right of the vertical axis
  start: { position: "bottom", distance: 10, align: "left", offset: [-40, 0] },
};

const classSeries = CLASSES.map((cls, i) => ({
  type: "scatter",
  name: cls,
  symbol: SYMBOLS[i],
  symbolSize: i === 2 ? 30 : 24,
  z: 5,
  itemStyle: { color: rampAt(t.seqMarks, i / (CLASSES.length - 1)), opacity: 1, borderColor: t.pageBg, borderWidth: 2 },
  label: { show: true, color: t.ink, fontSize: 15, opacity: 1, formatter: (p) => p.data.name },
  labelLine: { show: false },
  data: rows
    .filter((d) => d[YEARS_TO_PLATEAU] === cls)
    .map((d) => ({ name: d[TECHNOLOGY], value: [d[POSITION], hype(d[POSITION])], label: sideStyle[d.side] })),
}));

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  textStyle: { color: t.inkSoft },
  title: {
    text: "Hype Curve of Freight Technologies · curve-hype-maturity · javascript · echarts · anyplot.ai",
    left: "center",
    top: 22,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 500 },
  },
  legend: {
    data: CLASSES,
    top: 86,
    right: 70,
    orient: "vertical",
    itemWidth: 20,
    itemHeight: 20,
    itemGap: 14,
    textStyle: { color: t.ink, fontSize: 15 },
  },
  graphic: [
    { type: "text", right: 70, top: 66, style: { text: YEARS_TO_PLATEAU, fill: t.ink, fontSize: 16, fontWeight: 600 } },
    {
      type: "text",
      right: 70,
      bottom: 112,
      style: { text: "Positions are illustrative assessments", fill: t.inkSoft, fontSize: 14, fontStyle: "italic" },
    },
  ],
  grid: { left: 90, right: 60, top: 80, bottom: 96 },
  xAxis: {
    type: "value",
    min: 0,
    max: 1,
    name: "Time",
    nameLocation: "middle",
    nameGap: 58,
    nameTextStyle: { color: t.ink, fontSize: 17 },
    axisLine: { lineStyle: { color: t.inkSoft, width: 1.5 }, symbol: ["none", "arrow"], symbolSize: [10, 14] },
    axisTick: { show: false },
    splitLine: { show: false },
    axisLabel: {
      customValues: phaseMids,
      formatter: (v) => PHASES[phaseMids.findIndex((m) => Math.abs(m - v) < 1e-9)] ?? "",
      color: t.ink,
      fontSize: 16,
      margin: 16,
    },
  },
  yAxis: {
    type: "value",
    min: 0,
    max: yTop,
    name: "Expectations",
    nameLocation: "middle",
    nameGap: 30,
    nameTextStyle: { color: t.ink, fontSize: 17 },
    axisLine: { show: true, lineStyle: { color: t.inkSoft, width: 1.5 }, symbol: ["none", "arrow"], symbolSize: [10, 14] },
    axisTick: { show: false },
    axisLabel: { show: false },
    splitLine: { show: false },
  },
  series: [
    {
      type: "line",
      name: "Hype curve",
      data: curvePoints,
      showSymbol: false,
      smooth: false,
      z: 3,
      silent: true,
      lineStyle: { color: t.ink, width: 3.5 },
    },
    {
      // phase limits on their own series below the curve, so the curve runs unbroken over them
      type: "line",
      name: "Phase limits",
      data: [],
      z: 1,
      silent: true,
      markLine: {
        silent: true,
        symbol: "none",
        label: { show: false },
        lineStyle: { color: MUTED, width: 1.2, type: "solid", opacity: 0.7 },
        data: PHASE_LIMITS.map((x) => ({ xAxis: x })),
      },
    },
    ...classSeries,
  ],
});
