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
const EVENT_ROWS = { 20: "Product Launch", 47: "Q1 Earnings", 95: "Q2 Earnings", 128: "Supply Chain Disruption", 150: "Q3 Earnings", 205: "Q4 Earnings", 228: "Analyst Downgrade" };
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
  [EVENT_DATE]: EVENT_ROWS[i] ? date : null,
  [EVENT_LABEL]: EVENT_ROWS[i] ?? null,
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

// --- Custom plugin: dashed vertical event lines + alternating labels --------
// Chart.js core has no built-in annotation support; the harness only vendors
// the core UMD bundle (no chartjs-plugin-annotation). Drawing directly on the
// canvas via a plugin's afterDraw hook is a native, fully-supported Chart.js
// extension mechanism, not a workaround.
const eventLinePlugin = {
  id: "eventLines",
  afterDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const xScale = scales.x;
    const labelRows = 3;
    const labelBandHeight = 18 + labelRows * 26;
    ctx.save();
    events.forEach((event, i) => {
      if (eventIndex[i] < 0) return;
      const xPixel = xScale.getPixelForValue(eventIndex[i]);
      if (xPixel < chartArea.left || xPixel > chartArea.right) return;

      // Line starts below the label band so dashes never cross the text.
      ctx.beginPath();
      ctx.setLineDash([8, 5]);
      ctx.lineWidth = 2;
      ctx.strokeStyle = t.ink;
      ctx.globalAlpha = 0.55;
      ctx.moveTo(xPixel, chartArea.top + labelBandHeight);
      ctx.lineTo(xPixel, chartArea.bottom);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.globalAlpha = 1;

      const row = i % labelRows;
      const labelY = chartArea.top + 18 + row * 26;
      ctx.fillStyle = t.ink;
      ctx.font = "600 15px sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(event[EVENT_LABEL], xPixel, labelY);
    });
    ctx.restore();
  },
};

// --- Chart -------------------------------------------------------------------
new Chart(canvas, {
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
    plugins: {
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
        suggestedMax: Math.ceil((maxPrice + (maxPrice - minPrice) * 0.28) / 10) * 10,
      },
    },
  },
  plugins: [eventLinePlugin],
});
