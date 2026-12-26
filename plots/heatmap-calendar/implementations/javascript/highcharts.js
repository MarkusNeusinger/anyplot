// anyplot.ai
// heatmap-calendar: Basic Calendar Heatmap
// Library: highcharts 13.1.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-26

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DAY = "Date"; // role: date
const VISITS = "Visits / day"; // role: value

// Data: daily website visits for 2022-2023 (weekday traffic above weekend,
// a seasonal swell, and a data-collection outage in August 2023 as null)
const data = (() => {
  let seed = 42;
  const rand = () => {
    seed = (seed * 1103515245 + 12345) % 2147483648;
    return seed / 2147483648;
  };
  const start = Date.UTC(2022, 0, 1);
  const rows = [];
  for (let i = 0; i < 730; i++) {
    const date = new Date(start + i * 86400000);
    const weekday = (date.getUTCDay() + 6) % 7;
    const outage = i >= 580 && i < 592;
    const seasonal = 1 + 0.35 * Math.sin(((i % 365) / 365) * 2 * Math.PI + 1.2);
    const visits = Math.round(220 * (weekday < 5 ? 1.3 : 0.6) * seasonal * (0.75 + rand() * 0.5));
    rows.push({ [DAY]: date.toISOString().slice(0, 10), [VISITS]: outage ? null : visits });
  }
  return rows;
})();

// Plot: reads only data and the constants above
const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const BLOCK_GAP = 11; // rows between the two year blocks hold the month labels

const years = [...new Set(data.map((d) => new Date(d[DAY]).getUTCFullYear()))];
const cells = [];
const missingCells = [];
const monthMarks = [];
data.forEach((d) => {
  const date = new Date(d[DAY]);
  const block = years.indexOf(date.getUTCFullYear());
  const jan1 = new Date(Date.UTC(date.getUTCFullYear(), 0, 1));
  const week = Math.floor((Math.round((date - jan1) / 86400000) + (jan1.getUTCDay() + 6) % 7) / 7);
  const row = ((date.getUTCDay() + 6) % 7) + block * BLOCK_GAP;
  if (d[VISITS] == null) missingCells.push({ x: week, y: row, date: d[DAY] });
  else cells.push({ x: week, y: row, value: d[VISITS], date: d[DAY] });
  if (date.getUTCDate() === 1) monthMarks.push({ x: week, block, label: MONTHS[date.getUTCMonth()] });
});
// The month the data begin in is named too when the first day is not a 1st and there is room
if (new Date(data[0][DAY]).getUTCDate() !== 1) {
  const d0 = new Date(data[0][DAY]);
  const jan1 = new Date(Date.UTC(d0.getUTCFullYear(), 0, 1));
  const w0 = Math.floor((Math.round((d0 - jan1) / 86400000) + ((jan1.getUTCDay() + 6) % 7)) / 7);
  const next = monthMarks.find((m) => m.block === 0);
  if (!next || next.x - w0 >= 3) monthMarks.unshift({ x: w0, block: 0, label: MONTHS[d0.getUTCMonth()] });
}
const weekCount = Math.max(...cells.map((c) => c.x), ...missingCells.map((c) => c.x)) + 1;
const peak = cells.reduce((best, c) => (c.value > best.value ? c : best), cells[0]);
const busiest = cells.filter((c) => c.value === peak.value);
const fmtDate = (iso) =>
  new Date(iso).toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });
const fmtLong = (iso) =>
  new Date(iso).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });

// Fill of one cell: linear interpolation along the Imprint field stops
const lo = Math.min(...cells.map((c) => c.value));
const hi = peak.value;
const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
function rampColor(v) {
  const f = (v - lo) / (hi - lo);
  const k = Math.max(1, t.seqFields.findIndex((s) => s[0] >= f));
  const [p0, c0] = t.seqFields[k - 1];
  const [p1, c1] = t.seqFields[k];
  const u = Math.min(1, Math.max(0, (f - p0) / (p1 - p0)));
  const a = hex(c0);
  const b = hex(c1);
  return `rgb(${a.map((x, i) => Math.round(x + (b[i] - x) * u)).join(",")})`;
}
cells.forEach((c) => {
  c.color = rampColor(c.value);
});

// Frame in the title's color with a thin page-colored gap inside, drawn on renderer r
const frame = (r, fx, fy, size) => {
  r.rect(fx - size / 2, fy - size / 2, size, size, 2)
    .attr({ fill: "none", stroke: t.ink, "stroke-width": 2, zIndex: 5 })
    .css({ pointerEvents: "none" })
    .add();
  r.rect(fx - size / 2 + 2.5, fy - size / 2 + 2.5, size - 5, size - 5, 1)
    .attr({ fill: "none", stroke: t.pageBg, "stroke-width": 1.5, zIndex: 5 })
    .css({ pointerEvents: "none" })
    .add();
};

const PLOT_ROWS =BLOCK_GAP * (years.length - 1) + 7;
const MARGIN_TOP = 140;
const PLOT_HEIGHT = 500;

