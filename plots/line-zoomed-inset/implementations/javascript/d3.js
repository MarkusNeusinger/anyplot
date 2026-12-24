// anyplot.ai
// line-zoomed-inset: Line Plot with a Zoomed Inset of a Marked Region
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 88/100 | Created: 2026-12-24
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const MUTED = t.theme === "light" ? "#6B6A63" : "#A8A79F"; // Imprint muted anchor: frame, connectors, inset border
const margin = { top: 84, right: 50, bottom: 84, left: 96 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants: the magnified window, its start and end on x and on y
const WINDOW_X_START = 150;
const WINDOW_X_END = 180;
const WINDOW_Y_START = 49.3;
const WINDOW_Y_END = 51.1;

// Columns: set these to your data's column names
const HOURS = "Elapsed time (h)"; // role: x
const HUMIDITY = "Relative humidity (%)"; // role: y
const LOCATION = "Sensor location"; // role: series

// Data: replace this block with your own records, one object per row
let seed = 7;
const uniform = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
const noise = (sd) => (uniform() + uniform() + uniform() + uniform() - 2) * sd * 1.73;
const sensors = [
  { name: "Gallery air", base: 59.5, amp: 4.2, lag: 14, sd: 0.55 },
  { name: "Passive display case", base: 50.3, amp: 0.55, lag: 19, sd: 0.06 },
  { name: "Case with silica gel", base: 50.1, amp: 0.12, lag: 21, sd: 0.03 },
];
const records = [];
for (const s of sensors) {
  for (let h = 0; h < 336; h++) {
    const daily = Math.sin((2 * Math.PI * (h - s.lag)) / 24);
    const drift = (s.amp / 4) * Math.sin((2 * Math.PI * h) / 336);
    records.push({ [HOURS]: h, [HUMIDITY]: +(s.base + s.amp * daily + drift + noise(s.sd)).toFixed(2), [LOCATION]: s.name });
  }
}
const data = records;

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[HOURS] != null);
const seriesKey = (d) => d[LOCATION] ?? HUMIDITY;
const groups = Array.from(d3.group(rows, seriesKey), ([key, values]) => ({
  key,
  values: values.slice().sort((a, b) => a[HOURS] - b[HOURS]),
}));
const colorOf = new Map(groups.map((g, i) => [g.key, t.palette[i % t.palette.length]]));
const defined = (d) => d[HUMIDITY] != null;

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Main scales: a small x margin keeps every side of the frame clear of the axis; the y range
// is extended below the data so that the inset gets an empty band of its own
const [xMin, xMax] = d3.extent(rows, (d) => d[HOURS]);
const xLo = Math.min(xMin, WINDOW_X_START);
const xHi = Math.max(xMax, WINDOW_X_END);
const xPad = (xHi - xLo) * 0.015;
const x = d3.scaleLinear().domain([xLo - xPad, xHi + xPad]).range([0, iw]);

const [yMin, yMax] = d3.extent(rows, (d) => d[HUMIDITY]);
const dataLow = Math.min(yMin, WINDOW_Y_START);
const dataHigh = Math.max(yMax, WINDOW_Y_END);
const yTop = dataHigh + (dataHigh - dataLow) * 0.05;
const DATA_SHARE = 0.5; // the data keeps the upper half of the plot height
const yBottom = yTop - (yTop - dataLow) / DATA_SHARE;
const y = d3.scaleLinear().domain([yBottom, yTop]).range([ih, 0]);

// Gridlines and y ticks only over the data's own range, the empty band below stays clean
const yTicks = d3.ticks(dataLow, yTop, 6).filter((v) => v >= dataLow - (yTop - dataLow) * 0.04);
g.append("g")
  .selectAll("line")
  .data(yTicks)
  .join("line")
  .attr("x1", 0)
  .attr("x2", iw)
  .attr("y1", (v) => y(v))
  .attr("y2", (v) => y(v))
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

const xAxis = g.append("g").attr("transform", `translate(0,${ih})`).call(d3.axisBottom(x).ticks(12).tickSizeOuter(0));
const yAxis = g.append("g").call(d3.axisLeft(y).tickValues(yTicks).tickSize(0).tickPadding(10));
yAxis.select(".domain").remove();
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
  ax.selectAll(".tick line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 58)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(HOURS);
g.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -y((dataLow + yTop) / 2))
  .attr("y", -66)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "17px")
  .text(HUMIDITY);

// Main lines
const mainLine = d3
  .line()
  .defined(defined)
  .x((d) => x(d[HOURS]))
  .y((d) => y(d[HUMIDITY]));
g.append("g")
  .selectAll("path")
  .data(groups)
  .join("path")
  .attr("d", (s) => mainLine(s.values))
  .attr("fill", "none")
  .attr("stroke", (s) => colorOf.get(s.key))
  .attr("stroke-width", 3)
  .attr("stroke-linejoin", "round");

