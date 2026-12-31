// anyplot.ai
// piano-roll-midi: MIDI Piano Roll Visualization
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const theme = window.ANYPLOT_THEME;
const { width, height } = window.ANYPLOT_SIZE;

const margin = { top: 80, right: 158, bottom: 75, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const START = "start";  // role: start
const DURATION = "duration";  // role: duration
const PITCH = "pitch";  // role: pitch
const VELOCITY = "velocity";  // role: velocity

// Data: 4-measure C major melody with crescendo/decrescendo arc, one object per note
const data = [
  // Measure 1 — ascending scale, pp to mf
  { [PITCH]: 60, [START]: 0, [DURATION]: 0.5, [VELOCITY]: 62 },
  { [PITCH]: 62, [START]: 0.5, [DURATION]: 0.5, [VELOCITY]: 68 },
  { [PITCH]: 64, [START]: 1.0, [DURATION]: 0.5, [VELOCITY]: 74 },
  { [PITCH]: 65, [START]: 1.5, [DURATION]: 0.5, [VELOCITY]: 78 },
  { [PITCH]: 67, [START]: 2.0, [DURATION]: 0.5, [VELOCITY]: 84 },
  { [PITCH]: 69, [START]: 2.5, [DURATION]: 0.5, [VELOCITY]: 88 },
  { [PITCH]: 71, [START]: 3.0, [DURATION]: 0.5, [VELOCITY]: 94 },
  { [PITCH]: 72, [START]: 3.5, [DURATION]: 0.5, [VELOCITY]: 100 },
  // Measure 2 — descending, f to mp
  { [PITCH]: 71, [START]: 4.0, [DURATION]: 0.5, [VELOCITY]: 95 },
  { [PITCH]: 69, [START]: 4.5, [DURATION]: 0.5, [VELOCITY]: 88 },
  { [PITCH]: 67, [START]: 5.0, [DURATION]: 1.0, [VELOCITY]: 96 },
  { [PITCH]: 65, [START]: 6.0, [DURATION]: 0.5, [VELOCITY]: 80 },
  { [PITCH]: 64, [START]: 6.5, [DURATION]: 0.5, [VELOCITY]: 74 },
  { [PITCH]: 62, [START]: 7.0, [DURATION]: 1.0, [VELOCITY]: 82 },
  // Measure 3 — syncopated rhythm, building to climax
  { [PITCH]: 60, [START]: 8.0, [DURATION]: 0.25, [VELOCITY]: 90 },
  { [PITCH]: 64, [START]: 8.25, [DURATION]: 0.25, [VELOCITY]: 88 },
  { [PITCH]: 67, [START]: 8.5, [DURATION]: 0.5, [VELOCITY]: 100 },
  { [PITCH]: 64, [START]: 9.0, [DURATION]: 0.25, [VELOCITY]: 85 },
  { [PITCH]: 60, [START]: 9.25, [DURATION]: 0.25, [VELOCITY]: 80 },
  { [PITCH]: 62, [START]: 9.5, [DURATION]: 0.5, [VELOCITY]: 88 },
  { [PITCH]: 65, [START]: 10.0, [DURATION]: 0.5, [VELOCITY]: 100 },
  { [PITCH]: 69, [START]: 10.5, [DURATION]: 0.25, [VELOCITY]: 108 },
  { [PITCH]: 67, [START]: 10.75, [DURATION]: 0.25, [VELOCITY]: 104 },
  { [PITCH]: 65, [START]: 11.0, [DURATION]: 0.5, [VELOCITY]: 98 },
  { [PITCH]: 64, [START]: 11.5, [DURATION]: 0.25, [VELOCITY]: 92 },
  { [PITCH]: 62, [START]: 11.75, [DURATION]: 0.25, [VELOCITY]: 86 },
  // Measure 4 — final resolution: C major chord + fade out
  { [PITCH]: 60, [START]: 12.0, [DURATION]: 1.0, [VELOCITY]: 112 },
  { [PITCH]: 64, [START]: 12.0, [DURATION]: 1.0, [VELOCITY]: 104 },
  { [PITCH]: 67, [START]: 12.0, [DURATION]: 1.0, [VELOCITY]: 96 },
  { [PITCH]: 69, [START]: 13.0, [DURATION]: 0.5, [VELOCITY]: 88 },
  { [PITCH]: 67, [START]: 13.5, [DURATION]: 0.5, [VELOCITY]: 82 },
  { [PITCH]: 64, [START]: 14.0, [DURATION]: 0.5, [VELOCITY]: 76 },
  { [PITCH]: 62, [START]: 14.5, [DURATION]: 0.5, [VELOCITY]: 70 },
  { [PITCH]: 60, [START]: 15.0, [DURATION]: 1.0, [VELOCITY]: 64 },
];


// Plot: reads only data and the constants above
const BEATS_PER_MEASURE = 4;
const totalBeats = Math.ceil(d3.max(data, (d) => d[START] + d[DURATION]) / BEATS_PER_MEASURE) * BEATS_PER_MEASURE;
const measures = totalBeats / BEATS_PER_MEASURE;

// Note name helpers
const NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'];
const isBlackKey = (midi) => [1, 3, 6, 8, 10].includes(midi % 12);
const midiToName = (midi) => `${NOTE_NAMES[midi % 12]}${Math.floor(midi / 12) - 1}`;

// Auto-fit pitch range with 1-semitone padding
const minPitch = d3.min(data, (d) => d[PITCH]) - 1;  // 59 = B3
const maxPitch = d3.max(data, (d) => d[PITCH]) + 1;  // 73 = C#5
const domainSpan = maxPitch - minPitch + 1;           // 15 semitones
const rowH = ih / domainSpan;

// Velocity range
const velMin = d3.min(data, (d) => d[VELOCITY]);
const velMax = d3.max(data, (d) => d[VELOCITY]);

// Scales
const x = d3.scaleLinear().domain([0, totalBeats]).range([0, iw]);
const y = d3.scaleLinear()
  .domain([minPitch - 0.5, maxPitch + 0.5])
  .range([ih, 0]);

// Velocity color: Imprint diverging marks ramp, reversed so soft = blue, loud = red
const velStops = t.divMarks.map(([p, c]) => [1 - p, c]).reverse();
const velColor = d3.scaleLinear()
  .domain(velStops.map(([p]) => velMin + p * (velMax - velMin)))
  .range(velStops.map(([, c]) => c))
  .clamp(true);

// Black key row background (slightly darker than page bg)
const blackKeyBg = theme === "light" ? "rgba(26,26,23,0.11)" : "rgba(240,239,232,0.09)";

const pitchRange = d3.range(minPitch, maxPitch + 1);

// --- SVG setup ---
const svg = d3.select("#container").append("svg")
  .attr("width", width)
  .attr("height", height);

const defs = svg.append("defs");
defs.append("clipPath").attr("id", "notes-clip")
  .append("rect").attr("width", iw).attr("height", ih);

// Velocity gradient for colorbar: bottom=low=blue, top=high=red
const grad = defs.append("linearGradient")
  .attr("id", "vel-grad")
  .attr("x1", "0%").attr("x2", "0%")
  .attr("y1", "100%").attr("y2", "0%");
velStops.forEach(([p, c]) => grad.append("stop").attr("offset", `${p * 100}%`).attr("stop-color", c));

const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Background: alternating rows for black / white keys ---
g.selectAll(".key-row")
  .data(pitchRange)
  .join("rect")
  .attr("class", "key-row")
  .attr("x", 0)
  .attr("y", (p) => y(p + 0.5))
  .attr("width", iw)
  .attr("height", rowH)
  .attr("fill", (p) => (isBlackKey(p) ? blackKeyBg : "transparent"));

// --- Horizontal row dividers ---
g.selectAll(".row-line")
  .data(pitchRange)
  .join("line")
  .attr("class", "row-line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", (p) => y(p - 0.5))
  .attr("y2", (p) => y(p - 0.5))
  .attr("stroke", t.grid)
  .attr("stroke-width", 0.3);

// --- Vertical gridlines: beat and measure boundaries (skip borders at 0 and totalBeats) ---
d3.range(1, totalBeats).forEach((beat) => {
  const isMeasure = beat % BEATS_PER_MEASURE === 0;
  g.append("line")
    .attr("x1", x(beat)).attr("x2", x(beat))
    .attr("y1", 0).attr("y2", ih)
    .attr("stroke", isMeasure ? t.inkSoft : t.grid)
    .attr("stroke-opacity", isMeasure ? 0.6 : 1)
    .attr("stroke-width", isMeasure ? 1.2 : 1);
});

// --- Note rectangles ---
const noteGap = 2;
const notesG = g.append("g").attr("clip-path", "url(#notes-clip)");
notesG.selectAll(".note")
  .data(data.filter((d) => d[START] != null && d[PITCH] != null))
  .join("rect")
  .attr("class", "note")
  .attr("x", (d) => x(d[START]) + noteGap)
  .attr("y", (d) => y(d[PITCH] + 0.5) + noteGap)
  .attr("width", (d) => Math.max(x(d[START] + d[DURATION]) - x(d[START]) - noteGap * 2, 6))
  .attr("height", Math.max(rowH - noteGap * 2, 2))
  .attr("fill", (d) => velColor(d[VELOCITY]))
  .attr("rx", 3)
  .attr("ry", 3);

// --- Y axis: note names ---
const yAxisG = g.append("g")
  .call(d3.axisLeft(y)
    .tickValues(pitchRange)
    .tickFormat(midiToName)
    .tickSize(4)
  );
yAxisG.selectAll("text")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .style("font-family", "monospace");
yAxisG.selectAll("line").attr("stroke", t.grid);
yAxisG.select(".domain").attr("stroke", t.inkSoft);

// Emphasize C notes (octave markers)
yAxisG.selectAll("text")
  .filter((d) => d % 12 === 0)
  .attr("fill", t.ink)
  .style("font-weight", "700")
  .style("font-size", "15px");

// Y axis label
svg.append("text")
  .attr("transform", `translate(${28},${margin.top + ih / 2}) rotate(-90)`)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text("Pitch");

// --- X axis: beats and measure labels ---
const xAxisG = g.append("g").attr("transform", `translate(0,${ih})`);

xAxisG.append("line")
  .attr("x1", 0).attr("x2", iw)
  .attr("y1", 0).attr("y2", 0)
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);

