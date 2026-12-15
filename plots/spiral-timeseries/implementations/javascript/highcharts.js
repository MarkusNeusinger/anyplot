// anyplot.ai
// spiral-timeseries: Spiral Time Series Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "date"; // role: date
const VALUE = "Page views"; // role: value
const CYCLE = "cycle_period"; // role: cycle_period

// Data: replace this block with your own records, one object per row
// Website page views every 2 hours over 8 weeks (Imprint scenario: weekly seasonality + growth).
let seed = 42;
const random = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const data = Array.from({ length: 12 * 7 * 8 }, (_, i) => {
  const hourOfDay = (i % 12) * 2;
  const dayOfWeek = Math.floor(i / 12) % 7;
  const weekIndex = Math.floor(i / 84);
  const dailyPattern = 45 * Math.exp(-((hourOfDay - 14) ** 2) / 40); // midday/afternoon peak
  const weekendDip = dayOfWeek >= 5 ? -22 : 14; // lower traffic on Sat/Sun
  const growthTrend = weekIndex * 3.5; // gradual week-over-week growth
  const noise = (random() - 0.5) * 12;
  return {
    [DATE]: new Date(Date.UTC(2024, 0, 1) + i * 2 * 3600 * 1000).toISOString(), // 2024-01-01 is a Monday
    [VALUE]: Math.round(Math.max(5, 60 + dailyPattern + weekendDip + growthTrend + noise)),
    [CYCLE]: "week",
  };
});

// Plot: reads only data and the constants above
// Cycle geometry: one revolution = one cycle period, subdivided for the radial grid
const DAY_MS = 86400000;
const CYCLES = {
  week: { ms: 7 * DAY_MS, divisions: 7, label: (d) => d.toLocaleDateString("en-US", { weekday: "short", timeZone: "UTC" }) },
  year: { ms: 365.25 * DAY_MS, divisions: 12, label: (d) => d.toLocaleDateString("en-US", { month: "short", timeZone: "UTC" }) },
};
const cycleName = data[0][CYCLE];
const cycle = CYCLES[cycleName] ?? CYCLES.week; // unknown period names fall back to a weekly revolution
const times = data.map((d) => Date.parse(d[DATE]));
const startTime = times[0];
const numCycles = Math.ceil((times[times.length - 1] - startTime + 1) / cycle.ms);
const values = data.map((d) => d[VALUE]);
const minValue = Math.min(...values);
const maxValue = Math.max(...values);

// Archimedean spiral: radius grows linearly with elapsed time, earliest data at the center
const RADIUS_MAX = 10;
const AXIS_EXTENT = 11.5;
const toXY = (angle, radius) => [radius * Math.sin(angle), radius * Math.cos(angle)]; // 12 o'clock, clockwise

// Color for a value on the Imprint marks ramp (stops are [position, hex])
const rampColor = (ratio) => {
  const stops = t.seqMarks;
  const hi = Math.max(1, stops.findIndex(([pos]) => pos >= ratio));
  const [p0, c0] = stops[hi - 1];
  const [p1, c1] = stops[hi];
  const k = Math.min(1, Math.max(0, (ratio - p0) / (p1 - p0)));
  const rgb = (hex, s) => parseInt(hex.slice(s, s + 2), 16);
  const mix = (s) => Math.round(rgb(c0, s) + (rgb(c1, s) - rgb(c0, s)) * k);
  return `rgb(${mix(1)},${mix(3)},${mix(5)})`;
};

const cycleOf = times.map((ms) => Math.floor((ms - startTime) / cycle.ms));
const cycleTitle = cycleName.charAt(0).toUpperCase() + cycleName.slice(1);
const spiralPoints = data.map((d, i) => {
  const elapsed = (times[i] - startTime) / cycle.ms;
  const [x, y] = toXY(2 * Math.PI * elapsed, (RADIUS_MAX * elapsed) / numCycles);
  const point = {
    x,
    y,
    value: d[VALUE],
    when: new Date(times[i]).toLocaleString("en-US", { weekday: "short", hour: "2-digit", minute: "2-digit", hour12: false, timeZone: "UTC" }),
    cycleNumber: cycleOf[i] + 1,
    marker: { fillColor: rampColor((d[VALUE] - minValue) / (maxValue - minValue)) },
  };
  if (i === 0 || cycleOf[i] !== cycleOf[i - 1]) {
    // Label the start of each cycle (top spoke, where every cycle begins)
    point.dataLabels = {
      enabled: true,
      format: `${cycleTitle} ${cycleOf[i] + 1}`,
      align: "left",
      x: -2,
      y: -22,
      style: { color: t.inkSoft, fontSize: "14px", fontWeight: "600", textOutline: `3px ${t.pageBg}` },
    };
  }
  return point;
});