// Frame around the window in the main plot
const frame = { x0: x(WINDOW_X_START), x1: x(WINDOW_X_END), y0: y(WINDOW_Y_END), y1: y(WINDOW_Y_START) };
g.append("rect")
  .attr("x", frame.x0)
  .attr("y", frame.y0)
  .attr("width", frame.x1 - frame.x0)
  .attr("height", frame.y1 - frame.y0)
  .attr("fill", "none")
  .attr("stroke", MUTED)
  .attr("stroke-width", 1.75);

// Inset: in the empty band below the data, centred under the frame and kept inside the plot
const insetW = iw * 0.44;
const insetH = ih * 0.36;
const frameCentre = (frame.x0 + frame.x1) / 2;
const insetX = Math.max(iw * 0.08, Math.min(iw - insetW - 8, frameCentre - insetW / 2));
const insetY = y(dataLow) + ih * 0.07;
const ix = d3.scaleLinear().domain([WINDOW_X_START, WINDOW_X_END]).range([0, insetW]);
const iy = d3.scaleLinear().domain([WINDOW_Y_START, WINDOW_Y_END]).range([insetH, 0]);

// Connectors: upper corners of the frame to the upper corners of the inset, which lies below and spans wider
const connectors = [
  [frame.x0, frame.y0, insetX, insetY],
  [frame.x1, frame.y0, insetX + insetW, insetY],
];
g.append("g")
  .selectAll("line")
  .data(connectors)
  .join("line")
  .attr("x1", (c) => c[0])
  .attr("y1", (c) => c[1])
  .attr("x2", (c) => c[2])
  .attr("y2", (c) => c[3])
  .attr("stroke", MUTED)
  .attr("stroke-width", 1.5);

const inset = g.append("g").attr("transform", `translate(${insetX},${insetY})`);
inset.append("rect").attr("width", insetW).attr("height", insetH).attr("fill", t.elevatedBg);
svg
  .append("defs")
  .append("clipPath")
  .attr("id", "inset-clip")
  .append("rect")
  .attr("width", insetW)
  .attr("height", insetH);

const insetXTicks = ix.ticks(6);
const insetYTicks = iy.ticks(5);
inset
  .append("g")
  .selectAll("line")
  .data(insetYTicks)
  .join("line")
  .attr("x1", 0)
  .attr("x2", insetW)
  .attr("y1", (v) => iy(v))
  .attr("y2", (v) => iy(v))
  .attr("stroke", t.grid);

// Every row is handed to the inset and clipped at its border, so lines run edge to edge
const insetLine = d3
  .line()
  .defined(defined)
  .x((d) => ix(d[HOURS]))
  .y((d) => iy(d[HUMIDITY]));
inset
  .append("g")
  .attr("clip-path", "url(#inset-clip)")
  .selectAll("path")
  .data(groups)
  .join("path")
  .attr("d", (s) => insetLine(s.values))
  .attr("fill", "none")
  .attr("stroke", (s) => colorOf.get(s.key))
  .attr("stroke-width", 3)
  .attr("stroke-linejoin", "round");

inset
  .append("rect")
  .attr("width", insetW)
  .attr("height", insetH)
  .attr("fill", "none")
  .attr("stroke", MUTED)
  .attr("stroke-width", 1.75);

const insetXAxis = inset
  .append("g")
  .attr("transform", `translate(0,${insetH})`)
  .call(d3.axisBottom(ix).tickValues(insetXTicks).tickFormat(ix.tickFormat(6)).tickSize(5));
const insetYAxis = inset
  .append("g")
  .call(d3.axisLeft(iy).tickValues(insetYTicks).tickFormat(iy.tickFormat(5)).tickSize(5));
for (const ax of [insetXAxis, insetYAxis]) {
  ax.select(".domain").remove();
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll(".tick line").attr("stroke", MUTED);
}

// Legend: one for both plots, on the side of the empty band that the inset leaves wider
if (groups.length > 1) {
  const roomLeft = insetX;
  const roomRight = iw - insetX - insetW;
  const legendX = roomRight >= roomLeft ? insetX + insetW + 36 : 24;
  const legend = g.append("g").attr("transform", `translate(${legendX},${insetY + 8})`);
  legend
    .append("text")
    .attr("y", 0)
    .attr("fill", t.ink)
    .style("font-size", "16px")
    .style("font-weight", "600")
    .text(LOCATION);
  groups.forEach((s, i) => {
    const row = legend.append("g").attr("transform", `translate(0,${32 + i * 30})`);
    row.append("line").attr("x1", 0).attr("x2", 34).attr("y1", -5).attr("y2", -5)
      .attr("stroke", colorOf.get(s.key)).attr("stroke-width", 3);
    row.append("text").attr("x", 44).attr("y", 0).attr("fill", t.inkSoft).style("font-size", "15px").text(s.key);
  });
}

// Title
const title = "Display Case Humidity · line-zoomed-inset · javascript · d3 · anyplot.ai";
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${Math.round(22 * Math.min(1, 67 / title.length))}px`)
  .style("font-weight", "600")
  .text(title);
