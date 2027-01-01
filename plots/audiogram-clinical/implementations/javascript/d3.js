// anyplot.ai
// audiogram-clinical: Clinical Audiogram
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 80, right: 165, bottom: 88, left: 88 };
const iw = width  - margin.left - margin.right;
const ih = height - margin.top  - margin.bottom;
const isDark = window.ANYPLOT_THEME === "dark";

// Semantic colors: ISO 8253 clinical convention (red = right, blue = left)
const RIGHT_COLOR = "#AE3030";  // Imprint matte red — right ear convention
const LEFT_COLOR  = "#4467A3";  // Imprint blue     — left ear convention

// Constants: line weight and clear dashes for the left ear
const LINE_W = 3.5;
const DASH = "14,9";

// Constants: audiometric hearing-level range (dB HL)
const DB_MIN = -10;
const DB_MAX = 120;

// Columns: set these to your data's column names
const FREQUENCY = "frequency";  // role: frequency
const RIGHT = "threshold_right";  // role: threshold_right
const LEFT = "threshold_left";  // role: threshold_left

// Data: noise-induced high-frequency sensorineural hearing loss, one row per test frequency
const data = [
  { [FREQUENCY]: 125,  [RIGHT]: 10, [LEFT]: 15 },
  { [FREQUENCY]: 250,  [RIGHT]: 15, [LEFT]: 15 },
  { [FREQUENCY]: 500,  [RIGHT]: 15, [LEFT]: 20 },
  { [FREQUENCY]: 1000, [RIGHT]: 20, [LEFT]: 25 },
  { [FREQUENCY]: 2000, [RIGHT]: 35, [LEFT]: 40 },
  { [FREQUENCY]: 4000, [RIGHT]: 65, [LEFT]: 70 },
  { [FREQUENCY]: 8000, [RIGHT]: 70, [LEFT]: 75 },
];

// Plot: reads only data and the constants above
const rows = data.filter(d => d[FREQUENCY] != null);
const frequencies = rows.map(d => d[FREQUENCY]);
const freqLabel = f => (f >= 1000 ? `${f / 1000}k` : `${f}`);
const rightEar = rows.filter(d => d[RIGHT] != null).map(d => ({ freq: d[FREQUENCY], db: d[RIGHT] }));
const leftEar  = rows.filter(d => d[LEFT]  != null).map(d => ({ freq: d[FREQUENCY], db: d[LEFT]  }));

// ISO 8253 severity bands: ordered categories, opaque tints running from Imprint green
// (Normal) through ochre to red (Profound); the tints are precomputed per theme
const BAND_FILLS = isDark
  ? ["#162B23", "#272B1D", "#33291A", "#3F2A1C", "#48261E", "#562221"]
  : ["#D4EADE", "#E1E6D5", "#ECDFCA", "#E9D2BF", "#E5C4B7", "#E0B4AF"];
const bands = [
  { label: "Normal",      lo: DB_MIN, hi: 25 },
  { label: "Mild",        lo: 25,  hi: 40 },
  { label: "Moderate",    lo: 40,  hi: 55 },
  { label: "Mod. Severe", lo: 55,  hi: 70 },
  { label: "Severe",      lo: 70,  hi: 90 },
  { label: "Profound",    lo: 90,  hi: DB_MAX },
].map((band, i) => ({ ...band, fill: BAND_FILLS[i] }));

// --- SVG mount --------------------------------------------------------------
const svg = d3.select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);

const g = svg.append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales -----------------------------------------------------------------
const x = d3.scaleLog()
  .domain(d3.extent(frequencies).map((f, i) => (i === 0 ? f / 1.25 : f * 1.25)))
  .range([0, iw]);

// Inverted Y: DB_MIN at top (y = 0), DB_MAX at bottom (y = ih)
const y = d3.scaleLinear()
  .domain([DB_MIN, DB_MAX])
  .range([0, ih]);

// --- Severity bands ---------------------------------------------------------
bands.forEach(band => {
  g.append("rect")
    .attr("x", 0)
    .attr("y", y(band.lo))
    .attr("width", iw)
    .attr("height", y(band.hi) - y(band.lo))
    .attr("fill", band.fill);
});

// --- Gridlines --------------------------------------------------------------
// Horizontal: every 10 dB (full y-range)
d3.range(DB_MIN, DB_MAX + 1, 10).forEach(db => {
  g.append("line")
    .attr("x1", 0).attr("x2", iw)
    .attr("y1", y(db)).attr("y2", y(db))
    .attr("stroke", t.grid)
    .attr("stroke-width", 0.8);
});

// Vertical: at each standard audiometric frequency
frequencies.forEach(freq => {
  g.append("line")
    .attr("x1", x(freq)).attr("x2", x(freq))
    .attr("y1", 0).attr("y2", ih)
    .attr("stroke", t.grid)
    .attr("stroke-width", 0.8);
});

// --- Plot border (all 4 sides — clinical audiogram standard) ----------------
g.append("rect")
  .attr("x", 0).attr("y", 0)
  .attr("width", iw).attr("height", ih)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

// --- Axes -------------------------------------------------------------------
const xAxis = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(
    d3.axisBottom(x)
      .tickValues(frequencies)
      .tickFormat(freqLabel)
      .tickSize(6)
  );
