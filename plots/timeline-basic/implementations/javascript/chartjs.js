// anyplot.ai
// timeline-basic: Event Timeline
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const EVENT = "Event"; // role: event
const CATEGORY = "Kind"; // role: category

// Data: the story of an invented lighthouse, one object per event
const data = [
  { [DATE]: "1868-05-12", [EVENT]: "First lamp lit", [CATEGORY]: "Light" },
  { [DATE]: "1870-03-04", [EVENT]: "Keeper's cottage built", [CATEGORY]: "Building" },
  { [DATE]: "1872-11-21", [EVENT]: "Schooner crew rescued", [CATEGORY]: "Storm and rescue" },
  { [DATE]: "1876-09-09", [EVENT]: "Fog bell installed", [CATEGORY]: "Building" },
  { [DATE]: "1880-01-30", [EVENT]: "Gale wrecks the gallery", [CATEGORY]: "Storm and rescue" },
  { [DATE]: "1884-06-17", [EVENT]: "Fresnel lens fitted", [CATEGORY]: "Light" },
  { [DATE]: "1927-04-14", [EVENT]: "Lamp electrified", [CATEGORY]: "Light" },
  { [DATE]: "1939-12-05", [EVENT]: "Lifeboat saves trawler", [CATEGORY]: "Storm and rescue" },
  { [DATE]: "1964-06-30", [EVENT]: "Last keeper leaves", [CATEGORY]: "Light" },
  { [DATE]: "1987-10-16", [EVENT]: "Storm floods the base", [CATEGORY]: "Storm and rescue" },
  { [DATE]: "2021-07-03", [EVENT]: "Museum opens", [CATEGORY]: "Building" },
];

// Plot: reads only data and the constants above
const MS_PER_YEAR = 365.25 * 86_400_000;
const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const YEAR_STEPS = [1, 2, 5, 10, 20, 25, 50, 100, 200];
const NAME_FONT = "600 17px sans-serif";
const YEAR_FONT = "15px sans-serif";
const BLOCK = 42; // height of a label: name line over year line
const SLOTS = [0.92, 0.74, 0.56, 0.38]; // stem lengths as shares of the half height
const fullDate = (ms) => {
  const d = new Date(ms);
  return `${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`;
};

const dated = data.filter((d) => d[DATE] != null);
const categories = [...new Set(dated.map((d) => d[CATEGORY]))];
const points = dated.map((row) => {
  const ms = new Date(row[DATE]).getTime();
  return { x: ms, y: 0, event: row[EVENT], year: new Date(ms).getUTCFullYear(), full: fullDate(ms), category: row[CATEGORY] };
});

// Round years on the axis: the step is the smallest that keeps the ticks to about eight or nine
const firstMs = Math.min(...points.map((p) => p.x));
const lastMs = Math.max(...points.map((p) => p.x));
const spanYears = Math.max((lastMs - firstMs) / MS_PER_YEAR, 1);
const yearStep = YEAR_STEPS.find((s) => spanYears / s <= 8.5) ?? YEAR_STEPS[YEAR_STEPS.length - 1];
const axisMin = Date.UTC(Math.floor(new Date(firstMs).getUTCFullYear() / yearStep) * yearStep, 0, 1);
const axisMax = lastMs + Math.max(spanYears * 0.05, 0.25) * MS_PER_YEAR;

