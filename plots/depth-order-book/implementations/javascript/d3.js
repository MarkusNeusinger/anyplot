// anyplot.ai
// depth-order-book: Order Book Depth Chart
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const theme = window.ANYPLOT_THEME;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 80, right: 60, bottom: 90, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Imprint palette: bid = green (palette[0]), ask = red (palette[4], semantic sell/loss)
const BID_COLOR = t.palette[0];
const ASK_COLOR = t.palette[4];
// Fill opacity raised in dark mode: translucent fills nearly vanish on #1A1A17
const BID_FILL_OPACITY = theme === "dark" ? 0.26 : 0.18;
const ASK_FILL_OPACITY = theme === "dark" ? 0.34 : 0.18;

// Columns: set these to your data's column names
const PRICE = "price"; // role: price
const QUANTITY = "quantity"; // role: quantity
const SIDE = "side"; // role: side
const BID = "bid";
const ASK = "ask";

// Data: replace this block with your own records, one object per row
let lcg = 42; // Park-Miller LCG: deterministic, no Date or Math.random
const rnd = () => { lcg = (lcg * 16807) % 2147483647; return lcg / 2147483647; };
// ZORNIQ/USD snapshot (an invented coin), 5 USD tick: bid levels step down from 59,990, ask levels step up from 60,010
const levels = (side, best, step, walls) => d3.range(50).map((i) => ({
  [PRICE]: best + step * i * 5,
  [QUANTITY]: (0.4 + rnd() * 1.6) * (walls.includes(i) ? 7 : 1), // resting support / resistance walls
  [SIDE]: side,
}));
const data = [...levels(BID, 59990, -1, [9, 21, 38]), ...levels(ASK, 60010, 1, [7, 18, 34])];

// Plot: reads only data and the constants above
// The side group with the lower prices holds the bids, the other the asks
const sides = d3.groups(
  data.filter((d) => d[PRICE] != null && d[QUANTITY] != null),
  (d) => d[SIDE]
).sort((a, b) => d3.mean(a[1], (d) => d[PRICE]) - d3.mean(b[1], (d) => d[PRICE]));
// Per side, accumulate quantity from the best price outward
const sideLevels = (rows, bestFirst) => {
  rows = rows.slice().sort(bestFirst);
  const cum = d3.cumsum(rows, (d) => d[QUANTITY]);
  const wallMin = 2 * d3.median(rows, (d) => d[QUANTITY]);
  return rows.map((d, i) => ({ atPrice: d[PRICE], cumTotal: cum[i], wall: d[QUANTITY] > wallMin }));
};
const bidLevels = sideLevels(sides[0][1], (a, b) => b[PRICE] - a[PRICE]);
const askLevels = sideLevels(sides.at(-1)[1], (a, b) => a[PRICE] - b[PRICE]);
const bidWalls = bidLevels.filter((d) => d.wall);
const askWalls = askLevels.filter((d) => d.wall);

const BEST_BID = bidLevels[0].atPrice;
const BEST_ASK = askLevels[0].atPrice;
const MID_PRICE = (BEST_BID + BEST_ASK) / 2;
const maxCumQty = d3.max([bidLevels.at(-1).cumTotal, askLevels.at(-1).cumTotal]);

// Area data ascending in price: bids worst→best, asks best→worst
// No sentinel at mid price — the gap between best bid and best ask stays visible
const bidAreaData = bidLevels.slice().reverse();
const askAreaData = askLevels;

// Scales — symmetric around mid price for balanced visual
const halfRange = d3.max([
  MID_PRICE - bidLevels.at(-1).atPrice,
  askLevels.at(-1).atPrice - MID_PRICE
]) * 1.04;
const x = d3.scaleLinear()
  .domain([MID_PRICE - halfRange, MID_PRICE + halfRange])
  .range([0, iw]);
const y = d3.scaleLinear()
  .domain([0, maxCumQty * 1.08])
  .range([ih, 0]);

