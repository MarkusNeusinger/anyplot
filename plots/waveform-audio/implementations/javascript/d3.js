// anyplot.ai
// waveform-audio: Audio Waveform Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 110, right: 50, bottom: 90, left: 100 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const TIME = "Time (s)";  // role: time
const AMPLITUDE = "Amplitude";  // role: amplitude

// Data: replace this block with your own samples, one object per row
// Synthetic voiced speech: 8 kHz, 1.7 s, three syllables of a 4-harmonic tone with trapezoidal envelopes
const SR = 8000;
const SYLS = [
  { start: 0.10, end: 0.55, f0: 130, atk: 0.04, rel: 0.12 },
  { start: 0.65, end: 1.10, f0: 155, atk: 0.04, rel: 0.12 },
  { start: 1.20, end: 1.60, f0: 145, atk: 0.04, rel: 0.10 },
];
const data = Array.from({ length: Math.ceil(SR * 1.7) }, (_, i) => {
  const time = i / SR;
  const tau = 2 * Math.PI * time;
  let s = 0;
  for (const syl of SYLS) {
    const tl = time - syl.start;
    const dur = syl.end - syl.start;
    if (tl < 0 || tl >= dur) continue;
    const env = Math.min(1, tl / syl.atk, (dur - tl) / syl.rel);
    s += env * (
      0.45 * Math.sin(syl.f0 * tau) +
      0.28 * Math.sin(2 * syl.f0 * tau) +
      0.16 * Math.sin(3 * syl.f0 * tau) +
      0.11 * Math.sin(4 * syl.f0 * tau)
    );
  }
  return { [TIME]: time, [AMPLITUDE]: s };
});

// Plot: reads only data and the constants above
// Downsample to display-width bins: min/max envelope per pixel column
const [tMin, tMax] = d3.extent(data, (d) => d[TIME]);
const nBins = Math.round(iw);
const bSz = data.length / nBins;
const waveData = Array.from({ length: nBins }, (_, b) => {
  const rows = data.slice(Math.floor(b * bSz), Math.min(Math.ceil((b + 1) * bSz), data.length));
  const [lo, hi] = d3.extent(rows, (d) => d[AMPLITUDE]);
  return { tPos: rows[0][TIME], lo, hi, mag: Math.max(Math.abs(lo), Math.abs(hi)) };
});

// Noise floor: below this magnitude a stretch counts as silence
const floor = 0.02;

// Smooth amplitude envelope for the overlay: peak magnitude over a window wider than one pitch period
const halfWin = 7;
const envCurve = waveData.map((d, b) => ({
  t: d.tPos,
  peak: d3.max(waveData.slice(Math.max(0, b - halfWin), b + halfWin + 1), (w) => w.mag),
}));
envCurve.forEach((d) => { d.voiced = d.peak > floor; });

// Voiced stretches: runs of the smoothed envelope above the noise floor, split by silence
const syllables = [];
envCurve.forEach((d, b) => {
  if (!d.voiced) return;
  if (b > 0 && envCurve[b - 1].voiced) syllables[syllables.length - 1].last = b;
  else syllables.push({ first: b, last: b });
});
for (const syl of syllables) {
  while (waveData[syl.first].mag <= floor) syl.first++;
  while (waveData[syl.last].mag <= floor) syl.last--;
}
for (const [i, syl] of syllables.entries()) {
  const t0 = waveData[syl.first].tPos;
  const t1 = waveData[syl.last].tPos;
  // Fundamental pitch: the lag (3-12 ms) at which the voiced stretch best matches itself
  const whole = data.filter((d) => d[TIME] >= t0 && d[TIME] <= t1).map((d) => d[AMPLITUDE]);
  const seg = whole.slice(Math.floor(whole.length / 4), Math.floor(whole.length * 3 / 4));
  const dt = (tMax - tMin) / (data.length - 1);
  const lags = d3.range(Math.round(0.003 / dt), Math.round(0.012 / dt) + 1);
  const scores = lags.map((lag) => d3.sum(seg.slice(lag), (v, j) => v * seg[j]) / (seg.length - lag));
  const bestLag = lags[d3.maxIndex(scores)];
  syl.start = t0;
  syl.mid = (t0 + t1) / 2;
  syl.label = `Syl. ${i + 1} · ${Math.round(1 / (bestLag * dt) / 5) * 5} Hz`;
}

