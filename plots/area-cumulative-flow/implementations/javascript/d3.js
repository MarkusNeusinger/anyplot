// anyplot.ai
// area-cumulative-flow: Cumulative Flow Diagram for Workflow Analytics
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-18

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 100, right: 260, bottom: 90, left: 110 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const STAGE = "Stage"; // role: stage
const COUNT = "Cumulative Ticket Count"; // role: count

// Data: replace this block with your own records, one object per row
// Support-ticket lifecycle over a 90-day window. Each row is the CUMULATIVE
// count of tickets that have entered or passed through a stage by that day,
// so the earliest stage (Opened) is always >= every later stage.
const data = (() => {
  const out = [];
  let seed = 20260818;
  const lcg = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };

  const stageNames = ["Opened", "Triaged", "In Progress", "Waiting on Customer", "Resolved"];
  const advanceRate = [0.42, 0.38, 0.3, 0.24]; // share of the gap to the prior stage that advances per day
  const days = 90;

  // Deliberate bottleneck: the In-Progress -> Waiting-on-Customer transition
  // slows for two weeks, so "In Progress" widens. Deliberate drain: the
  // Waiting-on-Customer -> Resolved transition speeds up afterward, so
  // "Waiting on Customer" narrows.
  const effectiveRate = (idx, day) => {
    if (idx === 2 && day >= 35 && day < 49) return advanceRate[idx] * 0.28;
    if (idx === 3 && day >= 60 && day < 72) return Math.min(0.85, advanceRate[idx] * 2.3);
    return advanceRate[idx];
  };

  const cumulative = stageNames.map(() => new Array(days).fill(0));
  for (let i = 0; i < days; i += 1) {
    const dow = new Date(Date.UTC(2026, 4, 1 + i)).getUTCDay();
    const weekendDamp = dow === 0 || dow === 6 ? 0.4 : 1;
    const arrivals = Math.round((7 + 4 * Math.sin(i / 9)) * weekendDamp + lcg() * 4);
    cumulative[0][i] = (i === 0 ? 0 : cumulative[0][i - 1]) + Math.max(0, arrivals);

    for (let s = 1; s < stageNames.length; s += 1) {
      const own = i === 0 ? 0 : cumulative[s][i - 1];
      const gap = cumulative[s - 1][i] - own;
      const advance = Math.floor(gap * effectiveRate(s - 1, i) + lcg() * 1.5);
      cumulative[s][i] = own + Math.max(0, Math.min(gap, advance));
    }
  }

  for (let i = 0; i < days; i += 1) {
    const day = new Date(Date.UTC(2026, 4, 1 + i)).toISOString().slice(0, 10);
    stageNames.forEach((name, s) => {
      out.push({ [DATE]: day, [STAGE]: name, [COUNT]: cumulative[s][i] });
    });
  }
  return out;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DATE] != null && d[COUNT] != null);
const stages = [...new Set(rows.map((d) => d[STAGE]))]; // workflow order = order of appearance
const dayKeys = [...new Set(rows.map((d) => d[DATE]))];
const dates = dayKeys.map((k) => new Date(k));
const counts = d3.rollup(rows, (v) => v[0][COUNT], (d) => d[DATE], (d) => d[STAGE]);

// Colors: workflow position takes the palette position, except the terminal
// stage — the dominant, positive-outcome one — which takes lime (position 8)
// instead of position 5 (matte red, the reserved bad/error anchor), so a wall
// of the dominant color doesn't read as "a pile of problems".
const color = d3
  .scaleOrdinal()
  .domain(stages)
  .range(stages.map((_, i) => (i === stages.length - 1 && stages.length > 4 ? t.palette[7] : t.palette[i % t.palette.length])));

// Each stage's plotted band is its work-in-progress (WIP): the gap between its
// cumulative count and the next stage's; the terminal stage keeps its full count.
const stackData = dayKeys.map((k, i) => {
  const row = { date: dates[i] };
  stages.forEach((s, j) => {
    const own = counts.get(k).get(s) ?? 0;
    const next = j + 1 < stages.length ? (counts.get(k).get(stages[j + 1]) ?? 0) : 0;
    row[s] = own - next;
  });
  return row;
});

// Earliest stage on top, latest at the bottom; d3.stack() lays keys bottom-first.
const series = d3.stack().keys([...stages].reverse())(stackData);

// SVG mount
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales (UTC time axis)
const x = d3.scaleUtc().domain(d3.extent(dates)).range([0, iw]);
const y = d3
  .scaleLinear()
  .domain([0, d3.max(rows, (d) => d[COUNT])])
  .nice()
  .range([ih, 0]);

// Gridlines
g.append("g")
  .attr("class", "grid")
  .call(d3.axisLeft(y).tickSize(-iw).tickFormat(""))
  .call((sel) => sel.select(".domain").remove())
  .selectAll("line")
  .attr("stroke", t.grid);

// Bands
const area = d3
  .area()
  .x((d, i) => x(dates[i]))
  .y0((d) => y(d[0]))
  .y1((d) => y(d[1]));

g.selectAll("path.band")
  .data(series)
  .join("path")
  .attr("class", "band")
  .attr("fill", (d) => color(d.key))
  .attr("d", (d) => area(d));

// Axes
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(d3.utcWeek.every(2)).tickFormat(d3.utcFormat("%b %d")));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(6));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
xAxis.selectAll("text").attr("dy", "1.4em");

// Axis labels
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 68)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(DATE);

g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -80)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text(COUNT);

// Legend (workflow order, top stage first)
const legend = svg
  .append("g")
  .attr("transform", `translate(${margin.left + iw + 40}, ${margin.top + 20})`);

const legendRows = legend
  .selectAll("g")
  .data(stages)
  .join("g")
  .attr("transform", (_, i) => `translate(0, ${i * 34})`);

legendRows
  .append("rect")
  .attr("width", 18)
  .attr("height", 18)
  .attr("rx", 3)
  .attr("fill", (d) => color(d));

legendRows
  .append("text")
  .attr("x", 26)
  .attr("y", 14)
  .attr("fill", t.ink)
  .style("font-size", "15px")
  .text((d) => d);

// Title
const title = "Support Ticket Pipeline · area-cumulative-flow · javascript · d3 · anyplot.ai";
const titleFontSize = Math.max(16, Math.round(22 * Math.min(1, 67 / title.length)));
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(title);
