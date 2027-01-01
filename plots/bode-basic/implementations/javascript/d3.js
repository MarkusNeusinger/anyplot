// anyplot.ai
// bode-basic: Bode Plot for Frequency Response
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants
const REF_MAGNITUDE = 0; // dB, the unity-gain line
const REF_PHASE = -180; // degrees, the instability line

// Columns: set these to your data's column names
const FREQUENCY = "Frequency (Hz)"; // role: frequency_hz
const MAGNITUDE = "Magnitude (dB)"; // role: magnitude_db
const PHASE = "Phase (°)"; // role: phase_deg

// Data: replace this block with your own records, one object per row
// System: H(s) = ωn² / [(s/ω₁ + 1)(s² + 2ζωns + ωn²)]
// Third-order low-pass: natural freq 100 Hz, extra pole at 800 Hz, ζ = 0.2
const data = (() => {
  const wn = 2 * Math.PI * 100;
  const zeta = 0.2;
  const w1 = 2 * Math.PI * 800;
  const rows = Array.from({ length: 600 }, (_, i) => {
    const f = 0.1 * Math.pow(10000 / 0.1, i / 599);
    const w = 2 * Math.PI * f;
    const d1i = w / w1;
    const d2r = wn * wn - w * w;
    const d2i = 2 * zeta * wn * w;
    const dr = d2r - d1i * d2i;
    const di = d2i + d1i * d2r;
    const den = dr * dr + di * di;
    const hr = (wn * wn * dr) / den;
    const hi = (-wn * wn * di) / den;
    return {
      [FREQUENCY]: f,
      [MAGNITUDE]: 20 * Math.log10(Math.hypot(hr, hi)),
      [PHASE]: (Math.atan2(hi, hr) * 180) / Math.PI,
    };
  });
  // Unwrap phase so it tracks continuously past ±180°
  for (let i = 1; i < rows.length; i++) {
    let dp = rows[i][PHASE] - rows[i - 1][PHASE];
    if (dp > 180) dp -= 360;
    if (dp < -180) dp += 360;
    rows[i][PHASE] = rows[i - 1][PHASE] + dp;
  }
  return rows;
})();

// Plot: reads only data and the constants above
const pts = data.filter((d) => d[FREQUENCY] > 0 && d[MAGNITUDE] != null && d[PHASE] != null);
const [fMin, fMax] = d3.extent(pts, (d) => d[FREQUENCY]);
const xTickVals = d3
  .range(Math.ceil(Math.log10(fMin) - 1e-9), Math.floor(Math.log10(fMax) + 1e-9) + 1)
  .map((k) => Math.pow(10, k));

// Value of `field` where `key` reaches `ref` between samples a and b (linear in log frequency)
const lerpAt = (a, b, key, ref, field) => {
  const s = (ref - a[key]) / (b[key] - a[key]);
  const v = a[field] + s * (b[field] - a[field]);
  return field === FREQUENCY ? Math.pow(10, Math.log10(a[FREQUENCY]) + s * (Math.log10(b[FREQUENCY]) - Math.log10(a[FREQUENCY]))) : v;
};

// Gain crossover: magnitude descends through the reference line
const gcIdx = pts.findIndex((d, i) => i > 0 && pts[i - 1][MAGNITUDE] >= REF_MAGNITUDE && d[MAGNITUDE] < REF_MAGNITUDE);
const fGC = gcIdx > 0 ? lerpAt(pts[gcIdx - 1], pts[gcIdx], MAGNITUDE, REF_MAGNITUDE, FREQUENCY) : null;
const phaseAtGC = gcIdx > 0 ? lerpAt(pts[gcIdx - 1], pts[gcIdx], MAGNITUDE, REF_MAGNITUDE, PHASE) : null;
const phaseMargin = phaseAtGC !== null ? phaseAtGC - REF_PHASE : null;