// SVG root
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Y-axis grid lines (rendered first so they sit behind data)
g.append("g")
  .call(d3.axisLeft(y).ticks(6).tickSize(-iw).tickFormat(""))
  .call(gg => gg.select(".domain").remove())
  .call(gg => gg.selectAll(".tick line").attr("stroke", t.grid));

// Bid-ask spread gap highlight — narrow shaded rect between best bid and best ask
g.append("rect")
  .attr("x", x(BEST_BID))
  .attr("y", 0)
  .attr("width", Math.max(0, x(BEST_ASK) - x(BEST_BID)))
  .attr("height", ih)
  .attr("fill", t.grid)
  .attr("fill-opacity", 0.4);

// Step-area and step-line generators (curveStepAfter gives left-continuous staircase)
// Bids ascend worst→best, so curveStepBefore puts each rise exactly at its level's price and
// extends the plateau to the left, to the next worse level; asks ascend best→worst, so
// curveStepAfter does the same toward the right.
const areaFor = (curve) => d3.area().curve(curve)
  .x(d => x(d.atPrice)).y0(ih).y1(d => y(d.cumTotal));
const lineFor = (curve) => d3.line().curve(curve)
  .x(d => x(d.atPrice)).y(d => y(d.cumTotal));

// Bid semi-transparent fill
g.append("path").datum(bidAreaData)
  .attr("fill", BID_COLOR).attr("fill-opacity", BID_FILL_OPACITY)
  .attr("d", areaFor(d3.curveStepBefore));
// Bid outline stroke
g.append("path").datum(bidAreaData)
  .attr("fill", "none").attr("stroke", BID_COLOR).attr("stroke-width", 2)
  .attr("d", lineFor(d3.curveStepBefore));

// Ask semi-transparent fill
g.append("path").datum(askAreaData)
  .attr("fill", ASK_COLOR).attr("fill-opacity", ASK_FILL_OPACITY)
  .attr("d", areaFor(d3.curveStepAfter));
// Ask outline stroke
g.append("path").datum(askAreaData)
  .attr("fill", "none").attr("stroke", ASK_COLOR).attr("stroke-width", 2)
  .attr("d", lineFor(d3.curveStepAfter));

// Hover: one invisible hit area per level, spanning its plateau up to the cumulative height
const tip = d3.select("#container").append("div")
  .style("position", "absolute").style("pointer-events", "none").style("display", "none")
  .style("padding", "6px 10px").style("border-radius", "4px").style("font-size", "14px")
  .style("background", t.elevatedBg).style("color", t.ink).style("border", `1px solid ${t.grid}`);
const hitAreas = (levelRows, sideName, xEdge) => levelRows.map((d, i) => {
  const next = levelRows[i + 1] ? levelRows[i + 1].atPrice : d.atPrice + (d.atPrice - levelRows[i - 1].atPrice);
  return { ...d, side: sideName, x0: Math.min(xEdge(d.atPrice), xEdge(next)), x1: Math.max(xEdge(d.atPrice), xEdge(next)) };
});
g.selectAll(".hit").data([...hitAreas(bidLevels, "Bid", x), ...hitAreas(askLevels, "Ask", x)]).join("rect")
  .attr("class", "hit").attr("fill", "transparent")
  .attr("x", d => d.x0).attr("width", d => d.x1 - d.x0)
  .attr("y", d => y(d.cumTotal)).attr("height", d => ih - y(d.cumTotal))
  .on("mousemove", (event, d) => tip.style("display", "block")
    .style("left", `${event.offsetX + 14}px`).style("top", `${event.offsetY + 14}px`)
    .text(`${d.side} at $${plainPrice(d.atPrice)} · cumulative ${plainPrice(d.cumTotal)} ZORNIQ`))
  .on("mouseleave", () => tip.style("display", "none"));

// Wall annotations — D3 data join renders callout lines + price labels at support/resistance
const priceLabel = d3.format("$,.2~f");
const plainPrice = d3.format(",.2~f");
const WALL_TICK_LEN = 34;