// Radial grid: one spoke per subdivision of a cycle, labeled around the rim
const spokeAngles = Array.from({ length: cycle.divisions }, (_, k) => (2 * Math.PI * k) / cycle.divisions);
const gridStyle = { color: t.grid, lineWidth: 1, marker: { enabled: false }, enableMouseTracking: false, showInLegend: false };
const spokeSeries = spokeAngles.map((angle) => ({ type: "line", data: [[0, 0], toXY(angle, RADIUS_MAX)], ...gridStyle }));
const rimLabels = {
  type: "scatter",
  data: spokeAngles.map((angle, k) => ({
    x: toXY(angle, RADIUS_MAX * 1.07)[0],
    y: toXY(angle, RADIUS_MAX * 1.07)[1],
    name: cycle.label(new Date(startTime + (k * cycle.ms) / cycle.divisions)),
  })),
  marker: { enabled: false },
  dataLabels: { enabled: true, format: "{point.name}", style: { color: t.inkSoft, fontSize: "14px", fontWeight: "500", textOutline: "none" } },
  enableMouseTracking: false,
  showInLegend: false,
};

// Concentric rings mark each completed cycle
const ringSeries = Array.from({ length: numCycles }, (_, k) => ({
  type: "line",
  data: Array.from({ length: 97 }, (__, s) => toXY((2 * Math.PI * s) / 96, (RADIUS_MAX * (k + 1)) / numCycles)),
  dashStyle: "Dot",
  ...gridStyle,
}));

const chart = Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { type: "scatter", backgroundColor: "transparent", animation: false, margin: [90, 90, 90, 90], style: { fontFamily: "inherit" } },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "spiral-timeseries · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: `${VALUE} · every 2 hours · ${numCycles} ${cycleName}ly cycles`,
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: { min: -AXIS_EXTENT, max: AXIS_EXTENT, visible: false, startOnTick: false, endOnTick: false },
  yAxis: { min: -AXIS_EXTENT, max: AXIS_EXTENT, visible: false, startOnTick: false, endOnTick: false, title: { text: null } },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.inkSoft,
    style: { color: t.ink, fontSize: "13px" },
    formatter: function () {
      return `${cycleTitle} ${this.point.cycleNumber}, ${this.point.when}<br/><b>${this.point.value}</b> ${VALUE}`;
    },
  },
  plotOptions: { series: { animation: false }, line: { enableMouseTracking: false, cropThreshold: Infinity } },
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
    { name: VALUE, type: "scatter", data: spiralPoints, marker: { radius: 4, symbol: "circle", lineWidth: 0 }, showInLegend: false },
    rimLabels,
  ],
});

// Manual color bar: the core Highcharts bundle has no colorAxis, so the Imprint
// marks ramp is drawn with the SVG renderer
const barWidth = 220;
const barHeight = 16;
const barX = chart.chartWidth - barWidth - 50;
const barY = chart.chartHeight - 68;

chart.renderer.text(VALUE, barX, barY - 10).css({ color: t.inkSoft, fontSize: "13px" }).add();
chart.renderer
  .rect(barX, barY, barWidth, barHeight, 0)
  .attr({
    fill: { linearGradient: { x1: 0, y1: 0, x2: 1, y2: 0 }, stops: t.seqMarks },
    stroke: t.inkSoft,
    "stroke-width": 1,
  })
  .add();
chart.renderer.text(`${minValue}`, barX, barY + barHeight + 20).css({ color: t.inkSoft, fontSize: "12px" }).add();
chart.renderer.text(`${maxValue}`, barX + barWidth - 20, barY + barHeight + 20).css({ color: t.inkSoft, fontSize: "12px" }).add();
