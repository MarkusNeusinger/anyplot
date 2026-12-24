// anyplot.ai
// candlestick-volume-profile: Candlestick Chart with Volume Profile (Volume by Price)
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 88/100 | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const UP_COLOR = t.palette[0]; // Imprint brand green: up day (finance semantic)
const DOWN_COLOR = t.palette[4]; // Imprint matte red: down day (finance semantic)
const PROFILE_COLOR = t.palette[3]; // Imprint ochre: volume by price, neither candle color

// Constants
const N_BINS = 30; // equal-height price bins from the lowest low to the highest high
const VALUE_AREA_SHARE = 0.7; // the value area grows until it holds this share of the volume

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const OPEN = "Open (USD/bu)"; // role: open
const HIGH = "High (USD/bu)"; // role: high
const LOW = "Low (USD/bu)"; // role: low
const CLOSE = "Close (USD/bu)"; // role: close
const VOLUME = "Volume (contracts)"; // role: volume

// Data: replace this block with your own records, one object per row
const data = (() => {
  let seed = 20250106;
  const rand = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
  const normal = () => Math.sqrt(-2 * Math.log(rand() + 1e-12)) * Math.cos(2 * Math.PI * rand());
  const rows = [];
  const day = new Date(Date.UTC(2025, 0, 6));
  let close = 5.62;
  for (let i = 0; i < 90; i++) {
    while (day.getUTCDay() === 0 || day.getUTCDay() === 6) day.setUTCDate(day.getUTCDate() + 1);
    // a rally, a long sideways range, a sharp sell-off through it, then a partial rebound
    const drift = i < 22 ? 0.018 : i < 55 ? 0.0 : i < 63 ? -0.075 : 0.008;
    const pull = i >= 22 && i < 55 ? (5.98 - close) * 0.18 : 0;
    const swing = (i >= 55 && i < 63 ? 0.07 : 0.045) * normal();
    const open = close + 0.02 * normal();
    close = open + drift + pull + swing;
    const high = Math.max(open, close) + Math.abs(normal()) * 0.035 + 0.01;
    const low = Math.min(open, close) - Math.abs(normal()) * 0.035 - 0.01;
    const volume = Math.round((i >= 55 && i < 63 ? 165000 : 82000) * (0.75 + 0.5 * rand()));
    rows.push({
      [DATE]: day.toISOString().slice(0, 10),
      [OPEN]: +open.toFixed(4),
      [HIGH]: +high.toFixed(4),
      [LOW]: +low.toFixed(4),
      [CLOSE]: +close.toFixed(4),
      [VOLUME]: volume,
    });
    day.setUTCDate(day.getUTCDate() + 1);
  }
  return rows;
})();

// Plot: reads only data and the constants above
const days = data.filter(
  (d) => d[DATE] != null && d[OPEN] != null && d[HIGH] != null && d[LOW] != null && d[CLOSE] != null,
);
const unitMatch = OPEN.match(/\(([^)]*)\)/);
const priceUnit = unitMatch ? unitMatch[1] : "";
const volumeLabel = VOLUME.replace(/\s*\(.*\)$/, "");

// Volume profile: each day's volume spread evenly from its low to its high, split over the bins by overlap
const lowest = d3.min(days, (d) => d[LOW]);
const highest = d3.max(days, (d) => d[HIGH]);
const step = (highest - lowest) / N_BINS || 1;
const bins = d3.range(N_BINS).map((i) => ({ i, lo: lowest + i * step, hi: lowest + (i + 1) * step, vol: 0 }));
for (const d of days.filter((r) => r[VOLUME] != null)) {
  if (d[HIGH] > d[LOW]) {
    for (const b of bins) {
      const overlap = Math.min(d[HIGH], b.hi) - Math.max(d[LOW], b.lo);
      if (overlap > 0) b.vol += (d[VOLUME] * overlap) / (d[HIGH] - d[LOW]);
    }
  } else {
    bins[Math.min(N_BINS - 1, Math.floor((d[LOW] - lowest) / step))].vol += d[VOLUME];
  }
}
const totalVolume = d3.sum(bins, (b) => b.vol);
const rangeMid = (lowest + highest) / 2;
const maxVol = d3.max(bins, (b) => b.vol);
// point of control: the largest bin; on a tie the one nearer the middle of the range, then the lower one
const poc = bins
  .filter((b) => b.vol === maxVol)
  .sort((a, b) => Math.abs((a.lo + a.hi) / 2 - rangeMid) - Math.abs((b.lo + b.hi) / 2 - rangeMid) || a.i - b.i)[0];
