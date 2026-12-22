// anyplot.ai
// timetable-weekly: Weekly Timetable with Event Blocks
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-22
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const toHours = (s) => {
  const [h, m] = String(s).split(":").map(Number);
  return h + (m || 0) / 60;
};
const clock = (h) => `${String(Math.floor(h + 1e-9)).padStart(2, "0")}:${String(Math.round((h % 1) * 60) % 60).padStart(2, "0")}`;

// Columns: set these to your data's column names
const DAY = "Day";  // role: day
const START = "Start";  // role: start
const END = "End";  // role: end
const TITLE = "Activity";  // role: title
const CATEGORY = "Programme";  // role: category

// Data: replace this block with your own records, one object per row
const data = [
  ["Monday", "07:30", "08:30", "Sunrise SUP", "Paddling"],
  ["Monday", "09:00", "12:00", "Dinghy course", "Sailing"],
  ["Monday", "10:00", "11:30", "Pirate camp", "Kids club"],
  ["Monday", "14:00", "16:00", "Kayak tour", "Paddling"],
  ["Monday", "16:00", "17:00", "Lake games", "Kids club"],
  ["Monday", "19:30", "21:30", "Welcome barbecue", "Evening"],
  ["Tuesday", "09:00", "12:00", "Dinghy course", "Sailing"],
  ["Tuesday", "09:30", "10:30", "Swim safety", "Kids club"],
  ["Tuesday", "13:30", "17:00", "Catamaran sailing", "Sailing"],
  ["Tuesday", "14:00", "15:30", "Canoe treasure hunt", "Kids club"],
  ["Tuesday", "15:00", "16:30", "SUP yoga", "Paddling"],
  ["Tuesday", "20:00", "21:30", "Sailing film night", "Evening"],
  ["Wednesday", "07:30", "08:30", "Sunrise SUP", "Paddling"],
  ["Wednesday", "10:00", "13:00", "Regatta training", "Sailing"],
  ["Wednesday", "14:00", "17:30", "Kayak tour to the island", "Paddling"],
  ["Wednesday", "18:00", "19:00", "Knot workshop", "Kids club"],
  ["Wednesday", "20:00", "22:00", "Lakeside concert", "Evening"],
  ["Thursday", "09:00", "12:00", "Dinghy course", "Sailing"],
  ["Thursday", "10:00", "11:30", "Pirate camp", "Kids club"],
  ["Thursday", "14:00", "16:00", "Canoe polo", "Paddling"],
  ["Thursday", "19:00", "20:30", "Stargazing on the jetty", "Evening"],
  ["Friday", "07:30", "08:30", "Sunrise SUP", "Paddling"],
  ["Friday", "09:00", "11:00", "Windsurf taster", "Sailing"],
  ["Friday", "11:00", "12:00", "Raft building", "Kids club"],
  ["Friday", "14:00", "17:00", "Club regatta", "Sailing"],
  ["Friday", "20:00", "22:00", "Captain's dinner", "Evening"],
  ["Saturday", "08:00", "12:00", "Family sailing day", "Sailing"],
  ["Saturday", "09:00", "10:30", "SUP taster", "Paddling"],
  ["Saturday", "10:30", "12:00", "Pirate camp", "Kids club"],
  ["Saturday", "15:00", "18:00", "Kayak picnic tour", "Paddling"],
  ["Saturday", "20:30", "22:00", "Bonfire on the beach", "Evening"],
  ["Sunday", "09:30", "11:00", "Kayak taster", "Paddling"],
  ["Sunday", "10:00", "12:00", "Junior regatta", "Kids club"],
  ["Sunday", "14:00", "16:00", "Free sailing", "Sailing"],
].map(([day, start, end, title, category]) => ({
  [DAY]: day, [START]: start, [END]: end, [TITLE]: title, [CATEGORY]: category,
}));

// Plot: reads only data and the constants above
const events = data
  .filter((d) => d[DAY] != null && d[START] != null && d[END] != null)
  .map((d) => ({ ...d, s: toHours(d[START]), e: toHours(d[END]) }))
  .filter((d) => Number.isFinite(d.s) && Number.isFinite(d.e) && d.e > d.s);

