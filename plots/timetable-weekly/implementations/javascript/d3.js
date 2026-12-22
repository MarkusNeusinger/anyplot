// anyplot.ai
// timetable-weekly: Weekly Timetable with Event Blocks
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-22
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 120, right: 40, bottom: 40, left: 96 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants
const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const toMinutes = (s) => {
  const [h, m] = s.split(":").map(Number);
  return h * 60 + m;
};
const clock = (m) => `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;

// Greedy word wrap: the probe tspan measures each candidate line
const wrapLines = (probe, words, boxW) => {
  const lines = [];
  let line = "";
  for (const w of words) {
    const next = line ? `${line} ${w}` : w;
    if (line && probe.text(next).node().getComputedTextLength() > boxW) {
      lines.push(line);
      line = w;
    } else {
      line = next;
    }
  }
  if (line) lines.push(line);
  return lines;
};

// Columns: set these to your data's column names
const DAY = "Day";  // role: day
const START = "Start";  // role: start
const END = "End";  // role: end
const TITLE = "Session";  // role: title
const CATEGORY = "Programme";  // role: category

// Data: replace this block with your own records, one object per row
const data = [
  ["Monday", "06:30", "08:00", "Early lap swim", "Lap swimming"],
  ["Monday", "09:00", "10:00", "Aqua aerobics", "Fitness"],
  ["Monday", "16:00", "17:00", "Learn to swim 5–7", "Kids"],
  ["Monday", "16:30", "17:30", "Junior squad", "Kids"],
  ["Monday", "18:30", "19:30", "Deep-water running", "Fitness"],
  ["Tuesday", "06:30", "08:00", "Early lap swim", "Lap swimming"],
  ["Tuesday", "10:00", "11:00", "Aqua yoga", "Wellness"],
  ["Tuesday", "17:00", "18:00", "Learn to swim 8–11", "Kids"],
  ["Tuesday", "19:00", "20:30", "Masters training", "Lap swimming"],
  ["Wednesday", "06:30", "08:00", "Early lap swim", "Lap swimming"],
  ["Wednesday", "09:00", "10:00", "Aqua aerobics", "Fitness"],
  ["Wednesday", "09:30", "10:30", "Parent & baby splash", "Kids"],
  ["Wednesday", "12:00", "13:00", "Lunchtime lengths", "Lap swimming"],
  ["Wednesday", "18:00", "19:30", "Sauna & steam evening", "Wellness"],
  ["Thursday", "06:30", "08:00", "Early lap swim", "Lap swimming"],
  ["Thursday", "10:00", "11:00", "Aqua yoga", "Wellness"],
  ["Thursday", "11:00", "12:00", "Gentle aqua 60+", "Fitness"],
  ["Thursday", "17:00", "18:00", "Learn to swim 8–11", "Kids"],
  ["Thursday", "19:00", "20:30", "Masters training", "Lap swimming"],
  ["Friday", "06:30", "08:00", "Early lap swim", "Lap swimming"],
  ["Friday", "09:00", "10:00", "Aqua aerobics", "Fitness"],
  ["Friday", "16:00", "18:00", "Inflatable fun session", "Kids"],
  ["Friday", "17:00", "18:00", "Aqua HIIT", "Fitness"],
  ["Friday", "18:00", "19:30", "Lane swim", "Lap swimming"],
  ["Saturday", "08:00", "09:30", "Junior squad", "Kids"],
  ["Saturday", "10:00", "12:00", "Family open swim", "Kids"],
  ["Saturday", "10:30", "11:30", "Aqua zumba", "Fitness"],
  ["Saturday", "14:00", "15:30", "Relax & float", "Wellness"],
  ["Sunday", "09:00", "10:30", "Long-distance swim", "Lap swimming"],
  ["Sunday", "11:00", "13:00", "Family open swim", "Kids"],
  ["Sunday", "16:00", "17:00", "Aqua yoga", "Wellness"],
].map(([day, start, end, title, category]) => ({
  [DAY]: day, [START]: start, [END]: end, [TITLE]: title, [CATEGORY]: category,
}));

// Plot: reads only data and the constants above
const events = data
  .filter((d) => d[DAY] != null && d[START] != null && d[END] != null)
  .map((d) => ({ ...d, s: toMinutes(d[START]), e: toMinutes(d[END]) }))
  .filter((d) => d.e > d.s);

// Columns in calendar order; unknown column names (rooms, stages) keep their order of appearance
const seen = [...new Set(events.map((d) => d[DAY]))];
const days = [
  ...WEEKDAYS.filter((w) => seen.includes(w)),
  ...seen.filter((w) => !WEEKDAYS.includes(w)),
];
const categories = [...new Set(events.map((d) => d[CATEGORY] ?? "Other"))];
const color = d3.scaleOrdinal().domain(categories).range(t.palette);

// Side-by-side lanes: events in one overlap cluster share the column width; touching events don't overlap
for (const day of days) {
  const dayEvents = events.filter((d) => d[DAY] === day).sort((a, b) => a.s - b.s || b.e - a.e);
  let cluster = [];
  let clusterEnd = -Infinity;
  const closeCluster = () => {
    const lanes = d3.max(cluster, (d) => d.lane) + 1;
    for (const d of cluster) d.lanes = lanes;
  };
  for (const ev of dayEvents) {
    if (ev.s >= clusterEnd && cluster.length) {
      closeCluster();
      cluster = [];
    }
    const laneEnds = [];
    for (const c of cluster) laneEnds[c.lane] = Math.max(laneEnds[c.lane] ?? -Infinity, c.e);
    let lane = laneEnds.findIndex((end) => end <= ev.s);
    if (lane < 0) lane = laneEnds.length;
    ev.lane = lane;
    cluster.push(ev);
    clusterEnd = Math.max(clusterEnd, ev.e);
  }
  if (cluster.length) closeCluster();
}

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height)
  .style("font-family", "system-ui, -apple-system, 'Segoe UI', sans-serif");
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales: the earliest full hour at the top, the latest at the bottom
const t0 = Math.floor(d3.min(events, (d) => d.s) / 60) * 60;
const t1 = Math.ceil(d3.max(events, (d) => d.e) / 60) * 60;
const y = d3.scaleLinear().domain([t0, t1]).range([0, ih]);
const x = d3.scaleBand().domain(days).range([0, iw]).paddingInner(0.06);

// Hour lines across all columns and hour labels down the left edge
const hours = d3.range(t0, t1 + 1, 60);
g.append("g").selectAll("line").data(hours).join("line")
  .attr("x1", 0).attr("x2", iw).attr("y1", (h) => y(h)).attr("y2", (h) => y(h))
  .attr("stroke", t.grid).attr("stroke-width", 1);
g.append("g").selectAll("text").data(hours).join("text")
  .attr("x", -14).attr("y", (h) => y(h)).attr("dy", "0.35em").attr("text-anchor", "end")
  .attr("fill", t.inkSoft).style("font-size", "15px").style("font-variant-numeric", "tabular-nums")
  .text(clock);

// Day columns with their headers
g.append("g").selectAll("rect").data(days).join("rect")
  .attr("x", (d) => x(d)).attr("y", 0).attr("width", x.bandwidth()).attr("height", ih)
  .attr("fill", t.ink).attr("fill-opacity", 0.025);
g.append("g").selectAll("text").data(days).join("text")
  .attr("x", (d) => x(d) + x.bandwidth() / 2).attr("y", -16).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "17px").style("font-weight", "600")
  .text((d) => d);

// Event blocks
const gap = 3;
const blocks = g.append("g").selectAll("g").data(events).join("g")
  .attr("transform", (d) => {
    const laneW = x.bandwidth() / d.lanes;
    return `translate(${x(d[DAY]) + d.lane * laneW + gap / 2},${y(d.s) + gap / 2})`;
  });
blocks.append("rect")
  .attr("width", (d) => x.bandwidth() / d.lanes - gap)
  .attr("height", (d) => y(d.e) - y(d.s) - gap)
  .attr("rx", 5)
  .attr("fill", (d) => color(d[CATEGORY] ?? "Other"))
  .attr("stroke", t.pageBg).attr("stroke-width", 1);

// Title and time range inside each block, fitted to the block's width and height
const labels = blocks.append("text")
  .attr("fill", (d) => (d3.lab(color(d[CATEGORY] ?? "Other")).l > 50 ? "#1A1A17" : "#FAF8F1"));
labels.each(function (d) {
  const node = d3.select(this);
  const padX = 8;
  const boxW = x.bandwidth() / d.lanes - gap - 2 * padX;
  const boxH = y(d.e) - y(d.s) - gap;
  const words = String(d[TITLE] ?? "").split(/\s+/);
  const probe = node.append("tspan").style("font-weight", "600");
  // The largest title size at which the whole title wraps into the block, never shortened
  let size = 14;
  let lines = [];
  for (const s of [14, 13, 12, 11]) {
    size = s;
    probe.style("font-size", `${s}px`);
    lines = wrapLines(probe, words, boxW);
    if (lines.length * (s + 3) + 10 <= boxH) break;
  }
  probe.remove();
  const lineH = size + 3;
  lines.forEach((l, i) => {
    node.append("tspan").attr("x", padX).attr("y", 7 + size + i * lineH)
      .style("font-size", `${size}px`).style("font-weight", "600").text(l);
  });
  // Time range under the title: one line when it fits the width, otherwise two smaller lines
  const free = boxH - (7 + size + (lines.length - 1) * lineH) - 6;
  const range = [clock(d.s), clock(d.e)];
  const timeY = 7 + size + (lines.length - 1) * lineH;
  for (const [s, parts] of [[13, [`${range[0]}–${range[1]}`]], [12, [`${range[0]}–${range[1]}`]], [11, [`${range[0]}–${range[1]}`]], [12, [`${range[0]}–`, range[1]]], [11, [`${range[0]}–`, range[1]]]]) {
    const need = parts.length * (s + 2) + 2;
    if (need > free) continue;
    const time = node.append("tspan").style("font-size", `${s}px`).attr("fill-opacity", 0.9)
      .style("font-variant-numeric", "tabular-nums");
    const widest = d3.max(parts, (p) => time.text(p).node().getComputedTextLength());
    if (widest > boxW) {
      time.remove();
      continue;
    }
    time.remove();
    parts.forEach((p, i) => {
      node.append("tspan").attr("x", padX).attr("y", timeY + 3 + (i + 1) * (s + 2) - 2)
        .style("font-size", `${s}px`).attr("fill-opacity", 0.9)
        .style("font-variant-numeric", "tabular-nums").text(p);
    });
    break;
  }
});

// Legend: one swatch per category, top right
const legend = svg.append("g").attr("transform", `translate(${width - margin.right},${58})`);
let lx = 0;
for (const cat of [...categories].reverse()) {
  const item = legend.append("g");
  const label = item.append("text").attr("x", 0).attr("y", 0).attr("dy", "0.35em").attr("text-anchor", "end")
    .attr("fill", t.inkSoft).style("font-size", "15px").text(cat);
  const w = label.node().getComputedTextLength();
  item.append("rect").attr("x", -w - 26).attr("y", -9).attr("width", 18).attr("height", 18).attr("rx", 4)
    .attr("fill", color(cat));
  item.attr("transform", `translate(${-lx},0)`);
  lx += w + 26 + 28;
}

// Title
svg.append("text").attr("x", margin.left).attr("y", 60).attr("dy", "0.35em")
  .attr("fill", t.ink).style("font-size", "18px").style("font-weight", "600")
  .text("Aquatic Center Weekly Programme · timetable-weekly · javascript · d3 · anyplot.ai");
