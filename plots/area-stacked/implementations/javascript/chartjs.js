// anyplot.ai
// area-stacked: Stacked Area Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MONTH = "Month"; // role: x
const SOURCES = ["Direct", "Organic Search", "Referral", "Social"]; // role: y
const SOURCE = "Traffic source"; // role: category
const VISITS = "Website Visits (thousands)"; // axis title for the stacked values

// Data: replace this block with your own records, one object per row
const data = (() => {
  let seed = 42;
  const lcg = () => {
    seed = (seed * 1103515245 + 12345) % 2147483648;
    return seed / 2147483648;
  };
  const noise = (scale) => (lcg() - 0.5) * scale;
  const monthNames = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const months = [2023, 2024].flatMap((year) => monthNames.map((m) => `${m} '${String(year).slice(2)}`));
  const rows = [];
  months.forEach((month, i) => {
    const holidayBump = i % 12 >= 10 ? 200 : 0;
    rows.push({
      [MONTH]: month,
      [SOURCES[0]]: Math.round(1300 + i * 8 + holidayBump + noise(60)),
      [SOURCES[1]]: Math.round(700 + i * 22 + noise(50)),
      [SOURCES[2]]: Math.round(380 + i * 3 + noise(30)),
      [SOURCES[3]]: Math.round(180 + i * 6 + noise(25)),
    });
  });
  return rows;
})();

// Plot: reads only data and the constants above
const labels = data.map((d) => d[MONTH]);
// Largest source at the bottom of the stack (spec note), ordered by total.
const series = SOURCES.map((label) => ({ label, data: data.map((d) => d[label] ?? 0) }))
  .sort((a, b) => b.data.reduce((x, y) => x + y, 0) - a.data.reduce((x, y) => x + y, 0))
  .map((s, i) => ({ ...s, color: t.palette[i] }));

const totals = labels.map((_, i) => series.reduce((sum, s) => sum + s.data[i], 0));
// Holiday callout: the peak of the first year's stack.
const holidayIndex = totals.slice(0, 12).indexOf(Math.max(...totals.slice(0, 12)));
const totalGrowthPct = Math.round(((totals[totals.length - 1] - totals[0]) / totals[0]) * 100);
const growthCalloutIndex = labels.length - 1; // the month the growth is computed for

const hexToRgba = (hex, alpha) => {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
};

// --- Custom plugins ------------------------------------------------------------
// Elevated card background behind the legend, matching the Imprint
// "callout box" treatment instead of a bare default legend row. A hairline
// border on the card edge separates it from the softer drop shadow alone.
const elevatedLegendBg = {
  id: "elevatedLegendBg",
  beforeDraw(chart) {
    const { legend, ctx } = chart;
    if (!legend) return;
    // Hug the legend entries (and title) instead of the full-width legend box.
    const boxes = legend.legendHitBoxes;
    if (!boxes.length) return;
    const pad = 14;
    const left = Math.min(...boxes.map((b) => b.left));
    const right = Math.max(...boxes.map((b) => b.left + b.width));
    const top = Math.min(...boxes.map((b) => b.top));
    const bottom = Math.max(...boxes.map((b) => b.top + b.height));
    const x = left - pad;
    const y = top - pad;
    const w = right - left + pad * 2;
    const h = bottom - top + pad * 2;
    const r = 8;
    ctx.save();
    ctx.fillStyle = t.elevatedBg;
    ctx.shadowColor = "rgba(0, 0, 0, 0.12)";
    ctx.shadowBlur = 6;
    ctx.shadowOffsetY = 2;
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
    ctx.fill();
    ctx.shadowColor = "transparent";
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.restore();
  },
};

// Factory for the dashed-leader/dot/label callout used to surface a data
// story directly on the chart instead of leaving it for the viewer to infer.
// Both callouts below share this drawing logic, parameterized by which top-
// stack point they anchor to and what label they show.
const makeCallout = (id, pointIndex, text, align = "center") => ({
  id,
  afterDatasetsDraw(chart) {
    const topMeta = chart.getDatasetMeta(series.length - 1);
    const point = topMeta.data[pointIndex];
    if (!point) return;
    const { x, y: yPeak } = point;
    const yLabel = yPeak - 34;

    const { ctx } = chart;
    ctx.save();
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.setLineDash([3, 3]);
    ctx.beginPath();
    ctx.moveTo(x, yPeak - 4);
    ctx.lineTo(x, yLabel + 6);
    ctx.stroke();
    ctx.setLineDash([]);

    ctx.fillStyle = t.ink;
    ctx.beginPath();
    ctx.arc(x, yPeak, 3, 0, Math.PI * 2);
    ctx.fill();

    ctx.font = "14px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = align;
    ctx.fillText(text, x, yLabel);
    ctx.restore();
  },
});

// Nov '23 holiday-season traffic bump on the top edge of the stack.
const holidayCallout = makeCallout(
  "holidayCallout",
  holidayIndex,
  "Holiday traffic bump",
);

// Total traffic growth over the two years, anchored on the top edge of the
// stack, which is the total.
const growthCallout = makeCallout(
  "growthCallout",
  growthCalloutIndex,
  `Total traffic +${totalGrowthPct}% since Jan '23`,
  "right",
);

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ---------------------------------------------------------------------
new Chart(canvas, {
  type: "line",
  data: {
    labels,
    datasets: series.map((s, i) => ({
      label: s.label,
      data: s.data,
      borderColor: s.color,
      backgroundColor: hexToRgba(s.color, 0.75),
      borderWidth: 2,
      pointRadius: 0,
      tension: 0,
      fill: i === 0 ? "origin" : "-1",
    })),
  },
  plugins: [elevatedLegendBg, holidayCallout, growthCallout],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { mode: "index", intersect: false },
    layout: { padding: { right: 40 } },
    plugins: {
      title: {
        display: true,
        text: "area-stacked · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 20 },
      },
      legend: {
        position: "top",
        title: { display: true, text: `${SOURCE}:`, color: t.inkSoft, font: { size: 16 }, padding: 0 },
        labels: { color: t.ink, font: { size: 16 }, boxWidth: 24, padding: 20 },
      },
    },
    scales: {
      x: {
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          maxRotation: 0,
          autoSkip: true,
          maxTicksLimit: 12,
        },
        grid: { display: false },
        title: {
          display: true,
          text: MONTH,
          color: t.ink,
          font: { size: 16 },
        },
      },
      y: {
        stacked: true,
        beginAtZero: true,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: {
          display: true,
          text: VISITS,
          color: t.ink,
          font: { size: 16 },
        },
      },
    },
  },
});
