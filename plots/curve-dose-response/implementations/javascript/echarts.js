// anyplot.ai
// curve-dose-response: Pharmacological Dose-Response Curve
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-16

const t = window.ANYPLOT_TOKENS;

// Constants
// 4-parameter logistic (4PL) model: response = bot + (top - bot) / (1 + (ec50 / c)^hill)
function pl4(c, bot, top, ec50, hill) {
  return bot + (top - bot) / (1 + Math.pow(ec50 / c, hill));
}

// Columns: set these to your data's column names
const COMPOUND = "Compound"; // role: compound
const CONC = "Concentration (M)"; // role: concentration
const RESPONSE = "Response (%)"; // role: response
const SEM = "SEM (%)"; // role: response_sem

// Data: replace this block with your own records, one object per row
// Deterministic LCG so every render draws the same scatter
let seed = 42;
const rand = () => {
  seed = (seed * 1664525 + 1013904223) & 0xffffffff;
  return (seed >>> 0) / 4294967295;
};
// Kinase inhibitor study: two compounds with different potency and slope
const truth = [
  { name: "Inhibitor A", bot: 3, top: 96, ec50: 8e-8, hill: 1.2 },
  { name: "Inhibitor B", bot: 5, top: 89, ec50: 7e-7, hill: 0.9 },
];
const concs = [1e-9, 3e-9, 1e-8, 3e-8, 1e-7, 3e-7, 1e-6, 3e-6, 1e-5, 3e-5, 1e-4];
const data = truth.flatMap((c) =>
  concs.map((conc) => ({
    [COMPOUND]: c.name,
    [CONC]: conc,
    [RESPONSE]: Math.max(0, Math.min(100, pl4(conc, c.bot, c.top, c.ec50, c.hill) + (rand() - 0.5) * 9)),
    [SEM]: 1.2 + rand() * 2.4,
  })),
);

// Plot: reads only data and the constants above
// Least-squares 4PL fit of [conc, response] pairs. For each (log EC50, Hill) the
// plateaus are a linear solve, so a shrinking grid over those two finds the minimum.
function fit4pl(pts) {
  const lc = pts.map((p) => Math.log10(p[0]));
  const trial = (le, h) => {
    let s11 = 0, s12 = 0, s22 = 0, b1 = 0, b2 = 0;
    const gs = lc.map((x) => 1 / (1 + Math.pow(10, h * (le - x))));
    pts.forEach((p, i) => {
      const g = gs[i], a = 1 - g;
      s11 += a * a; s12 += a * g; s22 += g * g; b1 += a * p[1]; b2 += g * p[1];
    });
    const det = s11 * s22 - s12 * s12;
    if (Math.abs(det) < 1e-12) return null;
    const bot = (b1 * s22 - b2 * s12) / det;
    const top = (s11 * b2 - s12 * b1) / det;
    const sse = pts.reduce((s, p, i) => s + (p[1] - bot * (1 - gs[i]) - top * gs[i]) ** 2, 0);
    return { sse, bot, top, ec50: Math.pow(10, le), hill: h, le };
  };
  let leLo = Math.min(...lc) - 1, leHi = Math.max(...lc) + 1, hLo = 0.2, hHi = 5;
  let best = null;
  for (let round = 0; round < 5; round++) {
    const dLe = (leHi - leLo) / 30, dH = (hHi - hLo) / 30;
    for (let i = 0; i <= 30; i++) {
      for (let j = 0; j <= 30; j++) {
        const r = trial(leLo + i * dLe, hLo + j * dH);
        if (r && (!best || r.sse < best.sse)) best = r;
      }
    }
    if (!best) return null;
    leLo = best.le - 2 * dLe; leHi = best.le + 2 * dLe;
    hLo = Math.max(0.1, best.hill - 2 * dH); hHi = best.hill + 2 * dH;
  }
  return best;
}

const groups = [...new Set(data.map((d) => d[COMPOUND]))];
const compounds = groups
  .map((name, i) => {
    const pts = data
      .filter((d) => d[COMPOUND] === name && d[CONC] > 0 && d[RESPONSE] != null)
      .map((d) => [d[CONC], d[RESPONSE], d[SEM] ?? 0]);
    return { name, pts, color: t.palette[i], fit: pts.length >= 4 ? fit4pl(pts) : null };
  })
  .filter((c) => c.fit);

