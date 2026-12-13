// anyplot.ai
// phase-diagram-pt: Thermodynamic Phase Diagram (Pressure-Temperature)
// Library: echarts 5.5.1 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-08

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TEMPERATURE = "Temperature (K)"; // role: temperature
const PRESSURE = "Pressure (atm)"; // role: pressure
const BOUNDARY = "Phase boundary"; // role: phase_boundary

// Data: replace this block with your own records, one object per boundary point.
// CO2 boundaries from the Clausius-Clapeyron model; the three curves share the triple point.
const data = (() => {
  const R = 8.314; // J/(mol·K)
  const Ttp = 216.55; // triple point temperature (K)
  const Ptp = 5.185; // triple point pressure (atm)
  const Tcp = 304.13; // critical point temperature (K)
  const dHsub = 25200; // CO2 sublimation enthalpy (J/mol)
  const dHvap = 16520; // CO2 vaporization enthalpy (J/mol), tuned to pass through the critical point
  const dPdT = 133; // melting curve slope (atm/K), steep positive for CO2
  const rows = [];
  const add = (name, n, from, to, pressureAt) => {
    for (let i = 0; i <= n; i++) {
      const T = from + ((to - from) * i) / n;
      rows.push({ [TEMPERATURE]: T, [PRESSURE]: pressureAt(T), [BOUNDARY]: name });
    }
  };
  add("Solid–Gas (Sublimation)", 60, 150, Ttp, (T) => Ptp * Math.exp((-dHsub / R) * (1 / T - 1 / Ttp)));
  add("Liquid–Gas (Vaporization)", 60, Ttp, Tcp, (T) => Ptp * Math.exp((-dHvap / R) * (1 / T - 1 / Ttp)));
  add("Solid–Liquid (Melting)", 40, Ttp, Ttp + 9.5, (T) => Ptp + dPdT * (T - Ttp));
  return rows;
})();

// Plot: reads only data and the constants above
const boundaries = [...new Set(data.map((d) => d[BOUNDARY]))];
const curves = boundaries.map((name) =>
  data.filter((d) => d[BOUNDARY] === name).map((d) => [d[TEMPERATURE], d[PRESSURE]]),
);
const temps = data.map((d) => d[TEMPERATURE]);
const press = data.map((d) => d[PRESSURE]);

// Triple point: the coordinates every boundary passes through
const seen = new Map();
curves.forEach((pts) => {
  new Set(pts.map((p) => p.join(","))).forEach((k) => seen.set(k, (seen.get(k) ?? 0) + 1));
});
const shared = [...seen].find(([, n]) => n === curves.length);
// Without a shared point, the second boundary's first point stands in for the meeting point
const triple = shared ? shared[0].split(",").map(Number) : curves[Math.min(1, curves.length - 1)][0];
// Critical point: the hottest point of all boundaries, where the liquid-gas curve ends
const critical = data.reduce((a, d) => (d[TEMPERATURE] > a[0] ? [d[TEMPERATURE], d[PRESSURE]] : a), [-Infinity, 0]);

const xMin = Math.floor((Math.min(...temps) - 10) / 20) * 20;
const xMax = Math.ceil((Math.max(...temps) + 40) / 20) * 20;
const yMin = 10 ** Math.floor(Math.log10(Math.min(...press)));
const yTop = Math.max(...press) * 1.5;
const yMax = Math.ceil(yTop / 10 ** Math.floor(Math.log10(yTop))) * 10 ** Math.floor(Math.log10(yTop));

const area = (color, x0, y0, x1, y1) => ({
  type: "line",
  data: [],
  silent: true,
  markArea: { silent: true, itemStyle: { color, opacity: 0.08 }, data: [[{ xAxis: x0, yAxis: y0 }, { xAxis: x1, yAxis: y1 }]] },
});
const regionLabel = (text, left, top, fontSize = 22) => ({
  type: "text",
  left,
  top,
  style: { text, fill: t.inkSoft, fontSize, fontWeight: "bold", opacity: 0.55, lineHeight: 28 },
});

const chart = echarts.init(document.getElementById("container"));

// Title length: 72 chars, titleFontSize = round(22 * 67 / 72) = 20
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",

  title: {
    text: "CO₂ Phase Diagram · phase-diagram-pt · javascript · echarts · anyplot.ai",
    left: "center",
    top: 22,
    textStyle: { color: t.ink, fontSize: 20, fontWeight: "bold" },
  },

  legend: {
    data: boundaries,
    bottom: 12,
    textStyle: { color: t.inkSoft, fontSize: 15 },
    itemWidth: 32,
    itemHeight: 4,
    icon: "rect",
  },

  grid: { left: 120, right: 80, top: 86, bottom: 120 },

  xAxis: {
    type: "value",
    name: TEMPERATURE,
    nameLocation: "middle",
    nameGap: 52,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: xMin,
    max: xMax,
    interval: 20,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },

  yAxis: {
    type: "log",
    logBase: 10,
    name: PRESSURE,
    nameLocation: "middle",
    nameGap: 72,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: yMin,
    max: yMax,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { show: false },
    axisTick: { show: false },
    splitLine: { show: true, lineStyle: { color: t.grid } },
  },

  series: [
    // Phase-region shading: gas, liquid, solid, supercritical fluid
    area(t.palette[0], xMin, yMin, xMax, triple[1] * 0.87),
    area(t.palette[1], triple[0] - 0.05, triple[1] * 0.96, critical[0] + 0.9, critical[1] * 1.37),
    area(t.palette[2], xMin, triple[1] * 0.93, triple[0] + 0.45, yMax),
    area(t.palette[5], critical[0] - 1.1, critical[1] * 0.96, xMax, yMax),
    // Phase boundary curves
    ...boundaries.map((name, i) => ({
      name,
      type: "line",
      data: curves[i],
      symbol: "none",
      lineStyle: { color: t.palette[i], width: 5 },
      itemStyle: { color: t.palette[i] },
    })),
    // Special points
    {
      name: "Triple Point",
      type: "scatter",
      data: [triple],
      symbol: "diamond",
      symbolSize: 22,
      itemStyle: { color: t.palette[3], borderColor: t.ink, borderWidth: 2 },
      label: {
        show: true,
        formatter: `Triple Point\n${triple[0].toFixed(2)} K, ${triple[1].toFixed(2)} atm`,
        position: "right",
        distance: 14,
        offset: [8, 26],
        color: t.inkSoft,
        fontSize: 14,
        fontWeight: "bold",
      },
      emphasis: { disabled: true },
    },
    {
      name: "Critical Point",
      type: "scatter",
      data: [critical],
      symbol: "circle",
      symbolSize: 22,
      itemStyle: { color: t.palette[4], borderColor: t.ink, borderWidth: 2 },
      label: {
        show: true,
        formatter: `Critical Point\n${critical[0].toFixed(2)} K, ${critical[1].toFixed(1)} atm`,
        position: "top",
        color: t.inkSoft,
        fontSize: 14,
        fontWeight: "bold",
      },
      emphasis: { disabled: true },
    },
  ],

  graphic: [
    regionLabel("SOLID", "20%", "33%"),
    regionLabel("LIQUID", "52%", "38%"),
    regionLabel("GAS", "65%", "77%"),
    regionLabel("SUPERCRITICAL\nFLUID", "81%", "20%", 20),
  ],
});
