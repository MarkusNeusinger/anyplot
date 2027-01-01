// anyplot.ai
// line-annotated-events: Annotated Line Plot with Event Markers
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Trading Date";  // role: date
const PRICE = "Closing Price (USD)";  // role: value
const EVENT_DATE = "Event Date";  // role: event_date
const EVENT_LABEL = "Event";  // role: event_label

// Data: replace this block with your own records, one object per row
// Daily closing price of a fictional tech company over one trading year, with
// quarterly earnings and other corporate milestones marked as events.
let seed = 20260905;
function lcg() {
  seed = (seed * 1664525 + 1013904223) % 4294967296;
  return seed / 4294967296;
}
const EVENT_ROWS = {
  "2025-01-30": "Q4 Earnings",
  "2025-03-10": "Product Launch",
  "2025-04-24": "Q1 Earnings",
  "2025-07-01": "Supply Chain Disruption",
  "2025-07-24": "Q2 Earnings",
  "2025-10-23": "Q3 Earnings",
  "2025-11-18": "Analyst Downgrade",
};
const dates = [];
const closes = [];
const day = new Date(Date.UTC(2025, 0, 2));
let price = 148;
while (dates.length < 252) {
  if (day.getUTCDay() % 6 !== 0) {
    price += (lcg() - 0.48) * 4.2;
    price = Math.max(price, 60);
    dates.push(day.toISOString().slice(0, 10));
    closes.push(Math.round(price * 100) / 100);
  }
  day.setUTCDate(day.getUTCDate() + 1);
}
const data = dates.map((date, i) => ({
  [DATE]: date,
  [PRICE]: closes[i],
  [EVENT_DATE]: EVENT_ROWS[date] ? date : null,
  [EVENT_LABEL]: EVENT_ROWS[date] ?? null,
}));

// Plot: reads only data and the constants above
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const labels = data.map((d) => d[DATE]);
const prices = data.map((d) => d[PRICE]);
const events = data.filter((d) => d[EVENT_DATE] != null);
const eventIndex = events.map((e) => labels.indexOf(e[EVENT_DATE]));
const eventMarkers = labels.map(() => null);
eventIndex.forEach((idx) => {
  eventMarkers[idx] = prices[idx];
});

const validPrices = prices.filter((v) => v != null);
const maxPrice = Math.max(...validPrices);
const minPrice = Math.min(...validPrices);

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Event labels: rows above the lines, placed so no name meets another name
// or a line that is not its own. Rows are counted from the one next to the lines.
const LABEL_FONT = "600 15px sans-serif";
const ROW_HEIGHT = 28;
const fmtDate = (iso) => `${MONTHS[Number(iso.slice(5, 7)) - 1]} ${Number(iso.slice(8, 10))}, ${iso.slice(0, 4)}`;
function layoutLabels(ctx, xs, names, left, right) {
  ctx.save();
  ctx.font = LABEL_FONT;
  const placed = [];
  xs.forEach((x, i) => {
    const w = ctx.measureText(names[i]).width + 16;
    const cx = Math.min(Math.max(x, left + w / 2), right - w / 2);
    const lo = cx - w / 2;
    const hi = cx + w / 2;
    const clashes = (row) =>
      placed.some(
        (p) =>
          (p.row === row && lo < p.hi && hi > p.lo) ||
          (p.row > row && lo - 6 < p.x && p.x < hi + 6) ||
          (p.row < row && p.lo - 6 < x && x < p.hi + 6)
      );
    let row = 0;
    while (row < 8 && clashes(row)) row++;
    placed.push({ x, cx, lo, hi, row: row < 8 ? row : 0 });
  });
  ctx.restore();
  return placed;
}