// Phase crossover: phase descends through the reference line
const pcIdx = pts.findIndex((d, i) => i > 0 && pts[i - 1][PHASE] > REF_PHASE && d[PHASE] <= REF_PHASE);
const fPC = pcIdx > 0 ? lerpAt(pts[pcIdx - 1], pts[pcIdx], PHASE, REF_PHASE, FREQUENCY) : null;
const magAtPC = pcIdx > 0 ? lerpAt(pts[pcIdx - 1], pts[pcIdx], PHASE, REF_PHASE, MAGNITUDE) : null;
const gainMargin = magAtPC !== null ? REF_MAGNITUDE - magAtPC : null;

// Layout
const margin = { top: 88, right: 50, bottom: 60, left: 90 };
const panelGap = 44;
const iw = width - margin.left - margin.right;
const panelH = (height - margin.top - margin.bottom - panelGap) / 2;

const svg = d3.select("#container")
  .append("svg")
  .attr("width", width)
  .attr("height", height);

// Title
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 46)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("bode-basic · javascript · d3 · anyplot.ai");

// Subtitle — system description
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 70)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .text("H(s) = ωn² / [(s/ω₁ + 1)(s² + 2ζωns + ωn²)]  ·  ωn = 100 Hz, ζ = 0.2, ω₁ = 800 Hz");

// Shared log-frequency x-scale
const xScale = d3.scaleLog().domain([fMin, fMax]).range([0, iw]);

// ── Magnitude panel ──────────────────────────────────────────────────────────
const magExtent = d3.extent(pts, d => d[MAGNITUDE]);
const yMagLo = Math.floor(magExtent[0] / 10) * 10 - 10;
const yMagHi = Math.ceil(magExtent[1] / 10) * 10 + 6;
const yMag = d3.scaleLinear().domain([yMagLo, yMagHi]).range([panelH, 0]);

const gMag = svg.append("g")
  .attr("transform", `translate(${margin.left},${margin.top})`);

// Horizontal gridlines
yMag.ticks(6).forEach(v => {
  gMag.append("line")
    .attr("x1", 0).attr("x2", iw)
    .attr("y1", yMag(v)).attr("y2", yMag(v))
    .attr("stroke", t.grid).attr("stroke-width", 1);
});

// Vertical frequency gridlines
xTickVals.forEach(fv => {
  gMag.append("line")
    .attr("x1", xScale(fv)).attr("x2", xScale(fv))
    .attr("y1", 0).attr("y2", panelH)
    .attr("stroke", t.grid).attr("stroke-width", 1);
});

// 0 dB reference line
gMag.append("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", yMag(REF_MAGNITUDE)).attr("y2", yMag(REF_MAGNITUDE))
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "6,4");

gMag.append("text")
  .attr("x", 5).attr("y", yMag(REF_MAGNITUDE) - 5)
  .attr("fill", t.inkSoft).style("font-size", "14px")
  .text(`${REF_MAGNITUDE} dB`);

// Magnitude curve
gMag.append("path")
  .datum(pts)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 2.5)
  .attr("d", d3.line().x(d => xScale(d[FREQUENCY])).y(d => yMag(d[MAGNITUDE])));

// Hover targets: transparent circles on the curve carrying the sample's values
const hoverText = (d) =>
  `${d3.format(".3~s")(d[FREQUENCY])} Hz: ${d[MAGNITUDE].toFixed(1)} dB, ${d[PHASE].toFixed(1)}°`;
gMag.selectAll("circle.hover")
  .data(pts.filter((_, i) => i % 3 === 0))
  .join("circle")
  .attr("class", "hover")
  .attr("cx", (d) => xScale(d[FREQUENCY])).attr("cy", (d) => yMag(d[MAGNITUDE]))
  .attr("r", 9).attr("fill", "transparent")
  .append("title").text(hoverText);

// Gain-crossover vertical (phase margin marker)
if (fGC !== null) {
  const xGC = xScale(fGC);
  gMag.append("line")
    .attr("x1", xGC).attr("x2", xGC)
    .attr("y1", 0).attr("y2", panelH)
    .attr("stroke", t.palette[2])
    .attr("stroke-width", 1.5)
    .attr("stroke-dasharray", "5,4");
  gMag.append("circle")
    .attr("cx", xGC).attr("cy", yMag(REF_MAGNITUDE))
    .attr("r", 5).attr("fill", t.palette[2]);
}

