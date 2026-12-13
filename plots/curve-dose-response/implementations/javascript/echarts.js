// anyplot.ai
// curve-dose-response: Pharmacological Dose-Response Curve
// Library: echarts 5.5.1 | JavaScript 22.23.0
// Quality: pending | Created: 2026-06-24

const t = window.ANYPLOT_TOKENS;

// Constants
// 4-parameter logistic (4PL) model: response = bottom + (top - bottom) / (1 + (EC50 / c)^hill)
function pl4(c, bot, top, ec50, hill) {
  return bot + (top - bot) / (1 + Math.pow(ec50 / c, hill));
}

// Concentration in molar, written with the unit a reader expects (nM, µM)
function fmtConc(c) {
  return c < 1e-6 ? `${Math.round(c * 1e9)} nM` : `${+(c * 1e6).toPrecision(2)} µM`;
}

// Axis tick for an exact power of ten, with Unicode superscripts (10⁻⁹)
function fmtPow10(v) {
  const e = Math.log10(v);
  if (Math.abs(e - Math.round(e)) > 0.01) return '';
  const sup = { '-': '⁻', 0: '⁰', 1: '¹', 2: '²', 3: '³', 4: '⁴', 5: '⁵', 6: '⁶', 7: '⁷', 8: '⁸', 9: '⁹' };
  return '10' + String(Math.round(e)).split('').map((ch) => sup[ch]).join('');
}

// Columns: set these to your data's column names
const COMPOUND = 'Compound';  // role: compound
const CONC = 'Concentration (M)';  // role: concentration
const RESPONSE = 'Response (%)';  // role: response
const SEM = 'SEM (%)';  // role: response_sem