const datasets = categories.map((category, i) => ({
  label: category,
  data: points.filter((p) => p.category === category),
  backgroundColor: t.palette[i],
  borderColor: t.pageBg,
  borderWidth: 2,
  pointRadius: 8,
  pointHoverRadius: 10,
  showLine: false,
}));

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Plugin: place every label, then draw time line + stems (behind markers) and labels (above) ---
const timelineDecorations = {
  id: "timelineDecorations",
  afterLayout(chart) {
    // Events in date order alternate above and below the line; each side steps through its stem
    // lengths, and a label takes the first length at which neither it nor a stem touches another label.
    const { ctx, chartArea, scales } = chart;
    const half = scales.y.getPixelForValue(0) - chartArea.top;
    const ordered = chart.data.datasets.flatMap((ds) => ds.data).sort((a, b) => a.x - b.x);
    const placed = [];
    const taken = [0, 0];
    chart.$labels = new Map();
    ordered.forEach((point, i) => {
      const side = i % 2;
      const px = scales.x.getPixelForValue(point.x);
      ctx.save();
      ctx.font = NAME_FONT;
      const nameWidth = ctx.measureText(point.event).width;
      ctx.font = YEAR_FONT;
      const width = Math.max(nameWidth, ctx.measureText(String(point.year)).width);
      ctx.restore();
      const right = px + 10 + width > chartArea.right + 24;
      const x0 = right ? px - 10 - width : px + 10;
      const x1 = x0 + width;
      const clash = (a, b) =>
        (a.x0 - 12 < b.x1 && b.x0 - 12 < a.x1 && a.rise - BLOCK - 10 < b.rise && b.rise - BLOCK - 10 < a.rise) ||
        (a.px > b.x0 - 8 && a.px < b.x1 + 8 && b.rise - BLOCK - 8 < a.rise) ||
        (b.px > a.x0 - 8 && b.px < a.x1 + 8 && a.rise - BLOCK - 8 < b.rise);
      const sameSide = placed.filter((p) => p.side === side);
      let chosen = null;
      for (let k = 0; k < SLOTS.length && !chosen; k++) {
        const rise = SLOTS[(taken[side] + k) % SLOTS.length] * half;
        const candidate = { side, px, x0, x1, rise, right };
        if (!sameSide.some((p) => clash(candidate, p))) chosen = candidate;
      }
      chosen ??= { side, px, x0, x1, rise: SLOTS[taken[side] % SLOTS.length] * half, right };
      taken[side] += 1;
      placed.push(chosen);
      chart.$labels.set(point, chosen);
    });
  },
  beforeDatasetsDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    const spineY = scales.y.getPixelForValue(0);

    ctx.save();
    // The time line: main text color and the thickest stroke of the picture
    ctx.strokeStyle = t.ink;
    ctx.lineWidth = 5;
    ctx.lineCap = "butt";
    ctx.beginPath();
    ctx.moveTo(chartArea.left, spineY);
    ctx.lineTo(chartArea.right, spineY);
    ctx.stroke();

    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1.5;
    chart.data.datasets.forEach((dataset, i) => {
      if (!chart.isDatasetVisible(i)) return;
      for (const point of dataset.data) {
        const spec = chart.$labels.get(point);
        const px = scales.x.getPixelForValue(point.x);
        ctx.beginPath();
        ctx.moveTo(px, spineY);
        ctx.lineTo(px, spec.side === 0 ? spineY - spec.rise : spineY + spec.rise);
        ctx.stroke();
      }
    });
    ctx.restore();
  },
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const spineY = scales.y.getPixelForValue(0);

    ctx.save();
    ctx.textBaseline = "top";
    chart.data.datasets.forEach((dataset, i) => {
      if (!chart.isDatasetVisible(i)) return;
      for (const point of dataset.data) {
        const spec = chart.$labels.get(point);
        const top = spec.side === 0 ? spineY - spec.rise : spineY + spec.rise - BLOCK;
        ctx.textAlign = spec.right ? "right" : "left";
        const textX = spec.right ? spec.px - 10 : spec.px + 10;
        ctx.fillStyle = t.ink;
        ctx.font = NAME_FONT;
        ctx.fillText(point.event, textX, top);
        ctx.fillStyle = t.inkSoft;
        ctx.font = YEAR_FONT;
        ctx.fillText(String(point.year), textX, top + 22);
      }
    });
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
    layout: { padding: { top: 4, bottom: 6, left: 30, right: 30 } },
    plugins: {
      title: {
        display: true,
        text: "The Lighthouse at Wrenfell Point · timeline-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 24 },
        padding: { top: 4, bottom: 14 },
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
        bodyFont: { size: 15 },
        callbacks: {
          title: (items) => items[0].raw.event,
          label: (item) => [item.raw.full, item.raw.category],
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: axisMin,
        max: axisMax,
        afterBuildTicks(axis) {
          // Ticks on January 1 of every round year, in UTC
          const ticks = [];
          const firstYear = new Date(axis.min).getUTCFullYear();
          for (let year = Math.ceil(firstYear / yearStep) * yearStep; Date.UTC(year, 0, 1) <= axis.max; year += yearStep) {
            ticks.push({ value: Date.UTC(year, 0, 1) });
          }
          axis.ticks = ticks;
        },
        ticks: {
          color: t.ink,
          font: { size: 16 },
          padding: 8,
          callback: (value) => String(new Date(value).getUTCFullYear()),
        },
        grid: { display: true, drawOnChartArea: false, drawTicks: true, tickColor: t.inkSoft, tickLength: 8 },
        border: { display: false },
        title: { display: true, text: "Year", color: t.ink, font: { size: 16 } },
      },
      y: {
        display: false,
        min: -1,
        max: 1,
      },
    },
  },
  plugins: [timelineDecorations],
});
