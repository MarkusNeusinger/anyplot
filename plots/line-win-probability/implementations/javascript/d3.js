// anyplot.ai
// line-win-probability: Win Probability Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

const margin = { top: 80, right: 160, bottom: 100, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const MINUTE = "Game Time (minutes)";  // role: game_time
const WIN_PROB = "Win Probability (Home Team)";  // role: win_probability
const EVENT = "Event";  // role: event

// Teams and final score (home team first)
// Synthetic NBA play-by-play win probability, one row per significant game event
const HOME = "Portland";
const AWAY = "Houston";
const FINAL_SCORE = [112, 108];
const QUARTERS = 4;
const EVEN = 0.5;  // even odds: the reference line and the home/away split

// Data
// Synthetic NBA play-by-play: win probability at key plays, sampled every 0.8 minutes
// with a small seeded wobble between them (fixed-seed LCG, so the data is deterministic)
const KEY_PLAYS = [
  [0, 0.5, null], [3.2, 0.56, null], [6.4, 0.62, "Portland 9-4 run"], [10.4, 0.66, null],
  [14.4, 0.58, null], [18.4, 0.4, "Houston 10-2 run"], [22.4, 0.46, null], [26.4, 0.53, null],
  [30.4, 0.59, null], [34.4, 0.54, null], [38.4, 0.5, null], [41.6, 0.36, "Houston 3PT+foul"],
  [43.2, 0.46, null], [44.8, 0.62, "Portland 3-PT"], [46.4, 0.84, null], [48, 1.0, null],
];
const makeLcg = (seed) => () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
const rand = makeLcg(7);
const baseline = (m) => {
  const j = Math.max(1, KEY_PLAYS.findIndex((k) => k[0] >= m));
  const [m0, p0] = KEY_PLAYS[j - 1];
  const [m1, p1] = KEY_PLAYS[j];
  return p0 + ((m - m0) / (m1 - m0)) * (p1 - p0);
};
const eventAt = new Map(KEY_PLAYS.filter((k) => k[2] != null).map((k) => [k[0], k[2]]));
const data = d3.range(0, 61).map((i) => {
  const minute = Math.round(i * 8) / 10;
  const keyed = KEY_PLAYS.some((k) => k[0] === minute);
  const wobble = keyed ? 0 : (rand() - 0.5) * 0.024;
  return { [MINUTE]: minute, [WIN_PROB]: Math.round((baseline(minute) + wobble) * 1000) / 1000, [EVENT]: eventAt.get(minute) ?? null };
});

// Plot

const HOME_COLOR = t.palette[0];  // #009E73 — Portland home team (Imprint position 1)
const AWAY_COLOR = t.palette[4];  // #AE3030 — Houston away team (semantic loss anchor)

// SVG
const svg = d3.select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);

const g = svg.append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const gameEnd = d3.max(data, (d) => d[MINUTE]);
const quarterLen = gameEnd / QUARTERS;
const quarterEdges = d3.range(0, QUARTERS + 1).map((q) => q * quarterLen);
const rows = data.filter((d) => d[MINUTE] != null && d[WIN_PROB] != null);
const keyEvents = rows.filter((d) => d[EVENT] != null);
const x = d3.scaleLinear().domain([0, gameEnd]).range([0, iw]);
const y = d3.scaleLinear().domain([0, 1]).range([ih, 0]);
const midY = y(EVEN);

// Area between the line and the 50% baseline; clipped above/below 50% so the fill
// changes exactly where the line's own curve crosses it
const lineArea = d3.area()
  .x(d => x(d[MINUTE]))
  .y0(midY)
  .y1(d => y(d[WIN_PROB]))
  .curve(d3.curveMonotoneX);

const lineGen = d3.line()
  .x(d => x(d[MINUTE]))
  .y(d => y(d[WIN_PROB]))
  .curve(d3.curveMonotoneX);

const defs = svg.append("defs");
defs.append("clipPath").attr("id", "clip-home").append("rect")
  .attr("x", 0).attr("y", 0).attr("width", iw).attr("height", midY);
defs.append("clipPath").attr("id", "clip-away").append("rect")
  .attr("x", 0).attr("y", midY).attr("width", iw).attr("height", ih - midY);