// Phase-crossover vertical (gain margin marker)
if (fPC !== null) {
  const xPC = xScale(fPC);
  gMag.append("line")
    .attr("x1", xPC).attr("x2", xPC)
    .attr("y1", 0).attr("y2", panelH)
    .attr("stroke", t.palette[3])
    .attr("stroke-width", 1.5)
    .attr("stroke-dasharray", "5,4");
  gMag.append("circle")
    .attr("cx", xPC).attr("cy", yMag(magAtPC))
    .attr("r", 5).attr("fill", t.palette[3]);
  // Bracket from magAtPC up to 0 dB
  const yTop = yMag(REF_MAGNITUDE);
  const yBot = yMag(magAtPC);
  const bx = xPC + 5;
  gMag.append("line")
    .attr("x1", bx).attr("x2", bx)
    .attr("y1", yTop).attr("y2", yBot)
    .attr("stroke", t.palette[3]).attr("stroke-width", 2);
  for (const yy of [yTop, yBot]) {
    gMag.append("line")
      .attr("x1", bx - 4).attr("x2", bx + 4)
      .attr("y1", yy).attr("y2", yy)
      .attr("stroke", t.palette[3]).attr("stroke-width", 2);
  }
  gMag.append("text")
    .attr("x", bx + 8).attr("y", (yTop + yBot) / 2 + 5)
    .attr("fill", t.ink).style("font-size", "16px").style("font-weight", "700")
    .text(`GM = ${gainMargin.toFixed(1)} dB`);
}

// Magnitude x-axis — tick marks only (labels on phase panel below)
const xMagG = gMag.append("g")
  .attr("transform", `translate(0,${panelH})`)
  .call(d3.axisBottom(xScale).tickValues(xTickVals).tickFormat(() => "").tickSize(5));
xMagG.selectAll("line").attr("stroke", t.inkSoft);
xMagG.select(".domain").attr("stroke", t.inkSoft);

// Magnitude y-axis
const yMagG = gMag.append("g").call(d3.axisLeft(yMag).ticks(6));
yMagG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "13px");
yMagG.selectAll("line").attr("stroke", t.grid);
yMagG.select(".domain").attr("stroke", t.inkSoft);

// Magnitude y-axis label
gMag.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -panelH / 2).attr("y", -72)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "15px")
  .text(MAGNITUDE);

// ── Phase panel ──────────────────────────────────────────────────────────────
const phaseMin = d3.min(pts, d => d[PHASE]);
const yPhaseLo = Math.floor(phaseMin / 45) * 45 - 10;
const yPhaseHi = d3.max(pts, d => d[PHASE]) + 25;
const yPhase = d3.scaleLinear().domain([yPhaseLo, yPhaseHi]).range([panelH, 0]);

const gPhase = svg.append("g")
  .attr("transform", `translate(${margin.left},${margin.top + panelH + panelGap})`);

// Horizontal gridlines at canonical phase angles
const phaseGridVals = d3.range(Math.floor(yPhaseHi / 45) * 45, yPhaseLo - 5, -45).filter(p => p >= yPhaseLo - 5);
phaseGridVals.forEach(v => {
  gPhase.append("line")
    .attr("x1", 0).attr("x2", iw)
    .attr("y1", yPhase(v)).attr("y2", yPhase(v))
    .attr("stroke", t.grid).attr("stroke-width", 1);
});

// Vertical frequency gridlines
xTickVals.forEach(fv => {
  gPhase.append("line")
    .attr("x1", xScale(fv)).attr("x2", xScale(fv))
    .attr("y1", 0).attr("y2", panelH)
    .attr("stroke", t.grid).attr("stroke-width", 1);
});

// −180° reference line
gPhase.append("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", yPhase(REF_PHASE)).attr("y2", yPhase(REF_PHASE))
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.5)
  .attr("stroke-dasharray", "6,4");

