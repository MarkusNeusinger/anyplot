// anyplot.ai
// calibration-beer-lambert: Beer-Lambert Calibration Curve
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CONC = "Concentration (mg/L)";  // role: concentration
const ABS = "Absorbance";  // role: absorbance

// Data: replace this block with your own records, one object per row
// UV-Vis spectrophotometry standards for a dye solution at 520 nm
const data = [
  { [CONC]: 0,   [ABS]: 0.002 },
  { [CONC]: 0.5, [ABS]: 0.124 },
  { [CONC]: 1.0, [ABS]: 0.253 },
  { [CONC]: 1.5, [ABS]: 0.371 },
  { [CONC]: 2.0, [ABS]: 0.496 },
  { [CONC]: 2.5, [ABS]: 0.628 },
  { [CONC]: 3.0, [ABS]: 0.742 },
  { [CONC]: 3.5, [ABS]: 0.881 },
];

// Plot
const rows = data.filter((d) => d[CONC] != null && d[ABS] != null);
const stdConc = rows.map((d) => d[CONC]);
const stdAbs = rows.map((d) => d[ABS]);
const n = stdConc.length;

// Linear regression: A = m·c + b (Beer-Lambert law)
const xMean = stdConc.reduce((s, v) => s + v, 0) / n;
const yMean = stdAbs.reduce((s, v) => s + v, 0) / n;
const Sxx = stdConc.reduce((s, x) => s + (x - xMean) ** 2, 0);
const Sxy = stdConc.reduce((s, x, i) => s + (x - xMean) * (stdAbs[i] - yMean), 0);
const slope = Sxy / Sxx;
const intercept = yMean - slope * xMean;
const SStot = stdAbs.reduce((s, y) => s + (y - yMean) ** 2, 0);
const SSres = stdConc.reduce((s, x, i) => s + (stdAbs[i] - (slope * x + intercept)) ** 2, 0);
const r2 = 1 - SSres / SStot;
const se = Math.sqrt(SSres / (n - 2));
// t_{0.975} by degrees of freedom (n - 2), normal limit beyond the table
const tTable = [12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201, 2.179, 2.160, 2.145, 2.131];
const tCrit = tTable[n - 3] ?? 1.96;

// Regression line + 95% prediction interval over the concentration range
const xMax = Math.max(...stdConc);
const yMax = Math.max(...stdAbs);
const nFit = 71;
const xFit = Array.from({ length: nFit }, (_, i) => (i * xMax) / (nFit - 1));
const piHalf = xFit.map((x) => tCrit * se * Math.sqrt(1 + 1 / n + (x - xMean) ** 2 / Sxx));
const regLine = xFit.map((x) => [x, slope * x + intercept]);
const piUpper = xFit.map((x, i) => [x, slope * x + intercept + piHalf[i]]);
const piLower = xFit.map((x, i) => [x, slope * x + intercept - piHalf[i]]);

// Unknown sample: absorbance of a measured sample at ~66% of the highest standard
const unknownAbs = 0.65834 * yMax;
const unknownConc = (unknownAbs - intercept) / slope;

const bandColor = 'rgba(0,158,115,0.18)';

// Equation annotation strings
const signStr = intercept >= 0 ? `+ ${intercept.toFixed(4)}` : `− ${Math.abs(intercept).toFixed(4)}`;
const eqText  = `A = ${slope.toFixed(4)} · c  ${signStr}`;
const r2Text  = `R² = ${r2.toFixed(4)}`;

const chart = echarts.init(document.getElementById("container"));