// Days in calendar order; columns that are not weekdays (rooms, stages) keep the data's order
const seen = [...new Set(events.map((d) => d[DAY]))];
const rank = (day) => (WEEKDAYS.includes(day) ? WEEKDAYS.indexOf(day) : WEEKDAYS.length + seen.indexOf(day));
const days = [...seen].sort((a, b) => rank(a) - rank(b));
const categories = [...new Set(events.map((d) => d[CATEGORY] ?? "Other"))];

// Lanes: events that overlap in a column share it side by side; touching events keep the full width
let clusterId = 0;
for (const day of days) {
  const dayEvents = events.filter((d) => d[DAY] === day).sort((a, b) => a.s - b.s || b.e - a.e);
  let laneEnds = [];
  let clusterEnd = -Infinity;
  for (const ev of dayEvents) {
    if (ev.s >= clusterEnd) {
      clusterId += 1;
      laneEnds = [];
    }
    const free = laneEnds.findIndex((end) => end <= ev.s);
    ev.lane = free === -1 ? laneEnds.length : free;
    ev.cluster = clusterId;
    laneEnds[ev.lane] = ev.e;
    clusterEnd = Math.max(clusterEnd, ev.e);
  }
}
for (const ev of events) {
  ev.lanes = Math.max(...events.filter((c) => c.cluster === ev.cluster).map((c) => c.lane)) + 1;
}

const COLUMN = 0.92;  // share of a day's slot that its blocks fill
const datasets = events.map((ev) => {
  const x0 = days.indexOf(ev[DAY]) - COLUMN / 2 + (COLUMN * ev.lane) / ev.lanes;
  const x1 = x0 + COLUMN / ev.lanes;
  return {
    label: ev[TITLE],
    category: ev[CATEGORY] ?? "Other",
    event: ev,
    data: [
      { x: x0, y: ev.s }, { x: x1, y: ev.s }, { x: x1, y: ev.e }, { x: x0, y: ev.e }, { x: x0, y: ev.s },
    ],
    backgroundColor: t.palette[categories.indexOf(ev[CATEGORY] ?? "Other")],
    borderColor: t.pageBg,
    borderWidth: 2,
    fill: "shape",
    showLine: true,
    tension: 0,
    pointRadius: 0,
    pointHitRadius: 0,
  };
});

const firstHour = Math.floor(Math.min(...events.map((d) => d.s)));
const lastHour = Math.ceil(Math.max(...events.map((d) => d.e)));

// Text inside the blocks: the ink that contrasts more with the fill, title first, time range when it fits
const luminance = (hex) => {
  const lin = [0, 1, 2].map((k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255)
    .map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
};
const DARK_INK = "#1A1A17";
const LIGHT_INK = "#FAF8F1";
const inkOn = (hex) => {
  if (typeof hex !== "string") return t.ink;  // a category past the palette has no Imprint color
  const l = luminance(hex);
  return (l + 0.05) / (luminance(DARK_INK) + 0.05) >= (luminance(LIGHT_INK) + 0.05) / (l + 0.05) ? DARK_INK : LIGHT_INK;
};

const blockLabels = {
  id: "blockLabels",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const pad = 6;
    chart.data.datasets.forEach((ds, i) => {
      if (!chart.isDatasetVisible(i)) return;
      const ev = ds.event;
      const left = scales.x.getPixelForValue(ds.data[0].x) + pad;
      const right = scales.x.getPixelForValue(ds.data[1].x) - pad;
      const top = scales.y.getPixelForValue(ev.s) + pad - 2;
      const bottom = scales.y.getPixelForValue(ev.e) - pad;
      const width = right - left;
      ctx.save();
      ctx.beginPath();
      ctx.rect(left, top, width, bottom - top);
      ctx.clip();
      ctx.fillStyle = inkOn(ds.backgroundColor);
      ctx.textBaseline = "top";
      // the type keeps its size in a narrow lane; a word wider than the lane breaks with a hyphen
      const size = 13;
      ctx.font = `600 ${size}px sans-serif`;
      const words = String(ev[TITLE] ?? "").split(" ").flatMap((word) => {
        const parts = [];
        let rest = word;
        while (ctx.measureText(rest).width > width && rest.length > 2) {
          let cut = rest.length - 1;
          while (cut > 1 && ctx.measureText(`${rest.slice(0, cut)}-`).width > width) cut -= 1;
          parts.push(`${rest.slice(0, cut)}-`);
          rest = rest.slice(cut);
        }
        return [...parts, rest];
      });
      const lines = [];
      for (const word of words) {
        const joined = lines.length ? `${lines[lines.length - 1]} ${word}` : word;
        if (lines.length && ctx.measureText(joined).width <= width) lines[lines.length - 1] = joined;
        else lines.push(word);
      }
      const lineHeight = size + 3;
      ctx.font = `${size - 1}px sans-serif`;
      const timeText = `${clock(ev.s)}–${clock(ev.e)}`;
      const timeLines = ctx.measureText(timeText).width <= width ? [timeText] : [`${clock(ev.s)}–`, clock(ev.e)];
      const room = Math.floor((bottom - top + 3) / lineHeight);
      ctx.font = `600 ${size}px sans-serif`;
      lines.slice(0, Math.max(1, room)).forEach((line, k) => ctx.fillText(line, left, top + k * lineHeight));
      if (room >= lines.length + timeLines.length) {
        ctx.font = `${size - 1}px sans-serif`;
        ctx.globalAlpha = 0.85;
        timeLines.forEach((line, k) => ctx.fillText(line, left, top + (lines.length + k) * lineHeight + 1));
      }
      ctx.restore();
    });
  },
};

