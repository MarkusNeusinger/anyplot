// anyplot.ai
// profile-semantic-differential: Semantic Differential Profile (Polarity Profile)
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 86/100 | Created: 2026-12-23
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants
const SCALE_MIN = 1;
const SCALE_MAX = 7;
const NEUTRAL = 4;

// Columns: set these to your data's column names
const ITEM_ORDER = "Item order";  // role: item_order
const LEFT_POLE = "Left word";  // role: left_pole
const RIGHT_POLE = "Right word";  // role: right_pole
const MUSEUM = "Museum";  // role: group
const MEAN_RATING = "Mean visitor rating (1 to 7)";  // role: mean_rating

// Data: replace this block with your own records, one object per row
const data = (() => {
  const pairs = [
    ["boring", "fascinating"],
    ["cramped", "spacious"],
    ["dim", "well lit"],
    ["confusing", "easy to follow"],
    ["dated", "modern"],
    ["crowded", "calm"],
    ["superficial", "in-depth"],
    ["hands-off", "hands-on"],
    ["cold", "welcoming"],
    ["overpriced", "good value"],
  ];
  const ratings = {
    "Velden Roman Fort Museum": [5.8, 3.1, 4.2, 4.9, 3.4, 4.6, 6.1, 2.7, 4.8, 5.2],
    "Orvane Bronze Age Hall": [4.6, 5.4, 5.9, 5.6, 6.2, 3.3, 4.1, 5.8, 5.0, 3.6],
    "Mirrow Hill Excavation Site": [6.3, 6.0, 3.0, 3.8, 2.9, 5.9, 5.5, 6.4, 6.1, 5.7],
  };
  return Object.entries(ratings).flatMap(([museum, values]) =>
    pairs.map(([left, right], i) => ({
      [ITEM_ORDER]: i + 1,
      [LEFT_POLE]: left,
      [RIGHT_POLE]: right,
      [MUSEUM]: museum,
      [MEAN_RATING]: values[i],
    })),
  );
})();

// Plot: reads only data and the constants above
const items = Array.from(
  d3.rollup(data, (rows) => rows[0], (d) => d[ITEM_ORDER]).values(),
).sort((a, b) => d3.ascending(a[ITEM_ORDER], b[ITEM_ORDER]));
const groups = Array.from(new Set(data.map((d) => d[MUSEUM])));
const color = d3.scaleOrdinal().domain(groups).range(t.palette);
const shapes = [d3.symbolCircle, d3.symbolSquare, d3.symbolTriangle, d3.symbolDiamond];
const shape = d3.scaleOrdinal().domain(groups).range(shapes);

const margin = { top: 150, right: 230, bottom: 96, left: 230 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

const x = d3.scaleLinear().domain([SCALE_MIN, SCALE_MAX]).range([0, iw]);
const y = d3.scalePoint().domain(items.map((d) => d[ITEM_ORDER])).range([0, ih]).padding(0.5);

// Row guides and the seven scale points
g.selectAll(".row-guide").data(items).join("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", (d) => y(d[ITEM_ORDER])).attr("y2", (d) => y(d[ITEM_ORDER]))
  .attr("stroke", t.grid).attr("stroke-width", 1);
const ticks = d3.range(SCALE_MIN, SCALE_MAX + 1);
g.selectAll(".scale-tick").data(ticks).join("line")
  .attr("x1", (d) => x(d)).attr("x2", (d) => x(d))
  .attr("y1", 0).attr("y2", ih)
  .attr("stroke", t.grid).attr("stroke-width", 1);

// Neutral middle
g.append("line")
  .attr("x1", x(NEUTRAL)).attr("x2", x(NEUTRAL)).attr("y1", -14).attr("y2", ih)
  .attr("stroke", t.inkSoft).attr("stroke-width", 1.5).attr("stroke-dasharray", "6 5")
  .attr("opacity", 0.7);
g.append("text")
  .attr("x", x(NEUTRAL)).attr("y", -22).attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "14px").style("font-style", "italic")
  .text(`neutral (${NEUTRAL})`);

// Shared rating axis
const axis = g.append("g").attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).tickValues(ticks).tickFormat(d3.format("d")).tickSize(0).tickPadding(12));
axis.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
axis.select(".domain").attr("stroke", t.inkSoft);
g.append("text")
  .attr("x", iw / 2).attr("y", ih + 64).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "16px").text(MEAN_RATING);

// Word pairs beside the two ends of each row
g.selectAll(".left-pole").data(items).join("text")
  .attr("x", -22).attr("y", (d) => y(d[ITEM_ORDER])).attr("dy", "0.35em")
  .attr("text-anchor", "end").attr("fill", t.ink).style("font-size", "17px")
  .text((d) => d[LEFT_POLE]);
g.selectAll(".right-pole").data(items).join("text")
  .attr("x", iw + 22).attr("y", (d) => y(d[ITEM_ORDER])).attr("dy", "0.35em")
  .attr("text-anchor", "start").attr("fill", t.ink).style("font-size", "17px")
  .text((d) => d[RIGHT_POLE]);

// One profile per museum: straight segments top to bottom, a marker on every row
const line = d3.line()
  .defined((d) => d[MEAN_RATING] != null)
  .x((d) => x(d[MEAN_RATING])).y((d) => y(d[ITEM_ORDER]))
  .curve(d3.curveLinear);
const byGroup = d3.group(data, (d) => d[MUSEUM]);
for (const museum of groups) {
  const rows = byGroup.get(museum).slice().sort((a, b) => d3.ascending(a[ITEM_ORDER], b[ITEM_ORDER]));
  g.append("path").datum(rows.filter((d) => d[MEAN_RATING] != null))
    .attr("d", line).attr("fill", "none")
    .attr("stroke", color(museum)).attr("stroke-width", 3.5).attr("stroke-linejoin", "round")
    .attr("opacity", 0.9);
}
g.selectAll(".marker").data(data.filter((d) => d[MEAN_RATING] != null && y(d[ITEM_ORDER]) != null)).join("path")
  .attr("transform", (d) => `translate(${x(d[MEAN_RATING])},${y(d[ITEM_ORDER])})`)
  .attr("d", (d) => d3.symbol(shape(d[MUSEUM]), 300)())
  .attr("fill", (d) => color(d[MUSEUM]))
  .attr("stroke", t.pageBg).attr("stroke-width", 2);

// Legend: museum names with their color and marker shape
const legend = svg.append("g").attr("transform", `translate(${width / 2},${92})`);
const entryGap = 44;
const entries = legend.selectAll(".entry").data(groups).join("g");
entries.append("line").attr("x1", -16).attr("x2", 16)
  .attr("stroke", (d) => color(d)).attr("stroke-width", 3.5);
entries.append("path").attr("d", (d) => d3.symbol(shape(d), 220)())
  .attr("fill", (d) => color(d)).attr("stroke", t.pageBg).attr("stroke-width", 2);
entries.append("text").attr("x", 26).attr("dy", "0.35em")
  .attr("fill", t.inkSoft).style("font-size", "16px").text((d) => d);
const widths = entries.nodes().map((n) => n.getBBox().width);
const total = d3.sum(widths) + entryGap * (groups.length - 1);
const offsets = d3.cumsum([0, ...widths.slice(0, -1).map((w) => w + entryGap)]);
entries.attr("transform", (d, i) => `translate(${-total / 2 + offsets[i] + 16},0)`);

// Title
svg.append("text").attr("x", width / 2).attr("y", 48).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "24px").style("font-weight", "600")
  .text("profile-semantic-differential · javascript · d3 · anyplot.ai");
