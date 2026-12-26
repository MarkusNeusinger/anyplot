// anyplot.ai
// heatmap-calendar: Basic Calendar Heatmap
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// No-activity cells: a faint ink wash that recedes toward the page instead of sitting on the ramp
const ZERO = t.grid.replace("0.15", "0.28");

// Constants
const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const DAY_MS = 86400000;

// Columns: set these to your data's column names
const DATE = "Date";  // role: date
const COMMITS = "Commits per day";  // role: value

// Data: replace this block with your own records, one object per row, dates as ISO strings
const data = (() => {
  // Daily commits to an invented project over 2023 (seeded LCG): a release crunch in April,
  // a summer lull in July and August, and a sprint from Oct 9 to 20, weekend included
  let seed = 42;
  const nextRandom = () => {
    seed = (seed * 1103515245 + 12345) & 0x7fffffff;
    return seed / 0x7fffffff;
  };
  const weekdayLevel = [5, 5, 6, 11, 6, 5, 1.5, 1.5, 5, 5, 5, 4]; // typical weekday commits, Jan..Dec
  const start = Date.UTC(2023, 0, 1);
  return Array.from({ length: 365 }, (_, i) => {
    const date = new Date(start + i * DAY_MS);
    const month = date.getUTCMonth();
    const isWeekend = date.getUTCDay() === 0 || date.getUTCDay() === 6;
    const inSprint = month === 9 && date.getUTCDate() >= 9 && date.getUTCDate() <= 20;
    let value;
    if (inSprint) {
      value = 15 + Math.floor(nextRandom() * 7);
    } else {
      const level = isWeekend ? weekdayLevel[month] / 3 : weekdayLevel[month];
      const spread = isWeekend ? 1.5 : level >= 9 ? 2 : Math.max(1.5, level * 0.3);
      value = Math.max(0, Math.round(level + (nextRandom() - 0.5) * 2 * spread));
    }
    return { [DATE]: date.toISOString().slice(0, 10), [COMMITS]: value };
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

// Imprint sequential ramp for fields: [position, hex] stops blended linearly; zero days take the faint ZERO wash
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const colorForValue = (v) => (v <= 0 ? ZERO : rampAt(t.seqFields, Math.sqrt(v / maxValue)));

// Legend: 0 plus five sample values spread evenly along the sqrt colour scale, each swatch in exactly its cell colour
const legendBins = [0, ...[1, 2, 3, 4, 5].map((k) => Math.max(1, Math.round(maxValue * (k / 5) ** 2)))].map((v) => ({
  label: String(v),
  color: colorForValue(v),
}));

// Square tiles: laid out once with minimal padding, then padded to the largest square pitch the measured plot area allows
const LEFT_PAD = 4;
const RIGHT_PAD = 24;
const TICK_LABEL_WIDTH = 52;
const MIN_PAD = 8;

const dateFormatter = new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const chart = new Chart(canvas, {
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
    layout: { padding: { top: MIN_PAD, bottom: MIN_PAD, right: RIGHT_PAD, left: LEFT_PAD } },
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
        offset: false, // the bar default pads half a bar beyond min/max and would shrink the columns
        min: -0.5,
        max: weekCount - 0.5,
        afterBuildTicks: (axis) => {
          axis.ticks = Object.keys(monthLabelAt).map((w) => ({ value: Number(w) }));
        },
        // labels start at their week, so the first one never pushes the grid away from the weekday names
        ticks: { callback: (value) => monthLabelAt[value] ?? "", color: t.inkSoft, font: { size: 16 }, align: "start", maxRotation: 0 },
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
        afterFit: (axis) => {
          axis.width = TICK_LABEL_WIDTH; // fixed label column so the first week sits right beside it
        },
        ticks: { callback: (value) => WEEKDAYS[value] ?? "", color: t.inkSoft, font: { size: 16 } },
        grid: { display: false },
        border: { display: false },
      },
    },
  },
});

// A table of few weeks is capped by the height, so its title and legend stay in view; a year is capped by the width
chart.resize(window.ANYPLOT_SIZE.width, window.ANYPLOT_SIZE.height); // lay out at the final size before measuring
const area = chart.chartArea;
const pitch = Math.min(area.width / weekCount, area.height / 7);
const slackX = (area.width - weekCount * pitch) / 2;
const slackY = (area.height - 7 * pitch) / 2;
chart.options.layout.padding = {
  top: MIN_PAD + slackY,
  bottom: MIN_PAD + slackY,
  left: LEFT_PAD + slackX,
  right: RIGHT_PAD + slackX,
};
chart.update();