g.selectAll(".bid-wall").data(bidWalls).join("g")
  .attr("class", "bid-wall")
  .call(sel => sel.append("line")
    .attr("x1", d => x(d.atPrice)).attr("y1", d => y(d.cumTotal) - 4)
    .attr("x2", d => x(d.atPrice)).attr("y2", d => y(d.cumTotal) - WALL_TICK_LEN)
    .attr("stroke", BID_COLOR).attr("stroke-width", 1.5).attr("opacity", 0.7))
  .call(sel => sel.append("text")
    .attr("x", d => x(d.atPrice)).attr("y", d => y(d.cumTotal) - WALL_TICK_LEN - 5)
    .attr("text-anchor", "middle").attr("fill", t.ink)
    .style("font-size", "14px").style("font-weight", "500")
    .text(d => priceLabel(d.atPrice)));

g.selectAll(".ask-wall").data(askWalls).join("g")
  .attr("class", "ask-wall")
  .call(sel => sel.append("line")
    .attr("x1", d => x(d.atPrice)).attr("y1", d => y(d.cumTotal) - 4)
    .attr("x2", d => x(d.atPrice)).attr("y2", d => y(d.cumTotal) - WALL_TICK_LEN)
    .attr("stroke", ASK_COLOR).attr("stroke-width", 1.5).attr("opacity", 0.7))
  .call(sel => sel.append("text")
    .attr("x", d => x(d.atPrice)).attr("y", d => y(d.cumTotal) - WALL_TICK_LEN - 5)
    .attr("text-anchor", "middle").attr("fill", t.ink)
    .style("font-size", "14px").style("font-weight", "500")
    .text(d => priceLabel(d.atPrice)));

// Mid-price dashed vertical line
const midX = x(MID_PRICE);
g.append("line")
  .attr("x1", midX).attr("y1", 0)
  .attr("x2", midX).attr("y2", ih)
  .attr("stroke", t.inkSoft).attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "8,5").attr("opacity", 0.8);

// Mid-price and spread annotation (left of the dashed line, near top)
g.append("text")
  .attr("x", midX - 12).attr("y", 22)
  .attr("text-anchor", "end").attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(`Mid: $${plainPrice(MID_PRICE)}`);
g.append("text")
  .attr("x", midX - 12).attr("y", 44)
  .attr("text-anchor", "end").attr("fill", t.inkSoft)
  .style("font-size", "13px")
  .text(`Spread: $${plainPrice(BEST_ASK - BEST_BID)}`);

// X-axis
const xAxis = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(8).tickFormat(d3.format("$,")));

// Y-axis
const yAxis = g.append("g")
  .call(d3.axisLeft(y).ticks(6).tickFormat(d => d.toFixed(0)));

for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll(".tick line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// Axis labels
g.append("text")
  .attr("x", iw / 2).attr("y", ih + 58)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Price (USD)");

g.append("text")
  .attr("transform", `translate(-65,${ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Cumulative Volume (ZORNIQ)");

// Legend (top-right of plot area)
const legendX = iw - 210;
const legendY = 20;
[
  { color: BID_COLOR, label: "Bids (Buy Orders)" },
  { color: ASK_COLOR, label: "Asks (Sell Orders)" },
].forEach(({ color, label }, i) => {
  const ly = legendY + i * 32;
  g.append("rect")
    .attr("x", legendX).attr("y", ly - 11)
    .attr("width", 24).attr("height", 14).attr("rx", 2)
    .attr("fill", color).attr("fill-opacity", 0.2);
  g.append("line")
    .attr("x1", legendX).attr("y1", ly - 4)
    .attr("x2", legendX + 24).attr("y2", ly - 4)
    .attr("stroke", color).attr("stroke-width", 2);
  g.append("text")
    .attr("x", legendX + 32).attr("y", ly)
    .attr("fill", t.ink).style("font-size", "14px")
    .text(label);
});

// Title
svg.append("text")
  .attr("x", width / 2).attr("y", 50)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "22px").style("font-weight", "600")
  .text("depth-order-book · javascript · d3 · anyplot.ai");