// --- SVG mount ---
const svg = d3.select("#container").append("svg")
  .attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales ---
const xScale = d3.scaleLinear().domain([tMin, tMax]).range([0, iw]);
const yScale = d3.scaleLinear().domain([-1.05, 1.05]).range([ih, 0]);

// --- Horizontal gridlines ---
g.selectAll(".hg").data([-1, -0.5, 0, 0.5, 1]).join("line")
  .attr("class", "hg")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", d => yScale(d)).attr("y2", d => yScale(d))
  .attr("stroke", t.grid)
  .attr("stroke-width", 0.5);

// --- Syllable onset markers (dashed verticals at each syllable start) ---
g.selectAll(".sg").data(syllables).join("line")
  .attr("class", "sg")
  .attr("x1", syl => xScale(syl.start)).attr("x2", syl => xScale(syl.start))
  .attr("y1", 0).attr("y2", ih)
  .attr("stroke", t.grid)
  .attr("stroke-width", 0.75)
  .attr("stroke-dasharray", "5,3");

// --- Waveform filled area (min/max envelope per pixel column) ---
g.append("path")
  .datum(waveData)
  .attr("d", d3.area()
    .x(d => xScale(d.tPos))
    .y0(d => yScale(d.lo))
    .y1(d => yScale(d.hi)))
  .attr("fill", t.palette[0])
  .attr("fill-opacity", 0.72)
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 0.4)
  .attr("stroke-opacity", 0.9);

// --- Amplitude envelope overlay — positive and negative arms ---
for (const sign of [1, -1]) {
  g.append("path")
    .datum(envCurve)
    .attr("d", d3.line()
      .defined(d => d.voiced)
      .x(d => xScale(d.t))
      .y(d => yScale(sign * d.peak))
      .curve(d3.curveCatmullRom.alpha(0.5)))
    .attr("fill", "none")
    .attr("stroke", t.palette[0])
    .attr("stroke-width", 2)
    .attr("stroke-opacity", 0.9);
}

// --- Zero reference line ---
g.append("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", yScale(0)).attr("y2", yScale(0))
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

// --- Axes ---
const xAxis = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(xScale).ticks(9).tickFormat(d => d.toFixed(1)));
const yAxis = g.append("g")
  .call(d3.axisLeft(yScale).tickValues([-1, -0.5, 0, 0.5, 1]));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "16px");
  ax.selectAll("line").attr("stroke", t.inkSoft).attr("stroke-width", 0.5);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// --- Syllable labels (mid-margin above chart, with small tick connectors) ---
g.selectAll(".syl-lbl").data(syllables).join("text")
  .attr("class", "syl-lbl")
  .attr("x", syl => xScale(syl.mid))
  .attr("y", -26)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "17px")
  .text(syl => syl.label);
g.selectAll(".syl-tick").data(syllables).join("line")
  .attr("class", "syl-tick")
  .attr("x1", syl => xScale(syl.mid))
  .attr("x2", syl => xScale(syl.mid))
  .attr("y1", -14).attr("y2", -4)
  .attr("stroke", t.grid)
  .attr("stroke-width", 1);

// --- Axis labels ---
svg.append("text")
  .attr("x", margin.left + iw / 2)
  .attr("y", height - 18)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "20px")
  .text(TIME);
svg.append("text")
  .attr("transform", `translate(22, ${margin.top + ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "20px")
  .text(AMPLITUDE);

// --- Title ---
svg.append("text")
  .attr("x", width / 2).attr("y", 52)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "28px")
  .style("font-weight", "600")
  .text("waveform-audio · javascript · d3 · anyplot.ai");