// Chart.js core has no annotation support and the harness vendors only the core
// bundle, so an inline plugin draws the event lines and names on the canvas.
const eventLinePlugin = {
  id: "eventLines",
  afterDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const xs = eventIndex.map((idx) => scales.x.getPixelForValue(idx));
    const names = events.map((e) => e[EVENT_LABEL]);
    const placed = layoutLabels(ctx, xs, names, chartArea.left, chartArea.right);
    const rows = Math.max(...placed.map((p) => p.row)) + 1;
    ctx.save();
    placed.forEach((p, i) => {
      const labelTop = chartArea.top + 6 + (rows - 1 - p.row) * ROW_HEIGHT;
      const labelBottom = labelTop + ROW_HEIGHT - 4;

      // Dashed line from just under its own name down to the axis.
      ctx.beginPath();
      ctx.setLineDash([8, 5]);
      ctx.lineWidth = 2;
      ctx.strokeStyle = t.ink;
      ctx.globalAlpha = 0.55;
      ctx.moveTo(p.x, labelBottom + 2);
      ctx.lineTo(p.x, chartArea.bottom);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.globalAlpha = 1;

      // A page-colored plate under the name hides any gridline behind it.
      ctx.fillStyle = t.pageBg;
      ctx.fillRect(p.lo, labelTop, p.hi - p.lo, labelBottom - labelTop);
      ctx.fillStyle = t.ink;
      ctx.font = LABEL_FONT;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(names[i], p.cx, (labelTop + labelBottom) / 2);
    });
    ctx.restore();
  },
};

// --- Chart -------------------------------------------------------------------
const chart = new Chart(canvas, {
  type: "line",
  data: {
    labels,
    datasets: [
      {
        label: PRICE,
        data: prices,
        borderColor: t.palette[0],
        backgroundColor: t.palette[0],
        borderWidth: 3,
        pointRadius: 0,
        pointStyle: "line",
        tension: 0.15,
        order: 2,
      },
      {
        label: EVENT_LABEL,
        data: eventMarkers,
        showLine: false,
        pointStyle: "triangle",
        pointRadius: 9,
        pointHoverRadius: 9,
        backgroundColor: t.palette[1],
        pointBackgroundColor: t.palette[1],
        pointBorderColor: t.pageBg,
        pointBorderWidth: 2,
        order: 1,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: {
      padding: { top: 10 },
    },
    interaction: { mode: "index", intersect: false },
    plugins: {
      tooltip: {
        filter: (item) => item.datasetIndex === 1 || eventMarkers[item.dataIndex] == null,
        callbacks: {
          title: (items) => (items[0].datasetIndex === 1 ? events[eventIndex.indexOf(items[0].dataIndex)][EVENT_LABEL] : fmtDate(labels[items[0].dataIndex])),
          label: (item) => (item.datasetIndex === 1 ? [fmtDate(labels[item.dataIndex]), `${PRICE}: ${item.parsed.y.toFixed(2)}`] : `${PRICE}: ${item.parsed.y.toFixed(2)}`),
        },
      },
      title: {
        display: true,
        text: "line-annotated-events · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      legend: {
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true, pointStyleWidth: 28, sort: (a, b) => a.datasetIndex - b.datasetIndex },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 13 }, autoSkip: true, callback(v) { const s = labels[v]; return `${MONTHS[Number(s.slice(5, 7)) - 1]} ${Number(s.slice(8, 10))}`; }, maxTicksLimit: 13, maxRotation: 0 },
        grid: { display: false },
        title: { display: true, text: DATE, color: t.ink, font: { size: 16 } },
      },
      y: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: PRICE, color: t.ink, font: { size: 16 } },
        min: Math.floor((minPrice - 8) / 10) * 10,
      },
    },
  },
  plugins: [eventLinePlugin],
});

// Make room above the price line for the label rows, whatever their count.
{
  const { chartArea, scales } = chart;
  const xs = eventIndex.map((idx) => scales.x.getPixelForValue(idx));
  const placed = layoutLabels(chart.ctx, xs, events.map((e) => e[EVENT_LABEL]), chartArea.left, chartArea.right);
  const band = (Math.max(...placed.map((p) => p.row)) + 1) * ROW_HEIGHT + 24;
  const axisMin = scales.y.min;
  const height = chartArea.bottom - chartArea.top;
  chart.options.scales.y.max = Math.ceil((axisMin + ((maxPrice - axisMin) * height) / (height - band)) / 10) * 10;
  chart.update("none");
}
