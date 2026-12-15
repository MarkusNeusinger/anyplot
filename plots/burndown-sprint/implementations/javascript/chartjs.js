// anyplot.ai
// burndown-sprint: Agile Sprint Burndown Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const THEME = window.ANYPLOT_THEME;

// Constants
const WEEKEND_DAYS = new Set([0, 6]); // UTC weekday numbers of Sunday and Saturday

// Columns: set these to your data's column names
const DAY = "Sprint day";  // role: day
const REMAINING = "Actual remaining";  // role: remaining
const IDEAL = "Ideal burndown";  // role: ideal
const SCOPE_CHANGE = "Scope change";  // role: scope_change

// Data: replace this block with your own records, one object per row
// 14 calendar days (Jul 7-20), 10 working days, 40 story points; +9 points added on Jul 10.
const data = [
  { [DAY]: "2025-07-07", [REMAINING]: 40, [IDEAL]: 40.0, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-07-08", [REMAINING]: 35, [IDEAL]: 36.9, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-07-09", [REMAINING]: 29, [IDEAL]: 33.8, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-07-10", [REMAINING]: 37, [IDEAL]: 30.8, [SCOPE_CHANGE]: 9 },
  { [DAY]: "2025-07-11", [REMAINING]: 31, [IDEAL]: 27.7, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-07-12", [REMAINING]: 31, [IDEAL]: 24.6, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-07-13", [REMAINING]: 31, [IDEAL]: 21.5, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-07-14", [REMAINING]: 25, [IDEAL]: 18.5, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-07-15", [REMAINING]: 18, [IDEAL]: 15.4, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-07-16", [REMAINING]: 12, [IDEAL]: 12.3, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-07-17", [REMAINING]: 5, [IDEAL]: 9.2, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-07-18", [REMAINING]: 0, [IDEAL]: 6.2, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-07-19", [REMAINING]: 0, [IDEAL]: 3.1, [SCOPE_CHANGE]: null },
  { [DAY]: "2025-07-20", [REMAINING]: 0, [IDEAL]: 0.0, [SCOPE_CHANGE]: null },
];

// Plot: reads only data and the constants above
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const dayLabel = (iso) => {
  const d = new Date(iso);
  return `${MONTHS[d.getUTCMonth()]} ${d.getUTCDate()}`;
};
const labels = data.map((d) => dayLabel(d[DAY]));

// Weekend runs as [first index, last index] of consecutive Saturday/Sunday rows.
const isWeekend = data.map((d) => WEEKEND_DAYS.has(new Date(d[DAY]).getUTCDay()));
const weekendRuns = [];
isWeekend.forEach((weekend, i) => {
  if (!weekend) return;
  if (i > 0 && isWeekend[i - 1]) weekendRuns[weekendRuns.length - 1][1] = i;
  else weekendRuns.push([i, i]);
});
const scopeChanges = data
  .map((d, i) => ({ index: i, delta: d[SCOPE_CHANGE] }))
  .filter((s) => s.delta != null && s.delta !== 0);

// Plugin: shade non-working weekend columns behind the chart data.
const weekendPlugin = {
  id: "weekendBands",
  beforeDraw(chart) {
    const { ctx, scales: { x, y } } = chart;
    ctx.save();
    ctx.fillStyle = THEME === "light" ? "rgba(26,26,23,0.055)" : "rgba(240,239,232,0.055)";
    weekendRuns.forEach(([first, last]) => {
      const x0 = Math.max(x.getPixelForValue(first - 0.5), x.left);
      const x1 = Math.min(x.getPixelForValue(last + 0.5), x.right);
      ctx.fillRect(x0, y.top, x1 - x0, y.bottom - y.top);
    });
    if (weekendRuns.length > 0) {
      const [first, last] = weekendRuns[0];
      const midX = (x.getPixelForValue(first - 0.5) + x.getPixelForValue(last + 0.5)) / 2;
      ctx.fillStyle = THEME === "light" ? "rgba(26,26,23,0.5)" : "rgba(240,239,232,0.5)";
      ctx.font = `14px ${Chart.defaults.font.family}`;
      ctx.textAlign = "center";
      ctx.fillText("Weekend", midX, y.bottom - 14);
    }
    ctx.restore();
  },
};

// Plugin: vertical amber line + label on every day the total scope shifts.
const scopeChangePlugin = {
  id: "scopeChangeMarker",
  afterDatasetsDraw(chart) {
    const { ctx, scales: { x, y } } = chart;
    ctx.save();
    scopeChanges.forEach(({ index, delta }) => {
      const xPos = x.getPixelForValue(index);
      ctx.setLineDash([5, 4]);
      ctx.strokeStyle = t.amber;
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      ctx.moveTo(xPos, y.top);
      ctx.lineTo(xPos, y.bottom);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = t.ink;
      ctx.font = `bold 14px ${Chart.defaults.font.family}`;
      ctx.textAlign = "left";
      ctx.fillText(`${delta > 0 ? "+" : "-"}${Math.abs(delta)} pts`, xPos + 7, y.top + 26);
      ctx.font = `13px ${Chart.defaults.font.family}`;
      ctx.fillText(delta > 0 ? "scope added" : "scope removed", xPos + 7, y.top + 44);
    });
    ctx.restore();
  },
};

// Mount canvas into the harness container.
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: {
    labels,
    datasets: [
      {
        label: REMAINING,
        data: data.map((d) => d[REMAINING]),
        borderColor: t.palette[0],     // Imprint brand green
        borderWidth: 3,
        pointRadius: 5,
        pointHoverRadius: 7,
        pointBackgroundColor: t.palette[0],
        pointBorderColor: t.pageBg,
        pointBorderWidth: 2,
        stepped: "before",
        // Red fill when actual > ideal (behind schedule); green when actual < ideal (ahead).
        // Dark mode uses higher opacity so fills remain visible on the near-black surface.
        fill: {
          target: 1,
          above: THEME === "dark" ? "rgba(174,48,48,0.22)" : "rgba(174,48,48,0.12)",
          below: THEME === "dark" ? "rgba(0,158,115,0.22)" : "rgba(0,158,115,0.12)",
        },
      },
      {
        label: IDEAL,
        data: data.map((d) => d[IDEAL]),
        borderColor: t.inkSoft,
        borderWidth: 2,
        borderDash: [8, 5],
        pointRadius: 0,
        pointStyle: "line",
        tension: 0,
        fill: false,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: {
      mode: "index",
      intersect: false,
    },
    plugins: {
      title: {
        display: true,
        text: "burndown-sprint · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "bold" },
        padding: { top: 8, bottom: 16 },
      },
      legend: {
        position: "top",
        labels: {
          color: t.ink,
          font: { size: 16 },
          padding: 24,
          usePointStyle: true,
          pointStyleWidth: 20,
        },
      },
    },
    scales: {
      x: {
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          maxRotation: 45,
          minRotation: 0,
        },
        grid: { display: false },
        border: { display: false },
        title: {
          display: true,
          text: DAY,
          color: t.ink,
          font: { size: 16 },
          padding: { top: 8 },
        },
      },
      y: {
        beginAtZero: true,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
        },
        grid: { color: t.grid },
        border: { display: false },
        title: {
          display: true,
          text: "Remaining story points",
          color: t.ink,
          font: { size: 16 },
          padding: { bottom: 8 },
        },
      },
    },
  },
  plugins: [weekendPlugin, scopeChangePlugin],
});
