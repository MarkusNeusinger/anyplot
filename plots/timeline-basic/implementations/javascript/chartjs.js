// anyplot.ai
// timeline-basic: Event Timeline
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const EVENT = "Event"; // role: event
const KIND = "Kind"; // role: category

// Data: the story of an invented lighthouse, one object per event
const data = [
  { [DATE]: "1868-05-14", [EVENT]: "First lamp lit", [KIND]: "Light" },
  { [DATE]: "1870-10-02", [EVENT]: "Keeper's cottage built", [KIND]: "Building" },
  { [DATE]: "1873-02-19", [EVENT]: "Wreck of the Alder Jane", [KIND]: "Storm and rescue" },
  { [DATE]: "1875-09-09", [EVENT]: "Fresnel lens installed", [KIND]: "Light" },
  { [DATE]: "1878-12-04", [EVENT]: "Gale rescue of nine crew", [KIND]: "Storm and rescue" },
  { [DATE]: "1881-04-18", [EVENT]: "Fog bell tower added", [KIND]: "Building" },
  { [DATE]: "1927-06-21", [EVENT]: "Lamp electrified", [KIND]: "Light" },
  { [DATE]: "1956-11-12", [EVENT]: "Lifeboat saves the Selkie", [KIND]: "Storm and rescue" },
  { [DATE]: "1974-03-30", [EVENT]: "Lamp fully automated", [KIND]: "Light" },
  { [DATE]: "1998-08-15", [EVENT]: "Tower restored", [KIND]: "Building" },
  { [DATE]: "2021-07-01", [EVENT]: "Museum opens", [KIND]: "Building" },
];

// Plot: reads only data and the constants above
const YEAR_MS = 365.25 * 86_400_000;
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const NAME_FONT = "700 18px sans-serif";
const DATE_FONT = "15px sans-serif";
const NAME_H = 23;
const BLOCK_H = NAME_H + 19;
const GAP = 14; // clear distance between a marker row and its first label, and between neighbours
const MAX_LEVEL = 6; // beyond this the label stays at the last level
const TICK_ROW = 84; // room under the lowest labels for the year marks, labels and title

const dated = data
  .filter((d) => d[DATE] != null)
  .sort((a, b) => new Date(a[DATE]).getTime() - new Date(b[DATE]).getTime());
const kinds = [...new Set(dated.map((d) => d[KIND]))];
const points = dated.map((row) => {
  const when = new Date(row[DATE]);
  const month = MONTHS[when.getUTCMonth()];
  return {
    x: when.getTime(),
    y: 0,
    event: row[EVENT],
    kind: row[KIND],
    dateLabel: `${month} ${when.getUTCFullYear()}`,
    fullDate: `${when.getUTCDate()} ${month} ${when.getUTCFullYear()}`,
  };
});

const times = points.map((p) => p.x);
const pad = Math.max((Math.max(...times) - Math.min(...times)) * 0.05, 5 * YEAR_MS);
const xMin = Math.min(...times) - pad;
const xMax = Math.max(...times) + pad;

// Round years, about 8 to 10 of them, as UTC January firsts
const yearStep = [1, 2, 5, 10, 20, 25, 50, 100, 200, 500].find((s) => (xMax - xMin) / YEAR_MS / s <= 10);
const yearTicks = [];
for (let y = Math.ceil((new Date(xMin).getUTCFullYear() - 1) / yearStep) * yearStep; ; y += yearStep) {
  const ms = Date.UTC(y, 0, 1);
  if (ms > xMax) break;
  if (ms >= xMin) yearTicks.push({ year: y, x: ms });
}