// Data: replace this block with your own records, one object per measurement
const data = (() => {
  // Kinase inhibitor study: two compounds with different potencies, 1 nM – 100 µM
  const truth = [
    { name: 'Inhibitor A', bot: 3, top: 96, ec50: 8e-8, hill: 1.2, seed: 42 },
    { name: 'Inhibitor B', bot: 5, top: 89, ec50: 7e-7, hill: 0.9, seed: 137 },
  ];
  const concs = [1e-9, 3e-9, 1e-8, 3e-8, 1e-7, 3e-7, 1e-6, 3e-6, 1e-5, 3e-5, 1e-4];
  const rows = [];
  for (const p of truth) {
    // Deterministic LCG: the browser has no seedable Math.random()
    let s = p.seed;
    const rand = () => {
      s = (s * 1664525 + 1013904223) % 4294967296;
      return s / 4294967296;
    };
    for (const c of concs) {
      const y = pl4(c, p.bot, p.top, p.ec50, p.hill) + (rand() - 0.5) * 9;
      rows.push({
        [COMPOUND]: p.name,
        [CONC]: c,
        [RESPONSE]: Math.max(0, Math.min(100, y)),
        [SEM]: 1.2 + rand() * 2.4,
      });
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const compounds = [...new Set(data.map((d) => d[COMPOUND]))];

// Fit each compound with a 4PL model: grid over EC50 and Hill slope, bottom and top by least squares
const fits = compounds.map((name) => {
  const rows = data.filter((d) => d[COMPOUND] === name && d[CONC] != null && d[RESPONSE] != null);
  const xs = rows.map((d) => d[CONC]);
  const ys = rows.map((d) => d[RESPONSE]);
  const n = ys.length;
  const lo = Math.log10(Math.min(...xs));
  const hi = Math.log10(Math.max(...xs));
  let best = { sse: Infinity };
  for (let le = lo; le <= hi; le += 0.02) {
    for (let hill = 0.4; hill <= 3; hill += 0.05) {
      const f = xs.map((c) => 1 / (1 + Math.pow(Math.pow(10, le) / c, hill)));
      const mf = f.reduce((a, b) => a + b, 0) / n;
      const my = ys.reduce((a, b) => a + b, 0) / n;
      const sff = f.reduce((a, v) => a + (v - mf) ** 2, 0);
      const sfy = f.reduce((a, v, i) => a + (v - mf) * (ys[i] - my), 0);
      const slope = sfy / sff;
      const bot = my - slope * mf;
      const sse = f.reduce((a, v, i) => a + (bot + slope * v - ys[i]) ** 2, 0);
      if (sse < best.sse) best = { sse, bot, top: bot + slope, ec50: Math.pow(10, le), hill };
    }
  }
  // Pointwise 95% band: ±1.96 residual standard errors of the fit
  return { name, ...best, half: 1.96 * Math.sqrt(best.sse / Math.max(1, n - 4)) };
});

// Evaluate fitted curves on 151 log-spaced points spanning the data
const allConc = data.map((d) => d[CONC]).filter((v) => v != null);
const logLo = Math.log10(Math.min(...allConc)) - 0.5;
const logHi = Math.log10(Math.max(...allConc)) + 0.5;
const xCurve = Array.from({ length: 151 }, (_, i) => Math.pow(10, logLo + (i * (logHi - logLo)) / 150));

// Axis limits: half a decade beyond the data on x, the data and the plateaus on y
const allY = data.flatMap((d) => [d[RESPONSE] - d[SEM], d[RESPONSE] + d[SEM]]).concat(fits.flatMap((f) => [f.bot, f.top]));
const yMin = Math.floor((Math.min(...allY) - 1) / 10) * 10;
const yMax = Math.ceil((Math.max(...allY) + 1) / 10) * 10;

// 95% band around the first compound (stacked-area technique: invisible base + band width)
const ciFit = fits[0];
const ciBase = xCurve.map((c) => [c, pl4(c, ciFit.bot, ciFit.top, ciFit.ec50, ciFit.hill) - ciFit.half]);
const ciWidth = xCurve.map((c) => [c, ciFit.half * 2]);

// Scatter points with SEM error bars (custom renderItem draws whiskers and caps)
function errorBarSeries(rows, color, name) {
  return {
    type: 'custom',
    name,
    legendHoverLink: false,
    renderItem(_params, api) {
      const [px, py] = api.coord([api.value(0), api.value(1)]);
      const [, ytop] = api.coord([api.value(0), api.value(1) + api.value(2)]);
      const [, ybot] = api.coord([api.value(0), api.value(1) - api.value(2)]);
      const cap = 5;
      const stroke = { stroke: color, lineWidth: 1.5 };
      return {
        type: 'group',
        children: [
          { type: 'line', shape: { x1: px, y1: ytop, x2: px, y2: ybot }, style: stroke },
          { type: 'line', shape: { x1: px - cap, y1: ytop, x2: px + cap, y2: ytop }, style: stroke },
          { type: 'line', shape: { x1: px - cap, y1: ybot, x2: px + cap, y2: ybot }, style: stroke },
          { type: 'circle', shape: { cx: px, cy: py, r: 7 }, style: { fill: color, stroke: t.pageBg, lineWidth: 2 } },
        ],
      };
    },
    data: rows.map((d) => [d[CONC], d[RESPONSE], d[SEM]]),
    z: 10,
  };
}

// Fitted curve with EC50 guides (horizontal + vertical meeting on the curve) and plateau lines
function curveSeries(fit, color, labelPos) {
  const mid = (fit.bot + fit.top) / 2;
  const xLo = Math.pow(10, logLo);
  const guide = { color, type: 'dashed', opacity: 0.8, width: 1.5 };
  const plateau = { color, type: 'dashed', opacity: 0.32, width: 1 };
  return {
    type: 'line',
    name: fit.name,
    data: xCurve.map((c) => [c, pl4(c, fit.bot, fit.top, fit.ec50, fit.hill)]),
    symbol: 'none',
    lineStyle: { color, width: 2.5 },
    color,
    markLine: {
      silent: true,
      symbol: 'none',
      label: { show: false },
      data: [
        [
          {
            coord: [xLo, mid],
            lineStyle: guide,
            label: {
              show: true,
              formatter: `EC₅₀ = ${fmtConc(fit.ec50)}`,
              position: labelPos,
              color: t.ink,
              fontSize: 14,
              distance: 6,
            },
          },
          { coord: [fit.ec50, mid] },
        ],
        [{ coord: [fit.ec50, yMin], lineStyle: guide }, { coord: [fit.ec50, mid] }],
        { yAxis: fit.top, lineStyle: plateau },
        { yAxis: fit.bot, lineStyle: plateau },
      ],
    },
  };
}

const chart = echarts.init(document.getElementById('container'));

chart.setOption({
  animation: false,
  backgroundColor: 'transparent',
  color: t.palette,

  title: {
    text: 'curve-dose-response · javascript · echarts · anyplot.ai',
    left: 'center',
    top: 18,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 'bold' },
  },

  legend: {
    data: [...compounds, '95% CI (' + compounds[0] + ')'],
    orient: 'vertical',
    right: 24,
    top: 'middle',
    textStyle: { color: t.inkSoft, fontSize: 14 },
    itemGap: 18,
    itemWidth: 20,
    itemHeight: 12,
  },

  grid: { left: 110, right: 190, top: 85, bottom: 85 },

  xAxis: {
    type: 'log',
    logBase: 10,
    name: CONC,
    nameLocation: 'middle',
    nameGap: 44,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: Math.pow(10, logLo),
    max: Math.pow(10, logHi),
    axisLabel: { color: t.inkSoft, fontSize: 14, formatter: fmtPow10 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
    minorSplitLine: { show: true, lineStyle: { color: t.grid, opacity: 0.45 } },
    minorTick: { show: true },
  },

  yAxis: {
    type: 'value',
    name: RESPONSE,
    nameLocation: 'middle',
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
    {
      type: 'line',
      name: '_ci_base',
      data: ciBase,
      lineStyle: { opacity: 0 },
      areaStyle: { opacity: 0 },
      stack: 'ci',
      symbol: 'none',
      silent: true,
    },
    {
      type: 'line',
      name: '95% CI (' + compounds[0] + ')',
      data: ciWidth,
      lineStyle: { opacity: 0 },
      areaStyle: { color: t.palette[0], opacity: 0.13 },
      stack: 'ci',
      symbol: 'none',
      color: t.palette[0],
      silent: true,
    },
    ...fits.map((fit, i) => curveSeries(fit, t.palette[i], i === 0 ? 'insideStartTop' : 'insideStartBottom')),
    ...compounds.map((name, i) =>
      errorBarSeries(
        data.filter((d) => d[COMPOUND] === name && d[CONC] != null && d[RESPONSE] != null),
        t.palette[i],
        '_eb_' + name,
      ),
    ),
  ],
});
