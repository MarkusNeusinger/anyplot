// anyplot.ai
// curve-dose-response: Pharmacological Dose-Response Curve
// Library: echarts 5.5.1 | JavaScript 22.23.0
// Quality: pending | Created: 2026-06-24

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const COMPOUND = "Compound";  // role: compound
const CONC = "Concentration (M)";  // role: concentration
const RESPONSE = "Response (%)";  // role: response
const SEM = "SEM (%)";  // role: response_sem

// 4-parameter logistic: response = bot + (top - bot) / (1 + (EC50 / c)^hill), EC50 as log10
function pl4(c, bot, top, logEc50, hill) {
  return bot + (top - bot) / (1 + Math.pow(10, hill * (logEc50 - Math.log10(c))));
}

// Seeded generator so the sample is reproducible
function makeLcg(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s * 1664525 + 1013904223) & 0xffffffff;
    return (s >>> 0) / 4294967295;
  };
}

// Data: replace this block with your own records, one row per measured concentration
// Kinase-inhibitor study: two compounds with different potencies, 1 nM - 100 uM
const truth = [
  { name: "Inhibitor A", bot: 3, top: 96, logEc50: Math.log10(8e-8), hill: 1.2, seed: 42 },
  { name: "Inhibitor B", bot: 5, top: 89, logEc50: Math.log10(7e-7), hill: 0.9, seed: 137 },
];
const concs = [1e-9, 3e-9, 1e-8, 3e-8, 1e-7, 3e-7, 1e-6, 3e-6, 1e-5, 3e-5, 1e-4];
const data = truth.flatMap((m) => {
  const rand = makeLcg(m.seed);
  return concs.map((c) => ({
    [COMPOUND]: m.name,
    [CONC]: c,
    [RESPONSE]: Math.max(1, Math.min(100, pl4(c, m.bot, m.top, m.logEc50, m.hill) + (rand() - 0.5) * 9)),
    [SEM]: 1.2 + rand() * 2.4,
  }));
});

// Plot: reads only data and the constants above
const compounds = [...new Set(data.map((d) => d[COMPOUND]))];
const rowsOf = (name) => data.filter((d) => d[COMPOUND] === name);

// Fit the 4PL to each compound's points: pattern search on the sum of squared errors
function fit4pl(rows) {
  const ys = rows.map((d) => d[RESPONSE]);
  let p = [Math.min(...ys), Math.max(...ys), Math.log10(rows[Math.floor(rows.length / 2)][CONC]), 1];
  let step = [10, 10, 1, 0.5];
  const sse = (q) => rows.reduce((s, d) => s + (pl4(d[CONC], q[0], q[1], q[2], q[3]) - d[RESPONSE]) ** 2, 0);
  let best = sse(p);
  for (let it = 0; it < 600; it++) {
    let moved = false;
    for (let i = 0; i < 4; i++) {
      for (const dir of [-1, 1]) {
        const q = [...p];
        q[i] += dir * step[i];
        q[3] = Math.max(0.2, q[3]);
        const e = sse(q);
        if (e < best) { best = e; p = q; moved = true; }
      }
    }
    if (!moved) step = step.map((s) => s / 2);
  }
  return { bot: p[0], top: p[1], logEc50: p[2], hill: p[3] };
}
const fits = compounds.map((name) => fit4pl(rowsOf(name)));

const allConc = data.map((d) => d[CONC]);
const xMin = Math.min(...allConc) / 3;
const xMax = Math.max(...allConc) * 3;
const xCurve = Array.from({ length: 151 }, (_, i) => xMin * Math.pow(xMax / xMin, i / 150));
const curves = fits.map((f) => xCurve.map((c) => [c, pl4(c, f.bot, f.top, f.logEc50, f.hill)]));

// 95% band around the first compound's curve: +-1.96 x its mean SEM
const firstRows = rowsOf(compounds[0]);
const halfWidth = 1.96 * (firstRows.reduce((s, d) => s + d[SEM], 0) / firstRows.length);
const bandPoints = [
  ...curves[0].map(([c, y]) => [c, y + halfWidth]),
  ...curves[0].map(([c, y]) => [c, y - halfWidth]).reverse(),
];

const yMin = Math.floor(Math.min(...data.map((d) => d[RESPONSE] - d[SEM])) / 10) * 10;
const yMax = Math.ceil(Math.max(...data.map((d) => d[RESPONSE] + d[SEM]), ...fits.map((f) => f.top + halfWidth)) / 10) * 10;