Highcharts.chart(
  "container",
  {
    palette: { colorScheme: t.theme },
    chart: {
      type: "scatter",
      backgroundColor: "transparent",
      animation: false,
      style: { fontFamily: "inherit" },
      marginLeft: 110,
      marginRight: 40,
      marginTop: MARGIN_TOP,
      marginBottom: 900 - MARGIN_TOP - PLOT_HEIGHT,
    },
    credits: { enabled: false },
    colors: t.palette,
    title: {
      text: "heatmap-calendar · javascript · highcharts · anyplot.ai",
      align: "left",
      style: { color: t.ink, fontSize: "24px", fontWeight: "600" },
    },
    subtitle: {
      text: "Daily website visits, 2022–2023 — the August 2023 outage shows as grey cells",
      align: "left",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    xAxis: {
      min: -0.7,
      max: weekCount - 0.3,
      startOnTick: false,
      endOnTick: false,
      lineWidth: 0,
      gridLineWidth: 0,
      tickWidth: 0,
      labels: { enabled: false },
    },
    yAxis: {
      title: { text: null },
      min: -0.5,
      max: PLOT_ROWS - 0.5,
      startOnTick: false,
      endOnTick: false,
      tickPositions: years.flatMap((_, b) => WEEKDAYS.map((__, i) => i + b * BLOCK_GAP)),
      reversed: true,
      lineWidth: 0,
      gridLineWidth: 0,
      tickWidth: 0,
      labels: {
        style: { color: t.inkSoft, fontSize: "15px" },
        formatter() {
          return WEEKDAYS[this.value % BLOCK_GAP];
        },
      },
    },
    legend: { enabled: false },
    tooltip: {
      useHTML: false,
      backgroundColor: t.elevatedBg,
      borderColor: t.inkSoft,
      borderRadius: 4,
      style: { color: t.ink, fontSize: "14px" },
      formatter() {
        const p = this.point;
        return p.value == null ? `${fmtDate(p.date)}: no data` : `${fmtDate(p.date)}: ${p.value} visits`;
      },
    },
    plotOptions: {
      series: { animation: false },
      scatter: {
        marker: { symbol: "square", radius: 12.5, lineWidth: 0, states: { hover: { enabled: false } } },
      },
    },
    series: [
      { name: VISITS, data: cells, showInLegend: false },
      { name: "No data", data: missingCells, color: t.grid, showInLegend: false },
    ],
  },
  function (chart) {
    const r = chart.renderer;
    // Year headings and month labels, aligned with each month's first day.
    years.forEach((year, b) => {
      const rowY = chart.yAxis[0].toPixels(b * BLOCK_GAP, false) - 28;
      r.text(String(year), chart.plotLeft - 100, rowY)
        .css({ color: t.ink, fontSize: "17px", fontWeight: "700" })
        .add();
    });
    monthMarks.forEach((m) => {
      const px = chart.xAxis[0].toPixels(m.x, false) - 12;
      const py = chart.yAxis[0].toPixels(m.block * BLOCK_GAP, false) - 28;
      r.text(m.label, px, py).css({ color: t.inkSoft, fontSize: "15px" }).add();
    });
    // Continuous colour scale
    const gx = chart.plotLeft;
    const sy = chart.plotTop + chart.plotHeight + 85;
    const barW = 480;
    r.text(VISITS, gx, sy - 14).css({ color: t.inkSoft, fontSize: "17px", fontWeight: "600" }).add();
    r.rect(gx, sy, barW, 22, 3)
      .attr({ fill: { linearGradient: { x1: 0, y1: 0, x2: 1, y2: 0 }, stops: t.seqFields } })
      .add();
    // Value ticks: both ends plus the round hundreds between them
    const tickValues = [lo, ...[100, 200, 300, 400].filter((v) => v > lo + 20 && v < hi - 20), hi];
    tickValues.forEach((v) => {
      const tx = gx + (barW * (v - lo)) / (hi - lo);
      r.path(["M", tx, sy + 22, "L", tx, sy + 29]).attr({ stroke: t.inkSoft, "stroke-width": 1.5 }).add();
      r.text(String(v), tx, sy + 48).attr({ align: "center" }).css({ color: t.inkSoft, fontSize: "15px" }).add();
    });
    // "No data" swatch beside the colour scale
    const sx = gx + barW + 50;
    r.rect(sx, sy, 22, 22, 2).attr({ fill: t.grid }).add();
    r.text("No data", sx + 32, sy + 17).css({ color: t.inkSoft, fontSize: "15px" }).add();
    // Busiest day(s): a frame in the title's color with a thin page-colored gap inside
    const half = 12.5;
    busiest.forEach((c) => {
      frame(r, chart.xAxis[0].toPixels(c.x, false), chart.yAxis[0].toPixels(c.y, false), half * 2);
    });
    // Key entry for the framed tile, right of "No data"
    const kx = sx + 120;
    r.rect(kx, sy, 22, 22, 2).attr({ fill: rampColor(peak.value) }).add();
    frame(r, kx + 11, sy + 11, 24);
    const names = busiest.map((c) => fmtLong(c.date)).join(" and ");
    r.text(`Busiest day${busiest.length > 1 ? "s" : ""}: ${peak.value} visits, ${names}`, kx + 38, sy + 17)
      .css({ color: t.inkSoft, fontSize: "15px" })
      .add();
  }
);