// Base option (PI dashed boundary lines + data series)
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: 'transparent',
  title: {
    text: 'calibration-beer-lambert · javascript · echarts · anyplot.ai',
    left: 'center',
    top: 22,
    textStyle: { color: t.ink, fontSize: 22, fontWeight: 'bold' }
  },
  legend: {
    data: [
      'Calibration Standards',
      { name: 'Linear Fit', icon: 'path://M0,0 L40,0 L40,3 L0,3 Z', itemStyle: { color: t.palette[0], borderWidth: 0 } },
      { name: '95% Prediction Interval', icon: 'rect', itemStyle: { color: bandColor, borderColor: t.palette[0], borderWidth: 1.5, borderType: 'dashed' } },
      'Unknown Sample'
    ],
    bottom: 22,
    itemGap: 32,
    itemWidth: 30,
    textStyle: { color: t.inkSoft, fontSize: 16 }
  },
  grid: { left: 110, right: 70, top: 90, bottom: 140 },
  xAxis: {
    type: 'value',
    name: CONC,
    nameLocation: 'middle',
    nameGap: 46,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: Math.round(-0.02857 * xMax * 1e3) / 1e3,
    max: Math.round(1.05714 * xMax * 1e3) / 1e3,
    axisLabel: { color: t.inkSoft, fontSize: 14, showMinLabel: false, showMaxLabel: false },
    axisLine:  { show: true, onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick:  { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } }
  },
  yAxis: {
    type: 'value',
    name: ABS,
    nameLocation: 'middle',
    nameGap: 62,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    min: -0.0227 * yMax,
    max: 1.1578 * yMax,
    axisLabel: { color: t.inkSoft, fontSize: 14, showMinLabel: false, showMaxLabel: false },
    axisLine:  { show: true, onZero: false, lineStyle: { color: t.inkSoft } },
    axisTick:  { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } }
  },
  series: [
    // PI upper boundary (dashed line, defines the legend entry)
    {
      name: '95% Prediction Interval',
      type: 'line',
      data: piUpper,
      lineStyle: { color: t.palette[0], width: 1.5, type: 'dashed', opacity: 0.55 },
      symbol: 'none',
      silent: true,
      z: 2
    },
    // PI lower boundary (dashed line, shares legend entry via same name)
    {
      name: '95% Prediction Interval',
      type: 'line',
      data: piLower,
      lineStyle: { color: t.palette[0], width: 1.5, type: 'dashed', opacity: 0.55 },
      symbol: 'none',
      silent: true,
      z: 2
    },
    // Regression line
    {
      name: 'Linear Fit',
      type: 'line',
      data: regLine,
      color: t.palette[0],
      lineStyle: { color: t.palette[0], width: 3 },
      symbol: 'none',
      z: 3
    },
    // Calibration standard points
    {
      name: 'Calibration Standards',
      type: 'scatter',
      data: stdConc.map((c, i) => [c, stdAbs[i]]),
      symbolSize: 18,
      itemStyle: { color: t.palette[0], borderColor: t.pageBg, borderWidth: 2 },
      z: 4
    },
    // Unknown sample with dashed guide lines to axes
    {
      name: 'Unknown Sample',
      type: 'scatter',
      data: [[unknownConc, unknownAbs]],
      symbol: 'diamond',
      symbolSize: 22,
      itemStyle: { color: t.palette[3] },
      z: 5,
      markLine: {
        symbol: ['none', 'none'],
        animation: false,
        lineStyle: { type: 'dashed', color: t.inkSoft, width: 1.5, opacity: 0.75 },
        label: { show: false },
        data: [
          [{ coord: [0, unknownAbs] },  { coord: [unknownConc, unknownAbs] }],
          [{ coord: [unknownConc, 0] }, { coord: [unknownConc, unknownAbs] }]
        ]
      }
    }
  ]
});

// Add the PI filled polygon + equation box via convertToPixel (runs after layout is set)
const upperPx = piUpper.map(pt => chart.convertToPixel('grid', pt));
const lowerPx = piLower.map(pt => chart.convertToPixel('grid', pt));
const bandPoly = [...upperPx, ...[...lowerPx].reverse()];

chart.setOption({
  graphic: [
    // PI filled band polygon
    {
      type: 'polygon',
      shape: { points: bandPoly },
      style: { fill: bandColor, stroke: 'none' },
      silent: true,
      z: 1
    },
    // Equation annotation box
    {
      type: 'group',
      left: 122,
      top: 108,
      children: [
        {
          type: 'rect',
          shape: { x: 0, y: 0, width: 248, height: 70, r: 5 },
          style: { fill: t.elevatedBg, stroke: t.grid, lineWidth: 1 }
        },
        {
          type: 'text',
          x: 14,
          y: 14,
          style: { text: eqText, fill: t.ink, fontSize: 15, fontFamily: 'monospace' }
        },
        {
          type: 'text',
          x: 14,
          y: 40,
          style: { text: r2Text, fill: t.ink, fontSize: 15, fontFamily: 'monospace' }
        }
      ]
    }
  ]
});
