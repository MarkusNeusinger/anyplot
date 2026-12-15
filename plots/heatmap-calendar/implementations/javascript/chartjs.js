// anyplot.ai
// heatmap-calendar: Basic Calendar Heatmap
// Library: chartjs 4.4.7 | JavaScript 22.23.1
// Quality: pending | Updated: 2026-07-24

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Semantic "muted" anchor (no activity) — theme-adaptive, derived per prompts/default-style-guide.md
const MUTED = window.ANYPLOT_THEME === "dark" ? "#A8A79F" : "#6B6A63";

// Constants
const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const DAY_MS = 86400000;
const ROW_TO_COLUMN_PITCH = 1.5; // calendar cells are a little taller than wide

// Columns: set these to your data's column names
const DATE = "Date";  // role: date
const COMMITS = "Commits per day";  // role: value

// Data: replace this block with your own records, one object per row, dates as ISO strings
const data = (() => {
  // Daily commit counts over one year, GitHub-contribution-graph style (seeded LCG)
  let seed = 42;
  const nextRandom = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  const baseline = [4, 5, 6, 6, 5, 2, 1]; // Mon..Sun
  const start = Date.UTC(2023, 0, 1);
  return Array.from({ length: 365 }, (_, i) => {
    const date = new Date(start + i * DAY_MS);
    let value = Math.round(baseline[(date.getUTCDay() + 6) % 7] + (nextRandom() - 0.5) * 6);
    if (i % 47 === 3) value += 14; // occasional hackathon burst
    return { [DATE]: date.toISOString().slice(0, 10), [COMMITS]: Math.max(0, value) };
  });
})();

// Plot: reads only data and the constants above
const days = data
  .filter((d) => d[DATE] != null && d[COMMITS] != null)
  .map((d) => ({ date: new Date(d[DATE]), value: d[COMMITS] }));
const firstMs = Math.min(...days.map((d) => d.date.getTime()));
const firstMonday = firstMs - (((new Date(firstMs).getUTCDay() + 6) % 7) * DAY_MS);
for (const d of days) {
  const offset = Math.round((d.date.getTime() - firstMonday) / DAY_MS);
  d.week = Math.floor(offset / 7);
  d.weekday = offset % 7;
}
const weekCount = Math.max(...days.map((d) => d.week)) + 1;
const maxValue = Math.max(...days.map((d) => d.value));

// Month labels sit over the first week in which each month appears; a year is added where it changes
const monthLabelAt = {};
let lastKey = null;
let lastYear = null;
for (const d of [...days].sort((a, b) => a.date - b.date)) {
  const key = d.date.getUTCFullYear() * 12 + d.date.getUTCMonth();
  if (key === lastKey) continue;
  lastKey = key;
  const year = d.date.getUTCFullYear();
  const name = MONTHS[d.date.getUTCMonth()];
  monthLabelAt[d.week] = year !== lastYear ? `${name} ${year}` : name;
  lastYear = year;
}

// Imprint sequential ramp for fields: [position, hex] stops blended linearly; zero days take the muted anchor
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const colorForValue = (v) => (v <= 0 ? MUTED : rampAt(t.seqFields, Math.sqrt(v / maxValue)));

// Legend bins from the data's terciles, each swatch in the colour of the bin's middle value
const positives = days.map((d) => d.value).filter((v) => v > 0).sort((a, b) => a - b);
const quantile = (p) => positives[Math.floor(p * (positives.length - 1))];
const q1 = quantile(0.33);
const q2 = quantile(0.66);
const legendBins = [
  { label: "0", color: MUTED },
  { label: `1–${q1}`, color: colorForValue(Math.max(1, Math.round(q1 / 2))) },
  { label: `${q1 + 1}–${q2}`, color: colorForValue(Math.round((q1 + q2) / 2)) },
  { label: `${q2 + 1}–${maxValue}`, color: colorForValue(maxValue) },
];

// Vertical padding sizes the grid so rows are only slightly taller than columns
const { width: W, height: H } = window.ANYPLOT_SIZE;
const RIGHT_PAD = 24;
const TICK_LABEL_WIDTH = 52;
const columnPitch = (W - RIGHT_PAD - TICK_LABEL_WIDTH) / (weekCount + 0.1);
const gridHeight = 7.1 * columnPitch * ROW_TO_COLUMN_PITCH;
const CHROME_HEIGHT = 230; // title, month labels and legend
const verticalPad = Math.max(8, (H - gridHeight - CHROME_HEIGHT) / 2);

const dateFormatter = new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: {
    datasets: [
      {
        label: COMMITS,
        // one floating bar per day: x = week, y = [top, bottom] edge of its weekday row
        data: days.map((d) => ({ x: d.week, y: [d.weekday - 0.5, d.weekday + 0.5], value: d.value, date: d.date })),
        backgroundColor: (ctx) => colorForValue(ctx.raw.value),
        borderColor: t.pageBg,
        borderWidth: 2,
        borderSkipped: false,
        barPercentage: 1,
        categoryPercentage: 1,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: verticalPad, bottom: verticalPad, right: RIGHT_PAD, left: 4 } },
    plugins: {
      title: {
        display: true,
        text: "heatmap-calendar · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 26, weight: "500" },
        padding: { bottom: 24 },
      },
      legend: {
        display: true,
        position: "bottom",
        onClick: () => {},
        title: { display: true, text: COMMITS, color: t.ink, font: { size: 17, weight: "500" }, padding: { top: 22, bottom: 8 } },
        labels: {
          color: t.inkSoft,
          font: { size: 17 },
          boxWidth: 26,
          boxHeight: 26,
          padding: 18,
          generateLabels: () =>
            legendBins.map((bin) => ({
              text: bin.label,
              fillStyle: bin.color,
              fontColor: t.inkSoft,
              strokeStyle: t.pageBg,
              lineWidth: 1,
            })),
        },
      },
      tooltip: {
        callbacks: {
          title: () => "",
          label: (ctx) => `${dateFormatter.format(ctx.raw.date)}: ${ctx.raw.value} commits`,
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        position: "top",
        min: -0.5,
        max: weekCount - 0.5,
        afterBuildTicks: (axis) => {
          axis.ticks = Object.keys(monthLabelAt).map((w) => ({ value: Number(w) }));
        },
        ticks: { callback: (value) => monthLabelAt[value] ?? "", color: t.inkSoft, font: { size: 16 } },
        grid: { display: false },
        border: { display: false },
      },
      y: {
        type: "linear",
        reverse: true,
        min: -0.5,
        max: 6.5,
        afterBuildTicks: (axis) => {
          axis.ticks = WEEKDAYS.map((_, i) => ({ value: i }));
        },
        ticks: { callback: (value) => WEEKDAYS[value] ?? "", color: t.inkSoft, font: { size: 16 } },
        grid: { display: false },
        border: { display: false },
      },
    },
  },
});