// Measure labels (centered within each measure)
xAxisG.selectAll(".measure-label")
  .data(d3.range(measures))
  .join("text")
  .attr("class", "measure-label")
  .attr("x", (m) => x(m * BEATS_PER_MEASURE + BEATS_PER_MEASURE / 2))
  .attr("y", 32)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px")
  .style("font-weight", "600")
  .text((m) => `Measure ${m + 1}`);

// Beat tick marks and sub-beat labels
d3.range(0, totalBeats + 1).forEach((beat) => {
  xAxisG.append("line")
    .attr("x1", x(beat)).attr("x2", x(beat))
    .attr("y1", 0)
    .attr("y2", beat % BEATS_PER_MEASURE === 0 ? 10 : 5)
    .attr("stroke", t.inkSoft)
    .attr("stroke-width", beat % BEATS_PER_MEASURE === 0 ? 1.5 : 0.8);
});

// Beat numbers within measures (2, 3, 4)
d3.range(0, totalBeats).forEach((beat) => {
  const beatInMeasure = beat % BEATS_PER_MEASURE;
  if (beatInMeasure !== 0) {
    xAxisG.append("text")
      .attr("x", x(beat))
      .attr("y", 19)
      .attr("text-anchor", "middle")
      .attr("fill", t.inkSoft)
      .style("font-size", "14px")
      .style("opacity", "0.75")
      .text(beatInMeasure + 1);
  }
});

