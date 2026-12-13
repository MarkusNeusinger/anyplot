// anyplot.ai
// subplot-grid: Subplot Grid Layout
// Library: d3 7.9.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-09

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Small fixed-seed LCG — the browser has no seeded RNG.
function makeLcg(seed) {
  let state = seed >>> 0;
  return function () {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

// Columns: set these to your data's column names
const DAY = "Trading day"; // role: x
const PRICE = "Close price (USD)"; // role: y
const VOLUME = "Volume (shares)"; // second measure
const RETURN = "Daily return (%)"; // third measure

// Data: replace this block with your own records, one row per trading day
const rand = makeLcg(20260909);
let price = 150;
const data = d3.range(60).map((i) => {
  const pctChange = (rand() - 0.47) * 3.4; // percent, slight upward drift
  price *= 1 + pctChange / 100;
  const volume = (1.1 + Math.abs(pctChange) * 0.55) * 1e6 * (0.75 + rand() * 0.5);
  return { [DAY]: i + 1, [PRICE]: price, [VOLUME]: volume, [RETURN]: pctChange };
});

// Plot: reads only data and the constants above
const priceColor = t.palette[0]; // #009E73 — brand green, headline series
const volumeColor = t.palette[1];
const upColor = t.palette[0]; // finance convention: up/profit -> green
const downColor = t.palette[4]; // finance convention: down/loss -> matte red
const days = data.map((d) => d[DAY]);
const returns = data.map((d) => d[RETURN]).filter((v) => v != null);
const volumeRows = data.filter((d) => d[VOLUME] != null);
const scatterRows = data.filter((d) => d[VOLUME] != null && d[RETURN] != null);
const dayTick = (d) => (d - d3.min(days)) % 15 === 0;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Diagonal hatch pattern gives "down day" a texture cue in addition to color,
// so red-green color-vision-deficient viewers can still tell up/down apart.
const hatchDownId = "hatch-down";
svg
  .append("defs")
  .append("pattern")
  .attr("id", hatchDownId)
  .attr("width", 8)
  .attr("height", 8)
  .attr("patternUnits", "userSpaceOnUse")
  .attr("patternTransform", "rotate(45)")
  .call((p) => {
    p.append("rect").attr("width", 8).attr("height", 8).attr("fill", downColor);
    p.append("rect").attr("width", 4).attr("height", 8).attr("fill", t.pageBg);
  });

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "26px")
  .style("font-weight", "600")
  .text("subplot-grid · javascript · d3 · anyplot.ai");

// Grid geometry (2x2, independent axes per cell)
const gridTop = 92;
const gridBottom = height - 24;
const gridLeft = 24;
const gridRight = width - 24;
const gutterX = 48;
const gutterY = 56;
const cellW = (gridRight - gridLeft - gutterX) / 2;
const cellH = (gridBottom - gridTop - gutterY) / 2;

const cells = [
  { x: gridLeft, y: gridTop },
  { x: gridLeft + cellW + gutterX, y: gridTop },
  { x: gridLeft, y: gridTop + cellH + gutterY },
  { x: gridLeft + cellW + gutterX, y: gridTop + cellH + gutterY },
];

const panelMargin = { top: 40, right: 24, bottom: 66, left: 92 };
const pw = cellW - panelMargin.left - panelMargin.right;
const ph = cellH - panelMargin.top - panelMargin.bottom;

function panel(cell, title, xLabel, yLabel) {
  const cellG = svg.append("g").attr("transform", `translate(${cell.x},${cell.y})`);
  cellG
    .append("text")
    .attr("x", panelMargin.left)
    .attr("y", 24)
    .attr("fill", t.ink)
    .style("font-size", "20px")
    .style("font-weight", "600")
    .text(title);
  const g = cellG.append("g").attr("transform", `translate(${panelMargin.left},${panelMargin.top})`);
  g.append("text")
    .attr("x", pw / 2)
    .attr("y", ph + 56)
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", "16px")
    .text(xLabel);
  g.append("text")
    .attr("transform", "rotate(-90)")
    .attr("x", -ph / 2)
    .attr("y", -68)
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", "16px")
    .text(yLabel);
  return g;
}

function styleAxis(ax) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll("line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

function legend(g, items, x, y) {
  const lg = g.append("g").attr("transform", `translate(${x},${y})`);
  items.forEach((item, i) => {
    const row = lg.append("g").attr("transform", `translate(0,${i * 24})`);
    if (item.shape) {
      row
        .append("path")
        .attr("transform", "translate(8,8)")
        .attr("d", item.shape.size(120)())
        .attr("fill", item.color);
    } else {
      row.append("rect").attr("width", 16).attr("height", 16).attr("fill", item.fill ?? item.color);
    }
    row
      .append("text")
      .attr("x", 24)
      .attr("y", 13)
      .attr("fill", t.inkSoft)
      .style("font-size", "14px")
      .text(item.label);
  });
}

// Cell 1: price line chart
const g1 = panel(cells[0], "Stock Price ($)", DAY, PRICE);
const x1 = d3.scaleLinear().domain(d3.extent(days)).range([0, pw]);
const y1 = d3.scaleLinear().domain(d3.extent(data, (d) => d[PRICE])).nice().range([ph, 0]);
g1
  .append("g")
  .selectAll("line")
  .data(y1.ticks(5))
  .join("line")
  .attr("x1", 0)
  .attr("x2", pw)
  .attr("y1", (d) => y1(d))
  .attr("y2", (d) => y1(d))
  .attr("stroke", t.grid);
const yAxis1 = g1.append("g").call(d3.axisLeft(y1).ticks(5).tickFormat(d3.format("$.0f")));
const xAxis1 = g1
  .append("g")
  .attr("transform", `translate(0,${ph})`)
  .call(d3.axisBottom(x1).tickValues(days.filter(dayTick)).tickFormat((d) => `Day ${d}`));
[xAxis1, yAxis1].forEach(styleAxis);
g1
  .append("path")
  .datum(data)
  .attr("fill", "none")
  .attr("stroke", priceColor)
  .attr("stroke-width", 3)
  .attr(
    "d",
    d3
      .line()
      .defined((d) => Number.isFinite(d[DAY]) && Number.isFinite(d[PRICE]))
      .x((d) => x1(d[DAY]))
      .y((d) => y1(d[PRICE]))
  );

// Cell 2: trading volume bar chart
const g2 = panel(cells[1], "Trading Volume", DAY, VOLUME);
const x2 = d3.scaleBand().domain(days).range([0, pw]).padding(0.25);
const y2 = d3.scaleLinear().domain([0, d3.max(data, (d) => d[VOLUME])]).nice().range([ph, 0]);
g2
  .append("g")
  .selectAll("line")
  .data(y2.ticks(5))
  .join("line")
  .attr("x1", 0)
  .attr("x2", pw)
  .attr("y1", (d) => y2(d))
  .attr("y2", (d) => y2(d))
  .attr("stroke", t.grid);
const yAxis2 = g2.append("g").call(d3.axisLeft(y2).ticks(5).tickFormat(d3.format(".2s")));
const xAxis2 = g2
  .append("g")
  .attr("transform", `translate(0,${ph})`)
  .call(d3.axisBottom(x2).tickValues(days.filter(dayTick)).tickFormat((d) => `Day ${d}`));
[xAxis2, yAxis2].forEach(styleAxis);
g2
  .selectAll("rect.bar")
  .data(volumeRows)
  .join("rect")
  .attr("class", "bar")
  .attr("x", (d) => x2(d[DAY]))
  .attr("y", (d) => y2(d[VOLUME]))
  .attr("width", x2.bandwidth())
  .attr("height", (d) => ph - y2(d[VOLUME]))
  .attr("fill", volumeColor);

// Cell 3: daily returns histogram
const g3 = panel(cells[2], "Daily Returns Distribution", RETURN, "Number of days");
const x3 = d3.scaleLinear().domain(d3.extent(returns)).nice().range([0, pw]);
const bins = d3.bin().domain(x3.domain()).thresholds(10)(returns);
const y3 = d3
  .scaleLinear()
  .domain([0, d3.max(bins, (b) => b.length)])
  .nice()
  .range([ph, 0]);
g3
  .append("g")
  .selectAll("line")
  .data(y3.ticks(5))
  .join("line")
  .attr("x1", 0)
  .attr("x2", pw)
  .attr("y1", (d) => y3(d))
  .attr("y2", (d) => y3(d))
  .attr("stroke", t.grid);
const yAxis3 = g3.append("g").call(d3.axisLeft(y3).ticks(5));
const xAxis3 = g3
  .append("g")
  .attr("transform", `translate(0,${ph})`)
  .call(
    d3
      .axisBottom(x3)
      .ticks(6)
      .tickFormat((d) => `${d.toFixed(1)}%`)
  );
[xAxis3, yAxis3].forEach(styleAxis);
g3
  .selectAll("rect.bin")
  .data(bins)
  .join("rect")
  .attr("class", "bin")
  .attr("x", (d) => x3(d.x0) + 1)
  .attr("y", (d) => y3(d.length))
  .attr("width", (d) => Math.max(0, x3(d.x1) - x3(d.x0) - 2))
  .attr("height", (d) => ph - y3(d.length))
  .attr("fill", (d) => ((d.x0 + d.x1) / 2 >= 0 ? upColor : `url(#${hatchDownId})`));
legend(
  g3,
  [
    { color: upColor, fill: upColor, label: "Up day" },
    { color: downColor, fill: `url(#${hatchDownId})`, label: "Down day" },
  ],
  pw - 110,
  0
);

// Cell 4: volume vs. return scatter
const g4 = panel(cells[3], "Volume vs. Daily Return", VOLUME, RETURN);
const x4 = d3.scaleLinear().domain(d3.extent(data, (d) => d[VOLUME])).nice().range([0, pw]);
const y4 = d3.scaleLinear().domain(d3.extent(returns)).nice().range([ph, 0]);
g4
  .append("g")
  .selectAll("line.h")
  .data(y4.ticks(5))
  .join("line")
  .attr("class", "h")
  .attr("x1", 0)
  .attr("x2", pw)
  .attr("y1", (d) => y4(d))
  .attr("y2", (d) => y4(d))
  .attr("stroke", t.grid);
g4
  .append("g")
  .selectAll("line.v")
  .data(x4.ticks(5))
  .join("line")
  .attr("class", "v")
  .attr("y1", 0)
  .attr("y2", ph)
  .attr("x1", (d) => x4(d))
  .attr("x2", (d) => x4(d))
  .attr("stroke", t.grid);
const yAxis4 = g4
  .append("g")
  .call(
    d3
      .axisLeft(y4)
      .ticks(5)
      .tickFormat((d) => `${d.toFixed(1)}%`)
  );
const xAxis4 = g4
  .append("g")
  .attr("transform", `translate(0,${ph})`)
  .call(d3.axisBottom(x4).ticks(5).tickFormat(d3.format(".2s")));
[xAxis4, yAxis4].forEach(styleAxis);
// Up days are circles, down days are triangles — a shape cue alongside color
// so the encoding still reads for red-green color-vision-deficient viewers.
const symbolUp = d3.symbol().type(d3.symbolCircle).size(140);
const symbolDown = d3.symbol().type(d3.symbolTriangle).size(150);
g4
  .selectAll("path.pt")
  .data(scatterRows)
  .join("path")
  .attr("class", "pt")
  .attr("transform", (d) => `translate(${x4(d[VOLUME])},${y4(d[RETURN])})`)
  .attr("d", (d) => (d[RETURN] >= 0 ? symbolUp : symbolDown)())
  .attr("fill", (d) => (d[RETURN] >= 0 ? upColor : downColor))
  .attr("fill-opacity", 0.85)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1);
legend(
  g4,
  [
    { color: upColor, shape: d3.symbol().type(d3.symbolCircle), label: "Up day" },
    { color: downColor, shape: d3.symbol().type(d3.symbolTriangle), label: "Down day" },
  ],
  8,
  8
);