xAxis.selectAll("text")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px");
xAxis.selectAll(".tick line").attr("stroke", t.inkSoft);
xAxis.select(".domain").remove();

const yAxis = g.append("g")
  .call(
    d3.axisLeft(y)
      .tickValues(d3.range(DB_MIN, DB_MAX + 1, 10))
      .tickFormat(d3.format("d"))
      .tickSize(6)
      .tickPadding(10)
  );
yAxis.selectAll("text")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px");
yAxis.selectAll(".tick line").attr("stroke", t.inkSoft);
yAxis.select(".domain").remove();

// --- Ear connecting lines ---------------------------------------------------
const lineGen = d3.line()
  .x(d => x(d.freq))
  .y(d => y(d.db));

// Right ear: solid red line
g.append("path")
  .datum(rightEar)
  .attr("d", lineGen)
  .attr("fill", "none")
  .attr("stroke", RIGHT_COLOR)
  .attr("stroke-width", LINE_W)
  .attr("stroke-linejoin", "round");

// Left ear: dashed blue line (accepted clinical convention to distinguish ears)
g.append("path")
  .datum(leftEar)
  .attr("d", lineGen)
  .attr("fill", "none")
  .attr("stroke", LEFT_COLOR)
  .attr("stroke-width", LINE_W)
  .attr("stroke-dasharray", DASH)
  .attr("stroke-linejoin", "round");

// --- Markers ----------------------------------------------------------------
// Right ear: open circles (O) — elevatedBg fill avoids blending into dark severity bands
const circleFill = isDark ? t.elevatedBg : t.pageBg;
g.selectAll(".m-right")
  .data(rightEar)
  .join("circle")
  .attr("class", "m-right")
  .attr("cx", d => x(d.freq))
  .attr("cy", d => y(d.db))
  .attr("r", 9)
  .attr("fill", circleFill)
  .attr("stroke", RIGHT_COLOR)
  .attr("stroke-width", LINE_W)
  .append("title")
  .text(d => `Right ear, ${freqLabel(d.freq)} Hz: ${d.db} dB HL`);

// Left ear: X markers — d3.symbolCross rotated 45° gives the correct × shape
const xSymbol = d3.symbol().type(d3.symbolCross).size(320);
g.selectAll(".m-left")
  .data(leftEar)
  .join("path")
  .attr("class", "m-left")
  .attr("transform", d => `translate(${x(d.freq)},${y(d.db)}) rotate(45)`)
  .attr("d", xSymbol)
  .attr("fill", LEFT_COLOR)
  .attr("stroke", "none")
  .append("title")
  .text(d => `Left ear, ${freqLabel(d.freq)} Hz: ${d.db} dB HL`);

// --- Axis labels ------------------------------------------------------------
svg.append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 18)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Frequency (Hz)");

svg.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(margin.top + ih / 2))
  .attr("y", 24)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .text("Hearing Level (dB HL)");

// --- Severity band labels (right margin) ------------------------------------
bands.forEach(band => {
  svg.append("text")
    .attr("x", margin.left + iw + 10)
    .attr("y", margin.top + y(band.lo) + (y(band.hi) - y(band.lo)) / 2)
    .attr("dy", "0.35em")
    .attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(band.label);
});

// --- Legend (below title, above plot area) ----------------------------------
const lgY  = 60;
const lgX1 = margin.left + iw / 2 - 140;
const lgX2 = lgX1 + 175;

// Right ear legend entry
svg.append("line")
  .attr("x1", lgX1).attr("y1", lgY)
  .attr("x2", lgX1 + 34).attr("y2", lgY)
  .attr("stroke", RIGHT_COLOR)
  .attr("stroke-width", LINE_W);
svg.append("circle")
  .attr("cx", lgX1 + 17).attr("cy", lgY).attr("r", 7)
  .attr("fill", circleFill)
  .attr("stroke", RIGHT_COLOR)
  .attr("stroke-width", LINE_W);
svg.append("text")
  .attr("x", lgX1 + 44).attr("y", lgY).attr("dy", "0.35em")
  .attr("fill", t.ink)
  .style("font-size", "14px")
  .text("Right Ear (O)");

// Left ear legend entry
svg.append("line")
  .attr("x1", lgX2).attr("y1", lgY)
  .attr("x2", lgX2 + 34).attr("y2", lgY)
  .attr("stroke", LEFT_COLOR)
  .attr("stroke-width", LINE_W)
  .attr("stroke-dasharray", DASH);
svg.append("path")
  .attr("transform", `translate(${lgX2 + 17},${lgY}) rotate(45)`)
  .attr("d", d3.symbol().type(d3.symbolCross).size(220))
  .attr("fill", LEFT_COLOR)
  .attr("stroke", "none");
svg.append("text")
  .attr("x", lgX2 + 44).attr("y", lgY).attr("dy", "0.35em")
  .attr("fill", t.ink)
  .style("font-size", "14px")
  .text("Left Ear (X)");

// --- Title ------------------------------------------------------------------
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 36)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("audiogram-clinical · javascript · d3 · anyplot.ai");