// Axis limits from the data: half a decade of margin on the log axis
const allConc = compounds.flatMap((c) => c.pts.map((p) => p[0]));
const xMin = Math.pow(10, Math.log10(Math.min(...allConc)) - 0.5);
const xMax = Math.pow(10, Math.log10(Math.max(...allConc)) + 0.5);
const nCurve = 151;
const xCurve = Array.from({ length: nCurve }, (_, i) =>
  xMin * Math.pow(xMax / xMin, i / (nCurve - 1)));
const curveOf = (f) => xCurve.map((c) => [c, pl4(c, f.bot, f.top, f.ec50, f.hill)]);

// 95% CI band for the first compound: jackknife standard error of the fitted curve
const first = compounds[0];
let band = null;
if (first && first.pts.length >= 5) {
  const refits = first.pts.map((_, k) => fit4pl(first.pts.filter((__, i) => i !== k)));
  if (refits.every(Boolean)) {
    const curves = refits.map((f) => xCurve.map((c) => pl4(c, f.bot, f.top, f.ec50, f.hill)));
    const n = curves.length;
    const half = xCurve.map((_, i) => {
      const mean = curves.reduce((s, cv) => s + cv[i], 0) / n;
      const v = curves.reduce((s, cv) => s + (cv[i] - mean) ** 2, 0) * (n - 1) / n;
      return 1.96 * Math.sqrt(v);
    });
    const mid = curveOf(first.fit);
    band = {
      upper: mid.map(([c, y], i) => [c, y + half[i]]),
      lower: mid.map(([c, y], i) => [c, y - half[i]]),
    };
  }
}
const ciName = first ? `95% CI (${first.name})` : "";

// y limits from the bars, plateaus and band, on a round step
const yVals = compounds.flatMap((c) => [
  ...c.pts.flatMap((p) => [p[1] - p[2], p[1] + p[2]]),
  c.fit.bot, c.fit.top,
]);
if (band) yVals.push(...band.upper.map((p) => p[1]), ...band.lower.map((p) => p[1]));
const yRaw = Math.max(...yVals) - Math.min(...yVals);
const mag = Math.pow(10, Math.floor(Math.log10(yRaw / 5)));
const yStep = [1, 2, 5, 10].map((m) => m * mag).find((s) => s >= yRaw / 12);
const yMin = Math.floor((Math.min(...yVals) - 3) / yStep) * yStep;
const yMax = Math.ceil((Math.max(...yVals) + 3) / yStep) * yStep;

// Points with +/- SEM error bars, drawn at the data values
function pointSeries(c) {
  return {
    type: "custom",
    name: `${c.name} points`,
    legendHoverLink: false,
    z: 10,
    tooltip: {
      formatter: (p) =>
        `${c.name}<br/>${CONC}: ${fmtConc(p.value[0])}<br/>${RESPONSE}: ${p.value[1].toFixed(1)} ± ${p.value[2].toFixed(1)}`,
    },
    data: c.pts,
    renderItem(_params, api) {
      const [px, py] = api.coord([api.value(0), api.value(1)]);
      const [, ytop] = api.coord([api.value(0), api.value(1) + api.value(2)]);
      const [, ybot] = api.coord([api.value(0), api.value(1) - api.value(2)]);
      const cap = 5;
      const line = { stroke: c.color, lineWidth: 1.5 };
      return {
        type: "group",
        children: [
          { type: "line", shape: { x1: px, y1: ytop, x2: px, y2: ybot }, style: line },
          { type: "line", shape: { x1: px - cap, y1: ytop, x2: px + cap, y2: ytop }, style: line },
          { type: "line", shape: { x1: px - cap, y1: ybot, x2: px + cap, y2: ybot }, style: line },
          { type: "circle", shape: { cx: px, cy: py, r: 7 }, style: { fill: c.color, stroke: t.pageBg, lineWidth: 2 } },
        ],
      };
    },
  };
}