const sup = { "-": "⁻", 0: "⁰", 1: "¹", 2: "²", 3: "³", 4: "⁴", 5: "⁵", 6: "⁶", 7: "⁷", 8: "⁸", 9: "⁹" };

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  color: t.palette,
  textStyle: { color: t.inkSoft },

  title: {
    text: "curve-dose-response · javascript · echarts · anyplot.ai",
    left: "center",
    top: 18,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: "bold" },
  },

  legend: {
    data: [...compounds, { name: "95% CI (" + compounds[0] + ")", icon: "rect" }],
    orient: "vertical",
    right: 24,
    top: "middle",
    textStyle: { color: t.ink, fontSize: 16 },
    itemGap: 18,
    itemWidth: 24,
    itemHeight: 14,
  },

  grid: { left: 110, right: 240, top: 85, bottom: 85 },

  xAxis: {
    type: "log",
    name: CONC,
    nameLocation: "middle",
    nameGap: 44,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: xMin,
    max: xMax,
    axisLabel: {
      color: t.inkSoft,
      fontSize: 14,
      formatter(v) {
        const e = Math.round(Math.log10(v));
        return Math.abs(Math.log10(v) - e) < 0.01 ? "10" + String(e).split("").map((ch) => sup[ch]).join("") : "";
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
    interval: 10,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },

  series: [
    // 95% band: one polygon between the lower and upper bound of the first compound's curve
    {
      type: "custom",
      name: "95% CI (" + compounds[0] + ")",
      silent: true,
      z: 1,
      itemStyle: { color: t.palette[0], opacity: 0.2 },
      data: [[0]],
      renderItem(_params, api) {
        return {
          type: "polygon",
          shape: { points: bandPoints.map((pt) => api.coord(pt)) },
          style: { fill: t.palette[0], opacity: 0.2 },
        };
      },
    },

    // Fitted curves with dashed EC50 (horizontal + vertical) and plateau lines
    ...compounds.map((name, k) => {
      const f = fits[k];
      const mid = (f.bot + f.top) / 2;
      const ec50 = Math.pow(10, f.logEc50);
      const dashed = { color: t.palette[k], type: "dashed", width: 1.5, opacity: 0.85 };
      const plateau = { color: t.palette[k], type: "dashed", width: 1, opacity: 0.45 };
      const plateauLabel = (text) => ({
        show: k === 0, formatter: text, position: "insideEndTop", color: t.ink, fontSize: 14, distance: [4, 4], opacity: 1,
      });
      return {
        type: "line",
        name,
        data: curves[k],
        symbol: "none",
        z: 2,
        lineStyle: { color: t.palette[k], width: 3 },
        color: t.palette[k],
        markLine: {
          silent: true,
          symbol: "none",
          label: { show: false },
          data: [
            [{ coord: [xMin, mid], lineStyle: dashed, label: { show: true, formatter: "EC₅₀", position: "insideStartTop", color: t.ink, fontSize: 14, distance: [4, 4] } }, { coord: [ec50, mid] }],
            [{ coord: [ec50, mid], lineStyle: dashed }, { coord: [ec50, yMin] }],
            { yAxis: f.top, lineStyle: plateau, label: plateauLabel("Top") },
            { yAxis: f.bot, lineStyle: plateau, label: plateauLabel("Bottom") },
          ],
        },
      };
    }),

    // Measured points with +-SEM error bars
    ...compounds.map((name, k) => ({
      type: "custom",
      name: "points " + name,
      legendHoverLink: false,
      z: 10,
      data: rowsOf(name).map((d) => [d[CONC], d[RESPONSE], d[SEM]]),
      renderItem(_params, api) {
        const [px, py] = api.coord([api.value(0), api.value(1)]);
        const [, ytop] = api.coord([api.value(0), api.value(1) + api.value(2)]);
        const [, ybot] = api.coord([api.value(0), api.value(1) - api.value(2)]);
        const cap = 6;
        const line = (x1, y1, x2, y2) => ({ type: "line", shape: { x1, y1, x2, y2 }, style: { stroke: t.palette[k], lineWidth: 2 } });
        return {
          type: "group",
          children: [
            line(px, ytop, px, ybot),
            line(px - cap, ytop, px + cap, ytop),
            line(px - cap, ybot, px + cap, ybot),
            { type: "circle", shape: { cx: px, cy: py, r: 7 }, style: { fill: t.palette[k], stroke: t.pageBg, lineWidth: 2 } },
          ],
        };
      },
    })),
  ],
});