// value area: grow from the POC by the larger neighbouring bin until the share is reached
let vaLo = poc.i;
let vaHi = poc.i;
let vaVolume = poc.vol;
while (vaVolume < VALUE_AREA_SHARE * totalVolume && (vaLo > 0 || vaHi < N_BINS - 1)) {
  const below = vaLo > 0 ? bins[vaLo - 1].vol : -1;
  const above = vaHi < N_BINS - 1 ? bins[vaHi + 1].vol : -1;
  const takeAbove = above > below || (above === below && vaHi + 1 - poc.i <= poc.i - (vaLo - 1));
  if (takeAbove) vaVolume += bins[++vaHi].vol;
  else vaVolume += bins[--vaLo].vol;
}
const vaShare = vaVolume / totalVolume;

// Layout: candle panel on the left, the profile in its own strip on the right, one price axis
const margin = { top: 130, right: 40, bottom: 90, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;
const stripGap = 24;
const stripW = Math.round(iw * 0.4);
const candleW = iw - stripW - stripGap;
const barMax = stripW - 180; // room right of the longest bar for the POC label

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
svg.style("font-family", "Inter, 'Helvetica Neue', Arial, sans-serif");
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales
const x = d3
  .scaleBand()
  .domain(days.map((d) => d[DATE]))
  .range([0, candleW])
  .padding(0.28);
const pad = (highest - lowest) * 0.03;
const y = d3
  .scaleLinear()
  .domain([lowest - pad, highest + pad])
  .range([ih, 0]);
const xVol = d3.scaleLinear().domain([0, maxVol]).range([0, barMax]);
const priceDecimals = d3.precisionFixed(step / 2);
const fmtPrice = d3.format(`.${priceDecimals}f`);

// Grid (price only)
g.append("g")
  .selectAll("line")
  .data(y.ticks(10))
  .join("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (v) => y(v))
  .attr("y2", (v) => y(v))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// Axes
const tickEvery = Math.max(1, Math.ceil(days.length / 9));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(10).tickSize(0).tickPadding(10).tickFormat(fmtPrice));
const xAxis = g
  .append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(
    d3
      .axisBottom(x)
      .tickValues(x.domain().filter((_, i) => i % tickEvery === 0))
      .tickFormat((s) => d3.utcFormat("%b %d")(new Date(s)))
      .tickSize(6)
      .tickPadding(8),
  );
const volAxis = g
  .append("g")
  .attr("transform", `translate(${candleW + stripGap},${ih})`)
  .call(d3.axisBottom(xVol).ticks(4).tickFormat(d3.format("~s")).tickSize(6).tickPadding(8));
for (const ax of [yAxis, xAxis, volAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
  ax.selectAll(".tick line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
yAxis.select(".domain").remove();
g.append("text")
  .attr("x", candleW / 2)
  .attr("y", ih + 66)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(`${DATE} (trading days)`);
g.append("text")
  .attr("x", candleW + stripGap + stripW / 2)
  .attr("y", ih + 66)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(`${volumeLabel} traded at price (${VOLUME.match(/\(([^)]*)\)/)?.[1] ?? "units"})`);
g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -ih / 2)
  .attr("y", -72)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(priceUnit ? `Price (${priceUnit})` : "Price");

// Volume profile bars: value area stronger in tone, POC outlined
const profile = g.append("g").attr("transform", `translate(${candleW + stripGap},0)`);
const inVA = (b) => b.i >= vaLo && b.i <= vaHi;
profile
  .selectAll("rect")
  .data(bins.filter((b) => b.vol > 0))
  .join("rect")
  .attr("x", 0)
  .attr("y", (b) => y(b.hi) + 0.5)
  .attr("width", (b) => xVol(b.vol))
  .attr("height", (b) => Math.max(0.5, y(b.lo) - y(b.hi) - 1))
  .attr("fill", PROFILE_COLOR)
  .attr("fill-opacity", (b) => (b === poc ? 1 : inVA(b) ? 0.78 : 0.3))
  .attr("stroke", (b) => (b === poc ? t.ink : "none"))
  .attr("stroke-width", 1.5);

// Value-area edges
for (const edge of [bins[vaLo].lo, bins[vaHi].hi]) {
  g.append("line")
    .attr("x1", 0)
    .attr("x2", iw)
    .attr("y1", y(edge))
    .attr("y2", y(edge))
    .attr("stroke", PROFILE_COLOR)
    .attr("stroke-width", 1.2)
    .attr("stroke-dasharray", "2 5")
    .attr("opacity", 0.9);
}

// Candles
const candles = g
  .append("g")
  .selectAll("g")
  .data(days)
  .join("g")
  .attr("transform", (d) => `translate(${x(d[DATE]) + x.bandwidth() / 2},0)`);
const candleColor = (d) => (d[CLOSE] >= d[OPEN] ? UP_COLOR : DOWN_COLOR);
candles
  .append("line")
  .attr("y1", (d) => y(d[HIGH]))
  .attr("y2", (d) => y(d[LOW]))
  .attr("stroke", candleColor)
  .attr("stroke-width", 1.6);
candles
  .append("rect")
  .attr("x", -x.bandwidth() / 2)
  .attr("width", x.bandwidth())
  .attr("y", (d) => y(Math.max(d[OPEN], d[CLOSE])))
  .attr("height", (d) => Math.max(1.5, Math.abs(y(d[OPEN]) - y(d[CLOSE]))))
  .attr("fill", candleColor);

// POC line across the candles, labeled beside its bar
const pocMid = (poc.lo + poc.hi) / 2;
g.append("line")
  .attr("x1", 0)
  .attr("x2", candleW + stripGap)
  .attr("y1", y(pocMid))
  .attr("y2", y(pocMid))
  .attr("stroke", t.ink)
  .attr("stroke-width", 2)
  .attr("stroke-dasharray", "10 6");
profile
  .append("text")
  .attr("x", xVol(poc.vol) + 10)
  .attr("y", y(pocMid))
  .attr("dy", "0.35em")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text(`POC ${fmtPrice(pocMid)}${priceUnit ? ` ${priceUnit}` : ""}`);
profile
  .append("text")
  .attr("x", xVol(poc.vol) + 10)
  .attr("y", y(pocMid) + 22)
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text(d3.format(",.0f")(poc.vol));

// Legend
const legendItems = [
  { label: "Up day (close ≥ open)", color: UP_COLOR, opacity: 1, stroke: "none" },
  { label: "Down day", color: DOWN_COLOR, opacity: 1, stroke: "none" },
  { label: `Value area ${d3.format(".1f")(vaShare * 100)} % of volume`, color: PROFILE_COLOR, opacity: 0.78, stroke: "none" },
  { label: "Outside value area", color: PROFILE_COLOR, opacity: 0.3, stroke: "none" },
  { label: "Point of control (POC)", color: PROFILE_COLOR, opacity: 1, stroke: t.ink },
];
const legend = svg.append("g").attr("transform", `translate(${margin.left},${margin.top - 40})`);
let lx = 0;
for (const item of legendItems) {
  const entry = legend.append("g").attr("transform", `translate(${lx},0)`);
  entry
    .append("rect")
    .attr("width", 22)
    .attr("height", 16)
    .attr("y", -12)
    .attr("fill", item.color)
    .attr("fill-opacity", item.opacity)
    .attr("stroke", item.stroke)
    .attr("stroke-width", 1.5);
  const label = entry
    .append("text")
    .attr("x", 30)
    .attr("dy", "0.05em")
    .attr("fill", t.inkSoft)
    .style("font-size", "15px")
    .text(item.label);
  lx += 30 + label.node().getComputedTextLength() + 34;
}

// Title
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "20px")
  .style("font-weight", "600")
  .text("Wheat Futures · candlestick-volume-profile · javascript · d3 · anyplot.ai");