const refLabel = (text, position) => ({
  show: true, formatter: text, position, color: t.ink, fontSize: 14, distance: [0, 4],
});
// Molar concentration as a readable value, e.g. 6.5e-7 -> "650 nM"
const fmtConc = (m) => {
  const units = [[1, "M"], [1e-3, "mM"], [1e-6, "µM"], [1e-9, "nM"], [1e-12, "pM"]];
  const [scale, unit] = units.find(([s]) => m >= s * 0.9995) ?? units[units.length - 1];
  return `${Number((m / scale).toPrecision(3))} ${unit}`;
};
const plateauLine = (c, y, text, position) => [
  { coord: [xMin, y], lineStyle: { color: c.color + "80", type: "dashed", width: 1.5 } },
  { coord: [xMax, y], label: refLabel(text, position) },
];

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  color: t.palette,

  title: {
    text: "curve-dose-response · javascript · echarts · anyplot.ai",
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
  },

  tooltip: { trigger: "item", confine: true },

  legend: {
    data: [
      ...compounds.map((c) => c.name),
      ...(band ? [{ name: ciName, icon: "rect", itemStyle: { color: first.color, opacity: 0.3 } }] : []),
    ],
    orient: "vertical",
    right: 24,
    top: "middle",
    textStyle: { color: t.ink, fontSize: 15 },
    itemGap: 18,
    itemWidth: 24,
    itemHeight: 14,
  },

  grid: { left: 110, right: 190, top: 85, bottom: 85 },

  xAxis: {
    type: "log",
    name: CONC,
    nameLocation: "middle",
    nameGap: 52,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: xMin,
    max: xMax,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 22,
      // Decade ticks as 10 with a superscript exponent, e.g. 10⁻⁷
      formatter(v) {
        const logV = Math.log10(v);
        const e = Math.round(logV);
        if (Math.abs(logV - e) > 0.01) return "";
        const sup = { "-": "⁻", 0: "⁰", 1: "¹", 2: "²", 3: "³", 4: "⁴", 5: "⁵", 6: "⁶", 7: "⁷", 8: "⁸", 9: "⁹" };
        return "10" + String(e).split("").map((ch) => sup[ch]).join("");
      },
    },
    axisLine: { onZero: false, lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
    minorSplitLine: { show: true, lineStyle: { color: t.grid, opacity: 0.45 } },
    minorTick: { show: true },
  },

  yAxis: {
    type: "value",
    name: RESPONSE,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: yMin,
    max: yMax,
    interval: yStep,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },

  series: [
    // 95% CI band as a polygon between the lower and upper bounds
    ...(band
      ? [{
          type: "custom",
          name: ciName,
          silent: true,
          z: 1,
          data: [[xMin, yMin]],
          itemStyle: { color: first.color, opacity: 0.3 },
          renderItem(_params, api) {
            const ring = [...band.upper, ...band.lower.slice().reverse()].map((p) => api.coord(p));
            return {
              type: "polygon",
              shape: { points: ring },
              style: { fill: first.color, opacity: 0.2 },
            };
          },
        }]
      : []),

    // Fitted curves with EC50 and plateau reference lines
    ...compounds.map((c, i) => {
      const f = c.fit;
      const mid = (f.bot + f.top) / 2;
      // The upper plateau label sits above its line and the lower one below it, so a label
      // never touches the other compound's line; compound pairs alternate sides.
      const topPos = i % 2 === 0 ? "insideEndTop" : "insideEndBottom";
      const botPos = i % 2 === 0 ? "insideEndBottom" : "insideEndTop";
      const upperIsTop = f.top >= f.bot;
      // Potency label beside the vertical EC50 line, in free space away from the curves:
      // first compound above the half-maximal level on the line's left, the next below it on the right.
      const left = i % 2 === 0;
      const labelY = left ? mid + (f.top - mid) * 0.5 : mid - (mid - f.bot) * 0.55;
      return {
        type: "line",
        name: c.name,
        data: curveOf(f),
        symbol: "none",
        color: c.color,
        lineStyle: { color: c.color, width: 3 },
        z: 5,
        markPoint: {
          silent: true,
          symbol: "circle",
          symbolSize: 1,
          itemStyle: { color: "transparent" },
          data: [{
            coord: [f.ec50, labelY],
            label: {
              show: true,
              formatter: `IC₅₀ = ${fmtConc(f.ec50)}`,
              position: left ? "left" : "right",
              distance: 10,
              color: c.color,
              fontSize: 20,
              fontWeight: "bold",
            },
          }],
        },
        markLine: {
          silent: true,
          symbol: "none",
          label: { show: false },
          lineStyle: { color: c.color + "D9", type: "dashed", width: 1.5 },
          data: [
            // EC50: horizontal and vertical lines meeting on the curve at the half-maximal response
            [{ coord: [xMin, mid] }, { coord: [f.ec50, mid] }],
            [{ coord: [f.ec50, yMin] }, { coord: [f.ec50, mid] }],
            plateauLine(c, f.top, `${c.name} top`, upperIsTop ? topPos : botPos),
            plateauLine(c, f.bot, `${c.name} bottom`, upperIsTop ? botPos : topPos),
          ],
        },
      };
    }),

    // Measured points with SEM error bars
    ...compounds.map(pointSeries),
  ],
});
