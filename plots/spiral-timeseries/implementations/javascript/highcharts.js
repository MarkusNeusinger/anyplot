// anyplot.ai
// spiral-timeseries: Spiral Time Series Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants
const DAY_MS = 24 * 3600 * 1000;
const PERIOD_MS = { week: 7 * DAY_MS, month: 30 * DAY_MS, year: 365 * DAY_MS }; // length of one revolution
const RADIUS_MAX = 10;
const AXIS_EXTENT = 11.5;
const RIM_LABEL_RADIUS = 10.8;

// Short helper: color of the Imprint marks ramp (theme stops) at ratio r in 0..1
function rampColor(stops, r) {
  const hex = (h) => [1, 3, 5].map((k) => parseInt(h.slice(k, k + 2), 16));
  const found = stops.findIndex(([p]) => p >= r);
  const i = found === -1 ? stops.length - 1 : Math.max(1, found);
  const [p0, c0] = stops[i - 1];
  const [p1, c1] = stops[i];
  const f = p1 === p0 ? 0 : Math.min(1, Math.max(0, (r - p0) / (p1 - p0)));
  const [a, b] = [hex(c0), hex(c1)];
  return `rgb(${a.map((v, k) => Math.round(v + (b[k] - v) * f)).join(",")})`;
}

// Columns: set these to your data's column names
const DATE = "Timestamp"; // role: date
const VALUE = "Page views"; // role: value
const CYCLE_PERIOD = "Cycle period"; // role: cycle_period

// Data: replace this block with your own records, one object per row
// (website page views every 2 hours over 8 weeks, deterministic LCG)
let seed = 42;
function random() {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
}
const START = Date.UTC(2024, 0, 1); // a Monday
const data = Array.from({ length: 12 * 7 * 8 }, (_, i) => {
  const hourOfDay = (i % 12) * 2;
  const dayOfWeek = Math.floor(i / 12) % 7;
  const weekIndex = Math.floor(i / 84);
  const dailyPattern = 45 * Math.exp(-((hourOfDay - 14) ** 2) / 40); // midday/afternoon peak
  const weekendDip = dayOfWeek >= 5 ? -22 : 14; // lower traffic on Sat/Sun
  const growthTrend = weekIndex * 3.5; // gradual week-over-week growth
  const noise = (random() - 0.5) * 12;
  return {
    [DATE]: new Date(START + i * 2 * 3600 * 1000).toISOString(),
    [VALUE]: Math.max(5, 60 + dailyPattern + weekendDip + growthTrend + noise),
    [CYCLE_PERIOD]: "week",
  };
});

// Plot: reads only data and the constants above
const CYCLE_MS = PERIOD_MS[data[0][CYCLE_PERIOD]] ?? PERIOD_MS.week;
const rows = data
  .filter((d) => d[DATE] != null && d[VALUE] != null)
  .map((d) => ({ time: new Date(d[DATE]).getTime(), value: d[VALUE] }))
  .sort((a, b) => a.time - b.time);
const t0 = rows[0].time;
const span = rows[rows.length - 1].time - t0;
const values = rows.map((r) => r.value);
const minValue = Math.min(...values);
const maxValue = Math.max(...values);
const numCycles = Math.ceil(span / CYCLE_MS);
const daysPerCycle = Math.round(CYCLE_MS / DAY_MS);
const dayNames = Array.from({ length: daysPerCycle }, (_, k) =>
  Highcharts.dateFormat("%a", t0 + k * DAY_MS),
);

// Archimedean spiral: angle = phase within the cycle, radius grows linearly with elapsed time.
const screenAngle = (elapsed) => Math.PI / 2 - (2 * Math.PI * elapsed) / CYCLE_MS; // 12 o'clock, clockwise
const spiralPoints = rows.map((r) => {
  const elapsed = r.time - t0;
  const radius = (RADIUS_MAX * elapsed) / span;
  const a = screenAngle(elapsed);
  const point = {
    x: radius * Math.cos(a),
    y: radius * Math.sin(a),
    time: r.time,
    value: r.value,
    week: Math.floor(elapsed / CYCLE_MS) + 1,
    marker: { fillColor: rampColor(t.seqMarks, (r.value - minValue) / (maxValue - minValue)) },
  };
  // Label the start of each cycle at its own start point, with a page-colored halo.
  if (elapsed % CYCLE_MS === 0) {
    point.name = `Week ${point.week}`;
    point.dataLabels = {
      enabled: true,
      format: "{point.name}",
      // The first cycle starts at the center, where the spiral is tightest: lift its label into the
      // empty space above the center instead of beside it, so it covers no marker.
      ...(elapsed === 0 ? { align: "center", x: 0, y: -22 } : { align: "right", x: -12, y: 2 }),
      style: { color: t.ink, fontSize: "14px", fontWeight: "600", textOutline: `3px ${t.pageBg}` },
    };
  }
  return point;
});

