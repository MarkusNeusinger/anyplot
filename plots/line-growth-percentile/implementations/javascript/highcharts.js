// anyplot.ai
// line-growth-percentile: Pediatric Growth Chart with Percentile Curves
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const PAGE_BG = t.pageBg;

// Columns: set these to your data's column names
const AGE = 'Age (months)';  // role: age_months
const MEASUREMENT = 'Weight (kg)';  // role: measurement
const PERCENTILES = ['Percentile 3', 'Percentile 10', 'Percentile 25', 'Percentile 50', 'Percentile 75', 'Percentile 90', 'Percentile 97'];  // role: percentile_
const PATIENT_AGE = 'Patient age (months)';  // role: patient_age
const PATIENT_VALUE = 'Patient weight (kg)';  // role: patient_value

// Data: WHO-style boys weight-for-age reference percentiles (kg, approximate), one row
// per age, with the patient's well-child visit weights where a visit took place
// columns: age, P3, P10, P25, P50, P75, P90, P97, patient weight
const table = [
  [0,  2.5,  2.8,  3.1,  3.4,  3.7,  4.1,  4.5, 3.6],
  [3,  5.0,  5.4,  5.8,  6.4,  6.9,  7.5,  8.0, 6.8],
  [6,  6.4,  6.9,  7.4,  7.9,  8.6,  9.2,  9.8, 8.3],
  [9,  7.2,  7.8,  8.4,  9.0,  9.7, 10.5, 11.1, 9.5],
  [12, 7.7,  8.3,  9.0,  9.7, 10.5, 11.2, 12.0, 10.7],
  [15, 8.2,  8.9,  9.6, 10.3, 11.1, 12.0, 12.8, null],
  [18, 8.7,  9.4, 10.1, 10.9, 11.8, 12.7, 13.7, 11.8],
  [21, 9.1,  9.9, 10.6, 11.5, 12.4, 13.4, 14.4, null],
  [24, 9.5, 10.3, 11.1, 12.0, 13.0, 14.0, 15.0, 13.1],
  [27, 9.8, 10.6, 11.5, 12.5, 13.5, 14.7, 15.8, null],
  [30, 10.1, 11.0, 11.9, 12.9, 14.0, 15.2, 16.4, null],
  [33, 10.4, 11.3, 12.3, 13.4, 14.5, 15.8, 17.0, null],
  [36, 10.7, 11.6, 12.7, 13.9, 15.1, 16.4, 17.7, 15.4],
];
const data = table.map(([age, ...rest]) => {
  const patient = rest.pop();
  return {
    [AGE]: age,
    ...Object.fromEntries(PERCENTILES.map((name, i) => [name, rest[i]])),
    [PATIENT_AGE]: patient == null ? null : age,
    [PATIENT_VALUE]: patient,
  };
});

// Plot
const ages = data.map((d) => d[AGE]);
const [p3, p10, p25, p50, p75, p90, p97] = PERCENTILES.map((name) => data.map((d) => d[name]));

// Stacked deltas: each band fills between adjacent percentile curves
const delta = (hi, lo) => hi.map((v, i) => +(v - lo[i]).toFixed(2));

// Patient trajectory as [category index, weight] pairs
const patientData = data
  .map((d, i) => [i, d[PATIENT_VALUE]])
  .filter(([, w]) => w != null);

// Title with font scaling: 83 chars → 22 × 67/83 ≈ 18px
const title = 'Boys Weight 0–36 mo · line-growth-percentile · javascript · highcharts · anyplot.ai';
const titleFontSize = Math.max(16, Math.round(22 * 67 / title.length)) + 'px';

// Imprint blue (#4467A3) at varying alpha for graduated band fills
const bandFill = (alpha) => `rgba(68,103,163,${alpha})`;
const BLUE = '#4467A3';

// Right-margin data label for the last age tick only (for curve series)
const rightLabel = (lbl, bold) => ({
  enabled: true,
  formatter: function () { return this.point.index === ages.length - 1 ? lbl : null; },
  align: 'left',
  x: 8,
  y: 4,
  allowOverlap: true,
  crop: false,
  overflow: 'allow',
  style: {
    color: bold ? t.ink : t.inkSoft,
    fontSize: bold ? '13px' : '12px',
    fontWeight: bold ? '700' : 'normal',
    textOutline: 'none',
  },
});