[["clip-home", HOME_COLOR], ["clip-away", AWAY_COLOR]].forEach(([clip, color]) => {
  g.append("path").datum(rows)
    .attr("clip-path", `url(#${clip})`)
    .attr("fill", color).attr("fill-opacity", 0.22)
    .attr("d", lineArea);
});

// Subtle horizontal grid lines at 25% and 75%
[0.25, 0.75].forEach(pct => {
  g.append("line")
    .attr("x1", 0).attr("x2", iw)
    .attr("y1", y(pct)).attr("y2", y(pct))
    .attr("stroke", t.grid).attr("stroke-width", 0.8);
});

// Quarter boundary vertical lines (dashed)
quarterEdges.slice(1, -1).forEach(qt => {
  g.append("line")
    .attr("x1", x(qt)).attr("x2", x(qt))
    .attr("y1", 0).attr("y2", ih)
    .attr("stroke", t.grid)
    .attr("stroke-width", 1)
    .attr("stroke-dasharray", "6,4");
});

// 50% reference line (prominent dashed)
g.append("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", midY).attr("y2", midY)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 2)
  .attr("stroke-dasharray", "8,4");

// Quarter period labels near top of chart area
d3.range(QUARTERS).forEach((i) => {
  g.append("text")
    .attr("x", x((quarterEdges[i] + quarterEdges[i + 1]) / 2)).attr("y", 18)
    .attr("text-anchor", "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "13px")
    .style("font-weight", "500")
    .text(`Q${i + 1}`);
});

// Win probability line (drawn on top of area fills)
g.append("path").datum(rows)
  .attr("fill", "none")
  .attr("stroke", t.ink)
  .attr("stroke-width", 2.5)
  .attr("d", lineGen);

// X-axis
const xAxis = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x)
    .tickValues(quarterEdges)
    .tickFormat(d => `${d}m`));

// Y-axis
const yAxis = g.append("g")
  .call(d3.axisLeft(y)
    .tickValues([0, 0.25, EVEN, 0.75, 1.0])
    .tickFormat(d => `${Math.round(d * 100)}%`));

// Style both axes
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll(".tick line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// "50%" label beside the reference line (right edge of chart area)
g.append("text")
  .attr("x", iw + 6).attr("y", midY + 5)
  .attr("fill", t.inkSoft)
  .style("font-size", "12px")
  .text("50%");

// Team name labels in the right margin
svg.append("text")
  .attr("x", margin.left + iw + 10)
  .attr("y", margin.top + midY - 38)
  .attr("fill", HOME_COLOR)
  .style("font-size", "14px")
  .style("font-weight", "600")
  .text(HOME);

svg.append("text")
  .attr("x", margin.left + iw + 10)
  .attr("y", margin.top + midY + 58)
  .attr("fill", AWAY_COLOR)
  .style("font-size", "14px")
  .style("font-weight", "600")
  .text(AWAY);

// Key event annotation markers and labels
keyEvents.forEach(ev => {
  const cx = x(ev[MINUTE]);
  const cy = y(ev[WIN_PROB]);
  const above = ev[WIN_PROB] >= EVEN;
  const color = above ? HOME_COLOR : AWAY_COLOR;

  g.append("circle")
    .attr("cx", cx).attr("cy", cy).attr("r", 6)
    .attr("fill", color)
    .attr("stroke", t.ink)
    .attr("stroke-width", 1.5);

  g.append("text")
    .attr("x", above ? cx - 10 : cx)
    .attr("y", above ? cy - 12 : cy + 26)
    .attr("text-anchor", above ? "end" : "middle")
    .attr("fill", t.inkSoft)
    .style("font-size", "12px")
    .text(ev[EVENT]);
});

// Final score annotation (upper-right corner)
svg.append("text")
  .attr("x", margin.left + iw)
  .attr("y", margin.top - 14)
  .attr("text-anchor", "end")
  .attr("fill", t.ink)
  .style("font-size", "14px")
  .style("font-weight", "600")
  .text(`Final: ${HOME} ${FINAL_SCORE[0]} – ${AWAY} ${FINAL_SCORE[1]}`);

// Axis labels
svg.append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 8)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(MINUTE);

svg.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(margin.top + ih / 2))
  .attr("y", 18)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(WIN_PROB);

// Title
const title = "line-win-probability · javascript · d3 · anyplot.ai";
const titleFontSize = title.length > 67 ? Math.round(22 * 67 / title.length) : 22;

svg.append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(title);