const title = "Lakeside Watersports Week · timetable-weekly · javascript · chartjs · anyplot.ai";
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  plugins: [blockLabels],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 12, right: 24, top: 4, bottom: 8 } },
    interaction: { mode: "dataset", intersect: false },
    plugins: {
      title: {
        display: true,
        text: title,
        color: t.ink,
        font: { size: Math.max(15, Math.round((22 * 67) / Math.max(67, title.length))), weight: "600" },
        padding: { top: 6, bottom: 10 },
      },
      legend: {
        position: "bottom",
        labels: {
          color: t.ink,
          font: { size: 16 },
          boxWidth: 22,
          boxHeight: 16,
          padding: 22,
          generateLabels: (chart) =>
            categories.map((cat, i) => ({
              text: cat,
              fillStyle: t.palette[i],
              strokeStyle: t.palette[i],
              lineWidth: 0,
              fontColor: t.ink,
              hidden: chart.data.datasets.every((ds, k) => ds.category !== cat || !chart.isDatasetVisible(k)),
              category: cat,
            })),
        },
        onClick: (e, item, legend) => {
          const chart = legend.chart;
          chart.data.datasets.forEach((ds, k) => {
            if (ds.category === item.category) chart.setDatasetVisibility(k, item.hidden);
          });
          chart.update();
        },
      },
      tooltip: {
        callbacks: {
          title: (items) => items[0].dataset.label,
          label: (item) => {
            const ev = item.dataset.event;
            return `${ev[DAY]} ${clock(ev.s)}–${clock(ev.e)} · ${item.dataset.category}`;
          },
        },
        filter: (item) => item.dataIndex === 0,
      },
    },
    scales: {
      x: {
        type: "linear",
        position: "top",
        min: -0.5,
        max: days.length - 0.5,
        afterBuildTicks: (axis) => {
          axis.ticks = days.flatMap((_, i) => [{ value: i - 0.5 }, { value: i }]).concat({ value: days.length - 0.5 });
        },
        ticks: {
          color: t.ink,
          font: { size: 17, weight: "600" },
          autoSkip: false,
          maxRotation: 0,
          callback: (v) => (Number.isInteger(v) ? days[v] : ""),
        },
        grid: {
          color: (c) => (Number.isInteger(c.tick?.value) ? "transparent" : t.grid),
          drawTicks: false,
          lineWidth: 1.5,
        },
        border: { display: false },
      },
      y: {
        type: "linear",
        reverse: true,
        min: firstHour,
        max: lastHour,
        ticks: {
          stepSize: 1,
          color: t.inkSoft,
          font: { size: 14 },
          padding: 10,
          callback: (v) => clock(v),
        },
        grid: { color: t.grid, drawTicks: false },
        border: { display: false },
        title: { display: true, text: "Time of day", color: t.ink, font: { size: 16 } },
      },
    },
  },
});
