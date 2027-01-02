// anyplot.ai
// line-training-load-pmc: Training Load Performance Management Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const isDark = window.ANYPLOT_THEME === "dark";

// Constants
const PHASE_ENDS = [0.35, 0.65, 0.82, 1]; // share of the block where Base, Intensity, Peak and Taper end
const PHASE_NAMES = ["Base", "Intensity", "Peak", "Taper"];
const CTL_DAYS = 42; // fitness time constant
const ATL_DAYS = 7; // fatigue time constant

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const TSS = "Daily TSS"; // role: tss
const CTL = "Fitness (CTL)"; // role: ctl
const ATL = "Fatigue (ATL)"; // role: atl
const TSB = "Form (TSB)"; // role: tsb

// Data: replace this block with your own records, one object per day
// (dates as ISO strings, absent values as null)
const rows = [];
let seed = 12345;
const rand = () => {
  seed ^= seed << 13;
  seed ^= seed >> 17;
  seed ^= seed << 5;
  return (seed >>> 0) / 0x100000000;
};
const days = 180;
let ctl = 38;
let atl = 42;
for (let i = 0; i < days; i++) {
  const day = new Date(Date.UTC(2025, 11, 16 + i));
  const tsb = ctl - atl; // form going into the day

  // Training phase determines the TSS distribution
  const phase = i / days;
  let tss = 0;
  if (day.getUTCDay() !== 0) {
    const r = rand();
    const restChance = day.getUTCDay() === 6 ? 0.3 : 0.15;
    if (r >= restChance) {
      let baseTSS;
      if (phase < 0.35) {
        baseTSS = 55 + phase * 70; // base build: 55 -> 79
      } else if (phase < 0.65) {
        baseTSS = 79 + (phase - 0.35) * 130; // intensity: 79 -> 118
      } else if (phase < 0.82) {
        baseTSS = 118 + (phase - 0.65) * 30; // peak: 118 -> 123
      } else {
        baseTSS = 123 * Math.max(0.22, 1 - (phase - 0.82) * 4.3); // taper
      }
      tss = Math.round(baseTSS * (0.65 + rand() * 0.7));
    } else {
      rand(); // consume the RNG slot to keep the sequence consistent
    }
  }

  // Exponentially weighted averages of the daily load
  ctl += (tss - ctl) / CTL_DAYS;
  atl += (tss - atl) / ATL_DAYS;
  rows.push({
    [DATE]: day.toISOString().slice(0, 10),
    [TSS]: tss,
    [CTL]: +ctl.toFixed(1),
    [ATL]: +atl.toFixed(1),
    [TSB]: +tsb.toFixed(1),
  });
}
const data = rows;

// Plot: reads only data and the constants above
const n = data.length;
const dates = data.map((d) =>
  new Date(d[DATE]).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" }),
);
const ctlValues = data.map((d) => d[CTL]);
const atlValues = data.map((d) => d[ATL]);
const tssValues = data.map((d) => d[TSS]);
// Two-tone form: positive part and negative part, each clipped at zero
const tsbPos = data.map((d) => (d[TSB] == null ? null : Math.max(d[TSB], 0)));
const tsbNeg = data.map((d) => (d[TSB] == null ? null : Math.min(d[TSB], 0)));
const loads = [...ctlValues, ...atlValues].filter((v) => v != null);
const loadMax = Math.ceil((Math.max(...loads) * 1.04) / 30) * 30; // a whole tick step, so the top tick reads cleanly
// Daily TSS gets its own hidden axis, scaled so the bars stay in the lower quarter of the plot
const tssMax = Math.max(...tssValues.filter((v) => v != null)) * 4;
// Form axis fixed to whole tens, so it keeps its range and zero while both fills are hidden
const tsbAll = data.map((d) => d[TSB]).filter((v) => v != null);
const tsbMin = Math.floor(Math.min(...tsbAll) / 10) * 10;
const tsbMax = Math.ceil(Math.max(...tsbAll) / 10) * 10;

// Phase spans as index ranges, from the share of the block each phase covers; each band runs to the next one's start
const phaseStarts = [0, ...PHASE_ENDS.slice(0, -1).map((e) => Math.floor(n * e))];
const phaseLasts = PHASE_ENDS.map((e, k) => (k === PHASE_ENDS.length - 1 ? n - 1 : Math.floor(n * e)));

// Peak fitness day
let peakCtlIdx = 0;
ctlValues.forEach((v, i) => {
  if (v != null && v > (ctlValues[peakCtlIdx] ?? -Infinity)) peakCtlIdx = i;
});

// Phase shading alternates between two shades so neighbouring borders show; theme-adaptive and visible on the dark page
const phaseShades = isDark ? ["rgba(255,255,255,0.04)", "rgba(255,255,255,0.12)"] : ["rgba(0,0,0,0.02)", "rgba(0,0,0,0.07)"];

// Form fills as translucent colours; the legend swatches use the very same tones
const rgba = (hex, a) => `rgba(${[1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16)).join(",")},${a})`;
const FORM_POS = "Form (TSB) above zero: fresh";
const FORM_NEG = "Form (TSB) below zero: fatigued";
const posFill = rgba(t.palette[2], 0.45);
const negFill = rgba("#AE3030", 0.4);

const chart = echarts.init(document.getElementById("container"));