// Radial grid lines: one spoke per day of the cycle, labeled at the rim.
const spokeAngle = (k) => Math.PI / 2 - (2 * Math.PI * k) / daysPerCycle;
const spokeSeries = dayNames.map((_, k) => ({
  type: "line",
  data: [
    [0, 0],
    [RADIUS_MAX * Math.cos(spokeAngle(k)), RADIUS_MAX * Math.sin(spokeAngle(k))],
  ],
  color: t.grid,
  lineWidth: 1,
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
}));
const rimLabels = {
  type: "scatter",
  data: dayNames.map((name, k) => ({
    x: RIM_LABEL_RADIUS * Math.cos(spokeAngle(k)),
    y: RIM_LABEL_RADIUS * Math.sin(spokeAngle(k)),
    name,
  })),
  marker: { enabled: false },
  enableMouseTracking: false,
  showInLegend: false,
  dataLabels: {
    enabled: true,
    format: "{point.name}",
    align: "center",
    verticalAlign: "middle",
    style: { color: t.inkSoft, fontSize: "14px", fontWeight: "600", textOutline: "none" },
  },
};

// Dotted rings mark each completed cycle.
const ringSeries = Array.from({ length: numCycles }, (_, k) => {
  const radius = Math.min(RADIUS_MAX, (RADIUS_MAX * (k + 1) * CYCLE_MS) / span);
  const segments = 96;
  return {
    type: "line",
    data: Array.from({ length: segments + 1 }, (_, s) => [
      radius * Math.cos((2 * Math.PI * s) / segments),
      radius * Math.sin((2 * Math.PI * s) / segments),
    ]),
    color: t.grid,
    lineWidth: 1,
    dashStyle: "Dot",
    marker: { enabled: false },
    enableMouseTracking: false,
    showInLegend: false,
  };
});

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "scatter",
    backgroundColor: "transparent",
    animation: false,
    margin: [90, 90, 90, 90],
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "spiral-timeseries · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `${VALUE} · every 2 hours · ${numCycles} weekly cycles`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { min: -AXIS_EXTENT, max: AXIS_EXTENT, visible: false, startOnTick: false, endOnTick: false },
  yAxis: {
    min: -AXIS_EXTENT,
    max: AXIS_EXTENT,
    visible: false,
    startOnTick: false,
    endOnTick: false,
    title: { text: null },
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    style: { color: t.ink, fontSize: "13px" },
    formatter: function () {
      const p = this.point;
      return (
        `Week ${p.week}, ${Highcharts.dateFormat("%a %H:%M", p.time)}<br/>` +
        `<b>${Math.round(p.value)}</b> ${VALUE.toLowerCase()}`
      );
    },
  },
  plotOptions: {
    series: { animation: false },
    line: { enableMouseTracking: false },
  },
  series: [
    ...ringSeries,
    ...spokeSeries,
    {
      name: "Spiral path",
      type: "line",
      data: spiralPoints.map((p) => [p.x, p.y]),
      color: t.inkSoft,
      opacity: 0.35,
      lineWidth: 2,
      marker: { enabled: false },
      enableMouseTracking: false,
      showInLegend: false,
    },
    {
      name: VALUE,
      type: "scatter",
      data: spiralPoints,
      marker: { radius: 4, symbol: "circle", lineWidth: 0 },
      showInLegend: false,
    },
    rimLabels,
  ],
});

// Color bar: the core bundle has no colorAxis module, so the Imprint marks ramp
// is drawn with the SVG renderer, with round-step ticks under the gradient.
const barWidth = 240;
const barHeight = 16;
const barX = chart.chartWidth - barWidth - 50;
const barY = chart.chartHeight - 70;
const rawStep = (maxValue - minValue) / 5;
const mag = 10 ** Math.floor(Math.log10(rawStep));
const step = [1, 2, 2.5, 5, 10].find((m) => m * mag >= rawStep) * mag;
const ticks = [];
for (let v = Math.ceil(minValue / step) * step; v <= maxValue; v += step) ticks.push(v);

chart.renderer
  .text(VALUE, barX, barY - 10)
  .css({ color: t.inkSoft, fontSize: "14px" })
  .add();
chart.renderer
  .rect(barX, barY, barWidth, barHeight, 0)
  .attr({
    fill: { linearGradient: { x1: 0, y1: 0, x2: 1, y2: 0 }, stops: t.seqMarks },
    stroke: t.inkSoft,
    "stroke-width": 1,
  })
  .add();
ticks.forEach((v) => {
  const x = barX + (barWidth * (v - minValue)) / (maxValue - minValue);
  chart.renderer
    .path(["M", x, barY + barHeight, "L", x, barY + barHeight + 5])
    .attr({ stroke: t.inkSoft, "stroke-width": 1 })
    .add();
  chart.renderer
    .text(`${Math.round(v)}`, x, barY + barHeight + 22)
    .attr({ align: "center" })
    .css({ color: t.inkSoft, fontSize: "14px" })
    .add();
});