// Stacked area bands (fills only — no lines, no labels)
const bandSeries = [
  { name: 'base',    data: p3,               fill: 'rgba(0,0,0,0)' },  // transparent, so the grid runs unbroken below P3
  { name: 'P3-P10',  data: delta(p10, p3),   fill: bandFill(0.5)  },
  { name: 'P10-P25', data: delta(p25, p10),  fill: bandFill(0.32) },
  { name: 'P25-P50', data: delta(p50, p25),  fill: bandFill(0.14) },
  { name: 'P50-P75', data: delta(p75, p50),  fill: bandFill(0.14) },
  { name: 'P75-P90', data: delta(p90, p75),  fill: bandFill(0.32) },
  { name: 'P90-P97', data: delta(p97, p90),  fill: bandFill(0.5)  },
].reverse().map(s => ({  // Highcharts stacks area series last-on-bottom, so reverse puts the base lowest
  type: 'areaspline',
  name: s.name,
  data: s.data,
  fillColor: s.fill,
  lineWidth: 0,
  marker: { enabled: false },
  animation: false,
  enableMouseTracking: false,
  showInLegend: false,
  dataLabels: { enabled: false },
}));

// Non-stacked percentile curves — provide actual y-positions for the reference lines and labels
const curves = [
  { key: 'P3',  vals: p3,  lw: 1,   color: bandFill(0.45), bold: false },
  { key: 'P10', vals: p10, lw: 1,   color: bandFill(0.50), bold: false },
  { key: 'P25', vals: p25, lw: 1,   color: bandFill(0.55), bold: false },
  { key: 'P50', vals: p50, lw: 2.5, color: BLUE,           bold: true  },
  { key: 'P75', vals: p75, lw: 1,   color: bandFill(0.55), bold: false },
  { key: 'P90', vals: p90, lw: 1,   color: bandFill(0.50), bold: false },
  { key: 'P97', vals: p97, lw: 1,   color: bandFill(0.45), bold: false },
];

const curveSeries = curves.map(c => ({
  type: 'spline',
  name: c.key === 'P50' ? 'Median (P50)' : c.key,
  data: c.vals,   // raw values on the y-axis — not stacked
  showInLegend: c.key === 'P50',
  color: c.color,
  lineWidth: c.lw,
  marker: { enabled: false },
  animation: false,
  enableMouseTracking: c.key === 'P50',
  dataLabels: rightLabel(c.key, c.bold),
}));

Highcharts.chart('container', {
  palette: { colorScheme: t.theme },
  colors: t.palette,
  chart: {
    plotBorderWidth: 0,
    backgroundColor: 'transparent',
    animation: false,
    marginRight: 58,
    style: { fontFamily: 'inherit' },
  },
  credits: { enabled: false },
  title: {
    text: title,
    style: { color: t.ink, fontSize: titleFontSize, fontWeight: '600' },
  },
  xAxis: {
    categories: ages.map(String),
    title: { text: AGE, style: { color: t.inkSoft, fontSize: '16px' } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: '14px' } },
  },
  yAxis: {
    min: Math.floor(Math.min(...p3)),
    title: { text: MEASUREMENT, style: { color: t.inkSoft, fontSize: '16px' } },
    gridLineColor: t.grid,
    lineColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: '14px' } },
  },
  plotOptions: {
    areaspline: {
      stacking: 'normal',
      animation: false,
    },
    spline: {
      animation: false,
    },
    series: { animation: false },
  },
  legend: {
    enabled: true,
    floating: true,
    layout: 'horizontal',
    align: 'left',
    verticalAlign: 'top',
    x: 90,
    y: 40,
    symbolWidth: 48,
    itemDistance: 40,
    backgroundColor: 'transparent',
    borderWidth: 0,
    itemStyle: { color: t.ink, fontSize: '16px', fontWeight: 'normal' },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    backgroundColor: t.elevatedBg,
    style: { color: t.ink, fontSize: '14px' },
    formatter: function () {
      return `<b>${this.series.name}</b><br/>Age: ${ages[this.point.x ?? this.point.index]} months<br/>Weight: ${this.y} kg`;
    },
  },
  series: [
    // Band fills (stacked areaspline) — drawn first so curves overlay on top
    ...bandSeries,
    // Reference curves (non-stacked spline) — drawn at actual percentile y-values
    ...curveSeries,
    // Individual patient trajectory — Imprint brand green (#009E73) as contrasting series
    {
      type: 'spline',
      name: 'Patient weight',
      data: patientData,
      color: t.palette[0],
      lineWidth: 2.5,
      zIndex: 10,
      animation: false,
      enableMouseTracking: true,
      showInLegend: true,
      marker: {
        enabled: true,
        radius: 6,
        fillColor: t.palette[0],
        lineWidth: 2,
        lineColor: PAGE_BG,
      },
    },
  ],
});
