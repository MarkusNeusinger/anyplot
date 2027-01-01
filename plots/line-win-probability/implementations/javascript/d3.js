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

// Teams and final score (home team first); invented game
const HOME = "Norvale";
const AWAY = "Eastmere";
const FINAL_SCORE = [104, 99];
const QUARTERS = 4;
const EVEN = 0.5;  // even odds: the reference line and the home/away split
const GAME_END = 48;  // minutes
const STEP = 0.5;  // one row per half minute
const SPREAD = 0.95;  // how sharply a lead moves the odds
const SEED = 20;

// Data
// Score margin of the home team at set minutes (the scoring story), between them interpolated
const leadMinutes = [0, 7, 12, 18, 24, 30, 36, 41, 44, 48];
const leadValues = [0, 6, 4, -7, -3, 2, -1, -4, 2, 5];
const leadAt = (minute) => {
  const k = Math.min(leadMinutes.findIndex((m) => m >= minute), leadMinutes.length - 1);
  if (k <= 0) return leadValues[0];
  const f = (minute - leadMinutes[k - 1]) / (leadMinutes[k] - leadMinutes[k - 1]);
  return leadValues[k - 1] + f * (leadValues[k] - leadValues[k - 1]);
};
const keyPlays = new Map([
  [7, "Norvale 9-2 run (18–12)"],
  [18, "Eastmere 10-2 run (37–44)"],
  [41, "Eastmere 3PT+foul (88–92)"],
  [44, "Norvale 3-PT (97–95)"],
]);
let lcg = SEED;
let wobble = 0;
const data = d3.range(0, GAME_END / STEP + 1).map((i) => {
  const minute = i * STEP;
  lcg = (lcg * 1664525 + 1013904223) % 4294967296;
  wobble = 0.6 * wobble + 0.5 * (lcg / 4294967296 - 0.5);
  const lead = leadAt(minute) + (keyPlays.has(minute) || minute === 0 ? 0 : wobble);
  const left = GAME_END - minute;
  // home win probability: logistic of the lead over the square root of the time left
  const prob = left === 0
    ? (lead > 0 ? 1 : lead < 0 ? 0 : EVEN)
    : 1 / (1 + Math.exp(-SPREAD * lead / Math.sqrt(left)));
  return { [MINUTE]: minute, [WIN_PROB]: Math.round(prob * 1000) / 1000, [EVENT]: keyPlays.get(minute) ?? null };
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
const valid = data.filter((d) => d[MINUTE] != null && d[WIN_PROB] != null);
const gameEnd = d3.max(valid, (d) => d[MINUTE]);
const quarterLen = gameEnd / QUARTERS;
const quarterEdges = d3.range(0, QUARTERS + 1).map((q) => q * quarterLen);
// Insert a point where the line crosses 50% so both fills meet it exactly there
const rows = [];
valid.forEach((d, i) => {
  const prev = valid[i - 1];
  if (prev && (prev[WIN_PROB] - EVEN) * (d[WIN_PROB] - EVEN) < 0) {
    const f = (EVEN - prev[WIN_PROB]) / (d[WIN_PROB] - prev[WIN_PROB]);
    rows.push({ [MINUTE]: prev[MINUTE] + f * (d[MINUTE] - prev[MINUTE]), [WIN_PROB]: EVEN, [EVENT]: null });
  }
  rows.push(d);
});
const keyEvents = valid.filter((d) => d[EVENT] != null);
const x = d3.scaleLinear().domain([0, gameEnd]).range([0, iw]);
const y = d3.scaleLinear().domain([0, 1]).range([ih, 0]);
const midY = y(EVEN);

// Area fills (min/max splits the fill at the 50% baseline; linear curve like the line)
const homeArea = d3.area()
  .x(d => x(d[MINUTE]))
  .y0(midY)
  .y1(d => Math.min(y(d[WIN_PROB]), midY));  // fills above 50% only

const awayArea = d3.area()
  .x(d => x(d[MINUTE]))
  .y0(midY)
  .y1(d => Math.max(y(d[WIN_PROB]), midY));  // fills below 50% only

// Win probability line
const lineGen = d3.line()
  .x(d => x(d[MINUTE]))
  .y(d => y(d[WIN_PROB]));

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

  // label ends left of its dot, on the side of the line that stays free
  g.append("text")
    .attr("x", cx - 12)
    .attr("y", above ? cy - 10 : cy + 24)
    .attr("text-anchor", "end")
    .attr("fill", t.ink)
    .style("font-size", "13px")
    .text(ev[EVENT]);
});

// Hover targets: one invisible dot per row with its time and probability
g.selectAll("circle.hover").data(valid).join("circle")
  .attr("class", "hover")
  .attr("cx", (d) => x(d[MINUTE])).attr("cy", (d) => y(d[WIN_PROB])).attr("r", 7)
  .attr("fill", "transparent")
  .append("title")
  .text((d) => `Minute ${d3.format(".1f")(d[MINUTE])}: ${HOME} win probability ${Math.round(d[WIN_PROB] * 100)}%${d[EVENT] ? " · " + d[EVENT] : ""}`);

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