// One legend click toggles both form fills together
chart.on("legendselectchanged", (p) => {
  const other = p.name === FORM_POS ? FORM_NEG : p.name === FORM_NEG ? FORM_POS : null;
  if (other && p.selected[other] !== p.selected[p.name]) {
    chart.dispatchAction({ type: p.selected[p.name] ? "legendSelect" : "legendUnSelect", name: other });
  }
});

const titleText = "Training Load PMC · line-training-load-pmc · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(14, Math.round((22 * 67) / titleText.length));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",

  title: {
    text: titleText,
    left: "center",
    top: 14,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: "bold" },
  },

  tooltip: {
    trigger: "axis",
    backgroundColor: isDark ? "#242420" : "#FFFDF6",
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
  },

  legend: {
    data: [
      CTL,
      ATL,
      { name: FORM_POS, icon: "rect", itemStyle: { color: posFill } },
      { name: FORM_NEG, icon: "rect", itemStyle: { color: negFill } },
      TSS,
    ],
    bottom: 14,
    textStyle: { color: t.inkSoft, fontSize: 14 },
    itemWidth: 24,
    itemHeight: 12,
  },

  grid: { left: 80, right: 90, top: 92, bottom: 62 },

  xAxis: {
    type: "category",
    data: dates,
    boundaryGap: false,
    axisLabel: { color: t.inkSoft, fontSize: 13, interval: 13 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    axisTick: { show: false },
    splitLine: { show: false },
  },

  yAxis: [
    {
      // Primary: CTL, ATL and the raw TSS bars
      name: "Load (TSS units)",
      nameTextStyle: { color: t.inkSoft, fontSize: 13, padding: [0, 0, 6, 44] },
      type: "value",
      min: 0,
      max: loadMax,
      axisLabel: { color: t.inkSoft, fontSize: 13 },
      axisLine: { show: true, lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: t.grid } },
    },
    {
      // Secondary: TSB oscillates around zero
      name: TSB,
      nameTextStyle: { color: t.inkSoft, fontSize: 13, padding: [0, 36, 6, 0] },
      type: "value",
      position: "right",
      min: tsbMin,
      max: tsbMax,
      axisLabel: { color: t.inkSoft, fontSize: 13 },
      axisLine: { show: true, lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      splitLine: { show: false },
    },
    {
      // Hidden: raw daily TSS, scaled to keep its bars low in the plot
      type: "value",
      min: 0,
      max: tssMax,
      show: false,
    },
  ],

  series: [
    {
      name: CTL,
      type: "line",
      data: ctlValues,
      smooth: 0.4,
      symbol: "none",
      // palette[0] = brand green: first categorical series
      lineStyle: { width: 3.5, color: t.palette[0] },
      itemStyle: { color: t.palette[0] },
      yAxisIndex: 0,
      z: 5,
      markLine: {
        silent: true,
        symbol: ["none", "none"],
        lineStyle: { color: rgba(t.palette[0], 0.6), width: 1.5, type: "dashed" },
        label: { show: true, formatter: "Peak fitness", position: "end", rotate: 0, fontSize: 13, color: t.inkSoft, opacity: 1 },
        data: [{ xAxis: peakCtlIdx }],
      },
    },
    {
      name: ATL,
      type: "line",
      data: atlValues,
      smooth: 0.3,
      symbol: "none",
      lineStyle: { width: 2.5, color: t.palette[1] },
      itemStyle: { color: t.palette[1] },
      yAxisIndex: 0,
      z: 4,
    },
    {
      // Raw daily load: muted thin bars behind the lines
      name: TSS,
      type: "bar",
      data: tssValues,
      yAxisIndex: 2,
      barMaxWidth: 4,
      itemStyle: { color: t.inkSoft, opacity: 0.35 },
      z: 1,
    },
    {
      // Phase shading on a bar-free helper series, so the last band runs to the last day
      name: "_phases",
      type: "line",
      data: [],
      yAxisIndex: 0,
      silent: true,
      z: 0,
      markArea: {
        silent: true,
        label: { show: true, position: "insideTop", fontSize: 12, color: t.inkSoft, fontStyle: "italic" },
        data: PHASE_NAMES.map((name, k) => [
          { name, xAxis: phaseStarts[k], itemStyle: { color: phaseShades[k % 2] } },
          { xAxis: phaseLasts[k] },
        ]),
      },
    },
    {
      // Zero reference for the form axis; not in the legend, so it stays when the fills are hidden
      name: "_tsb_zero",
      type: "line",
      data: [],
      yAxisIndex: 1,
      silent: true,
      tooltip: { show: false },
      markLine: {
        silent: true,
        symbol: ["none", "none"],
        label: { show: false },
        lineStyle: { color: t.inkSoft, opacity: 0.55, width: 1 },
        data: [{ yAxis: 0 }],
      },
    },
    {
      // Positive form (fresh): blue fill
      name: FORM_POS,
      type: "line",
      data: tsbPos,
      smooth: 0.4,
      symbol: "none",
      lineStyle: { width: 0 },
      areaStyle: { color: posFill },
      itemStyle: { color: posFill },
      yAxisIndex: 1,
      z: 3,
    },
    {
      // Negative form (fatigued): matte red fill
      name: FORM_NEG,
      type: "line",
      data: tsbNeg,
      smooth: 0.4,
      symbol: "none",
      lineStyle: { width: 0 },
      areaStyle: { color: negFill },
      itemStyle: { color: negFill },
      yAxisIndex: 1,
      z: 3,
    },
  ],
});