gPhase.append("text")
  .attr("x", 5).attr("y", yPhase(REF_PHASE) - 5)
  .attr("fill", t.inkSoft).style("font-size", "14px")
  .text(`${String(REF_PHASE).replace("-", "−")}°`);

// Phase curve
gPhase.append("path")
  .datum(pts)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 2.5)
  .attr("d", d3.line().x(d => xScale(d[FREQUENCY])).y(d => yPhase(d[PHASE])));

gPhase.selectAll("circle.hover")
  .data(pts.filter((_, i) => i % 3 === 0))
  .join("circle")
  .attr("class", "hover")
  .attr("cx", (d) => xScale(d[FREQUENCY])).attr("cy", (d) => yPhase(d[PHASE]))
  .attr("r", 9).attr("fill", "transparent")
  .append("title").text(hoverText);

// Gain-crossover on phase panel — shows phase margin graphically
if (fGC !== null) {
  const xGC = xScale(fGC);
  gPhase.append("line")
    .attr("x1", xGC).attr("x2", xGC)
    .attr("y1", 0).attr("y2", panelH)
    .attr("stroke", t.palette[2])
    .attr("stroke-width", 1.5)
    .attr("stroke-dasharray", "5,4");
  gPhase.append("circle")
    .attr("cx", xGC).attr("cy", yPhase(phaseAtGC))
    .attr("r", 5).attr("fill", t.palette[2]);
  // Bracket from phaseAtGC to −180°
  const y1 = yPhase(phaseAtGC);
  const y2 = yPhase(REF_PHASE);
  const bx = xGC + 5;
  gPhase.append("line")
    .attr("x1", bx).attr("x2", bx)
    .attr("y1", y1).attr("y2", y2)
    .attr("stroke", t.palette[2]).attr("stroke-width", 2);
  for (const yy of [y1, y2]) {
    gPhase.append("line")
      .attr("x1", bx - 4).attr("x2", bx + 4)
      .attr("y1", yy).attr("y2", yy)
      .attr("stroke", t.palette[2]).attr("stroke-width", 2);
  }
  gPhase.append("text")
    .attr("x", bx - 9).attr("y", (y1 + y2) / 2 + 5)
    .attr("text-anchor", "end")
    .attr("fill", t.ink).style("font-size", "16px").style("font-weight", "700")
    .text(`PM = ${phaseMargin.toFixed(1)}°`);
}

// Phase-crossover on phase panel
if (fPC !== null) {
  const xPC = xScale(fPC);
  gPhase.append("line")
    .attr("x1", xPC).attr("x2", xPC)
    .attr("y1", 0).attr("y2", panelH)
    .attr("stroke", t.palette[3])
    .attr("stroke-width", 1.5)
    .attr("stroke-dasharray", "5,4");
  gPhase.append("circle")
    .attr("cx", xPC).attr("cy", yPhase(REF_PHASE))
    .attr("r", 5).attr("fill", t.palette[3]);
}

// Phase x-axis with frequency labels
const xPhaseG = gPhase.append("g")
  .attr("transform", `translate(0,${panelH})`)
  .call(
    d3.axisBottom(xScale)
      .tickValues(xTickVals)
      .tickFormat(d => d >= 1000 ? `${d / 1000}k` : `${d}`)
  );
xPhaseG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "13px");
xPhaseG.selectAll("line").attr("stroke", t.inkSoft);
xPhaseG.select(".domain").attr("stroke", t.inkSoft);

// Phase y-axis
const yPhaseG = gPhase.append("g")
  .call(d3.axisLeft(yPhase).tickValues(phaseGridVals));
yPhaseG.selectAll("text").attr("fill", t.inkSoft).style("font-size", "13px");
yPhaseG.selectAll("line").attr("stroke", t.grid);
yPhaseG.select(".domain").attr("stroke", t.inkSoft);

// Phase y-axis label
gPhase.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -panelH / 2).attr("y", -72)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "15px")
  .text(PHASE);

// X-axis label (bottom of phase panel)
gPhase.append("text")
  .attr("x", iw / 2).attr("y", panelH + 48)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "15px")
  .text(FREQUENCY);