const datasets = kinds.map((kind, i) => ({
  label: kind,
  data: points.filter((p) => p.kind === kind),
  backgroundColor: t.palette[i],
  borderColor: t.pageBg,
  borderWidth: 2,
  pointRadius: 7,
  pointHoverRadius: 9,
  showLine: false,
}));

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Custom plugin: time line, connectors, labels, year marks ---------------
const timelineDecorations = {
  id: "timelineDecorations",
  // Staggered levels: later events first, so each earlier label stands above the connectors it spans
  afterLayout(chart) {
    const { ctx, chartArea, scales } = chart;
    const placed = [];
    let lastSide = -1;
    for (let i = points.length - 1; i >= 0; i--) {
      const p = points[i];
      const px = scales.x.getPixelForValue(p.x);
      ctx.font = NAME_FONT;
      const nameW = ctx.measureText(p.event).width;
      ctx.font = DATE_FONT;
      const w = Math.max(nameW, ctx.measureText(p.dateLabel).width);
      const flip = px + 8 + w > chartArea.right + 10;
      const x0 = flip ? px - 8 - w : px + 8;
      const x1 = flip ? px - 8 : px + 8 + w;
      const lo = Math.min(x0, px - 6) - GAP;
      const hi = Math.max(x1, px + 6) + GAP;
      const clash = (side, level) =>
        placed.some(
          (e) =>
            e.side === side &&
            ((e.level === level && e.lo < hi && lo < e.hi) ||
              (e.level >= level && e.px >= lo && e.px <= hi) ||
              (level >= e.level && px >= e.lo && px <= e.hi)),
        );
      const lowest = (side) => {
        let level = 1;
        while (level <= MAX_LEVEL && clash(side, level)) level += 1;
        return level;
      };
      const [up, down] = [lowest(-1), lowest(1)];
      const side = up === down ? -lastSide : up < down ? -1 : 1;
      lastSide = side;
      placed[i] = { side, level: Math.min(side < 0 ? up : down, MAX_LEVEL), px, x0, x1, lo, hi, flip };
    }
    const levels = Math.max(...placed.map((e) => e.level));
    const half = (chartArea.bottom - chartArea.top) / 2;
    const step = Math.min(96, Math.max(BLOCK_H + 8, (half - TICK_ROW - GAP - BLOCK_H) / Math.max(levels - 1, 1)));
    const reach = (e) => GAP + BLOCK_H + (e.level - 1) * step;
    placed.forEach((e) => (e.reach = reach(e)));
    chart.$layout = { placed, belowReach: Math.max(GAP + BLOCK_H, ...placed.filter((e) => e.side > 0).map((e) => e.reach)) };
  },
  beforeDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const spineY = scales.y.getPixelForValue(0);

    ctx.save();
    ctx.strokeStyle = t.ink;
    ctx.lineWidth = 5;
    ctx.beginPath();
    ctx.moveTo(chartArea.left, spineY);
    ctx.lineTo(chartArea.right, spineY);
    ctx.stroke();

    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    chart.data.datasets.forEach((dataset, k) => {
      if (!chart.isDatasetVisible(k)) return;
      for (const point of dataset.data) {
        const e = chart.$layout.placed[points.indexOf(point)];
        ctx.beginPath();
        ctx.moveTo(e.px, spineY);
        ctx.lineTo(e.px, spineY + e.side * e.reach);
        ctx.stroke();
      }
    });
    ctx.restore();
  },
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const { placed, belowReach } = chart.$layout;
    const spineY = scales.y.getPixelForValue(0);

    ctx.save();
    ctx.textBaseline = "top";
    chart.data.datasets.forEach((dataset, k) => {
      if (!chart.isDatasetVisible(k)) return;
      for (const point of dataset.data) {
        const e = placed[points.indexOf(point)];
        const top = e.side < 0 ? spineY - e.reach : spineY + e.reach - BLOCK_H;
        ctx.textAlign = e.flip ? "right" : "left";
        const tx = e.flip ? e.x1 : e.x0;
        ctx.fillStyle = t.ink;
        ctx.font = NAME_FONT;
        ctx.fillText(point.event, tx, top);
        ctx.fillStyle = t.inkSoft;
        ctx.font = DATE_FONT;
        ctx.fillText(point.dateLabel, tx, top + NAME_H);
      }
    });

    // Year marks sit just below the lowest label row
    const markY = spineY + belowReach + 22;
    ctx.textAlign = "center";
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 2;
    ctx.font = "15px sans-serif";
    for (const tick of yearTicks) {
      const tx = scales.x.getPixelForValue(tick.x);
      ctx.beginPath();
      ctx.moveTo(tx, markY);
      ctx.lineTo(tx, markY + 10);
      ctx.stroke();
      ctx.fillStyle = t.inkSoft;
      ctx.fillText(String(tick.year), tx, markY + 16);
    }
    ctx.fillStyle = t.ink;
    ctx.font = "16px sans-serif";
    ctx.fillText("Year", (chart.chartArea.left + chart.chartArea.right) / 2, markY + 42);
    ctx.restore();
  },
};

// --- Chart --------------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "nearest", intersect: true },
    layout: { padding: { top: 10, bottom: 10, left: 30, right: 30 } },
    plugins: {
      title: {
        display: true,
        text: "The Lighthouse at Wrenfell Point · timeline-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 16 },
      },
      legend: {
        position: "bottom",
        labels: { color: t.ink, font: { size: 18 }, usePointStyle: true, boxWidth: 12, padding: 48 },
      },
      tooltip: {
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.inkSoft,
        borderColor: t.grid,
        borderWidth: 1,
        titleFont: { size: 16 },
        bodyFont: { size: 14 },
        callbacks: {
          title: (items) => items[0].raw.event,
          label: (item) => [item.raw.fullDate, item.raw.kind],
        },
      },
    },
    scales: {
      x: { type: "linear", display: false, min: xMin, max: xMax },
      y: { display: false, min: -1, max: 1 },
    },
  },
  plugins: [timelineDecorations],
});