// X axis label
g.append("text")
  .attr("x", iw / 2)
  .attr("y", ih + 62)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text("Time (Beats)");

// --- Velocity colorbar ---
const cbW = 18;
const cbH = Math.round(ih * 0.65);
const cbX = margin.left + iw + 32;
const cbY = margin.top + Math.round((ih - cbH) / 2);

svg.append("rect")
  .attr("x", cbX).attr("y", cbY)
  .attr("width", cbW).attr("height", cbH)
  .attr("fill", "url(#vel-grad)")
  .attr("rx", 3);

svg.append("rect")
  .attr("x", cbX).attr("y", cbY)
  .attr("width", cbW).attr("height", cbH)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 0.5)
  .attr("rx", 3);

// Colorbar axis
const velScale = d3.scaleLinear()
  .domain([velMin, velMax])
  .range([cbY + cbH, cbY]);

const cbAxisG = svg.append("g")
  .attr("transform", `translate(${cbX + cbW}, 0)`)
  .call(d3.axisRight(velScale).ticks(5).tickSize(4));
cbAxisG.selectAll("text")
  .attr("fill", t.inkSoft)
  .style("font-size", "14px");
cbAxisG.selectAll("line").attr("stroke", t.inkSoft);
cbAxisG.select(".domain").attr("stroke", "none");

svg.append("text")
  .attr("x", cbX + cbW / 2)
  .attr("y", cbY - 14)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text("Velocity");

// Dynamic markings nearest to the velocity at three heights, left of the colorbar
const DYNAMICS = [["pp", 33], ["p", 49], ["mp", 64], ["mf", 80], ["f", 96], ["ff", 112]];
[0.1, 0.5, 0.9].forEach((f) => {
  const vel = velMin + f * (velMax - velMin);
  const label = d3.least(DYNAMICS, ([, v]) => Math.abs(v - vel))[0];
  svg.append("text")
    .attr("x", cbX - 6)
    .attr("y", velScale(vel) + 4)
    .attr("text-anchor", "end")
    .attr("fill", t.inkSoft)
    .style("font-size", "13px")
    .style("font-style", "italic")
    .text(label);
});

// --- Title ---
svg.append("text")
  .attr("x", width / 2)
  .attr("y", 50)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "22px")
  .style("font-weight", "600")
  .text("piano-roll-midi · javascript · d3 · anyplot.ai");
