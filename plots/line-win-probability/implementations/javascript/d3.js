// anyplot.ai
// line-win-probability: Win Probability Chart
// Library: d3 7.9.0 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-21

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
const data = [
  { [MINUTE]: 0.0, [WIN_PROB]: 0.500, [EVENT]: null },
  { [MINUTE]: 1.0, [WIN_PROB]: 0.520, [EVENT]: null },
  { [MINUTE]: 2.0, [WIN_PROB]: 0.550, [EVENT]: null },
  { [MINUTE]: 3.5, [WIN_PROB]: 0.540, [EVENT]: null },
  { [MINUTE]: 5.0, [WIN_PROB]: 0.580, [EVENT]: null },
  { [MINUTE]: 6.0, [WIN_PROB]: 0.600, [EVENT]: "Portland 9-4 run" },
  { [MINUTE]: 7.0, [WIN_PROB]: 0.580, [EVENT]: null },
  { [MINUTE]: 8.5, [WIN_PROB]: 0.620, [EVENT]: null },
  { [MINUTE]: 10.0, [WIN_PROB]: 0.650, [EVENT]: null },
  { [MINUTE]: 11.5, [WIN_PROB]: 0.640, [EVENT]: null },
  { [MINUTE]: 12.0, [WIN_PROB]: 0.630, [EVENT]: null },
  { [MINUTE]: 13.0, [WIN_PROB]: 0.610, [EVENT]: null },
  { [MINUTE]: 14.5, [WIN_PROB]: 0.570, [EVENT]: null },
  { [MINUTE]: 16.0, [WIN_PROB]: 0.530, [EVENT]: null },
  { [MINUTE]: 17.0, [WIN_PROB]: 0.480, [EVENT]: null },
  { [MINUTE]: 18.0, [WIN_PROB]: 0.410, [EVENT]: "Houston 10-2 run" },
  { [MINUTE]: 19.0, [WIN_PROB]: 0.430, [EVENT]: null },
  { [MINUTE]: 20.0, [WIN_PROB]: 0.450, [EVENT]: null },
  { [MINUTE]: 21.0, [WIN_PROB]: 0.460, [EVENT]: null },
  { [MINUTE]: 22.0, [WIN_PROB]: 0.475, [EVENT]: null },
  { [MINUTE]: 23.0, [WIN_PROB]: 0.460, [EVENT]: null },
  { [MINUTE]: 24.0, [WIN_PROB]: 0.450, [EVENT]: null },
  { [MINUTE]: 25.0, [WIN_PROB]: 0.470, [EVENT]: null },
  { [MINUTE]: 26.5, [WIN_PROB]: 0.510, [EVENT]: null },
  { [MINUTE]: 28.0, [WIN_PROB]: 0.540, [EVENT]: null },
  { [MINUTE]: 29.0, [WIN_PROB]: 0.560, [EVENT]: null },
  { [MINUTE]: 30.0, [WIN_PROB]: 0.575, [EVENT]: null },
  { [MINUTE]: 31.5, [WIN_PROB]: 0.540, [EVENT]: null },
  { [MINUTE]: 33.0, [WIN_PROB]: 0.530, [EVENT]: null },
  { [MINUTE]: 34.5, [WIN_PROB]: 0.565, [EVENT]: null },
  { [MINUTE]: 36.0, [WIN_PROB]: 0.570, [EVENT]: null },
  { [MINUTE]: 37.0, [WIN_PROB]: 0.550, [EVENT]: null },
  { [MINUTE]: 38.5, [WIN_PROB]: 0.520, [EVENT]: null },
  { [MINUTE]: 39.5, [WIN_PROB]: 0.480, [EVENT]: null },
  { [MINUTE]: 40.5, [WIN_PROB]: 0.440, [EVENT]: null },
  { [MINUTE]: 41.0, [WIN_PROB]: 0.390, [EVENT]: "Houston 3PT+foul" },
  { [MINUTE]: 42.0, [WIN_PROB]: 0.430, [EVENT]: null },
  { [MINUTE]: 43.0, [WIN_PROB]: 0.500, [EVENT]: null },
  { [MINUTE]: 44.0, [WIN_PROB]: 0.580, [EVENT]: "Lillard 3-PT" },
  { [MINUTE]: 45.0, [WIN_PROB]: 0.680, [EVENT]: null },
  { [MINUTE]: 46.0, [WIN_PROB]: 0.750, [EVENT]: null },
  { [MINUTE]: 47.0, [WIN_PROB]: 0.820, [EVENT]: null },
  { [MINUTE]: 48.0, [WIN_PROB]: 0.850, [EVENT]: null },
];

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

// Area fills (Math.min/max trick splits fill at the 50% baseline)
const homeArea = d3.area()
  .x(d => x(d[MINUTE]))
  .y0(midY)
  .y1(d => Math.min(y(d[WIN_PROB]), midY))  // fills above 50% only
  .curve(d3.curveMonotoneX);

const awayArea = d3.area()
  .x(d => x(d[MINUTE]))
  .y0(midY)
  .y1(d => Math.max(y(d[WIN_PROB]), midY))  // fills below 50% only
  .curve(d3.curveMonotoneX);

// Win probability line
const lineGen = d3.line()
  .x(d => x(d[MINUTE]))
  .y(d => y(d[WIN_PROB]))
  .curve(d3.curveMonotoneX);

// Draw areas first (behind line)
g.append("path").datum(rows)
  .attr("fill", HOME_COLOR).attr("fill-opacity", 0.22)
  .attr("d", homeArea);

g.append("path").datum(rows)
  .attr("fill", AWAY_COLOR).attr("fill-opacity", 0.22)
  .attr("d", awayArea);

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
  .attr("stroke-width", 1.5)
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
    .attr("x", cx)
    .attr("y", above ? cy - 13 : cy + 24)
    .attr("text-anchor", "middle")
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
