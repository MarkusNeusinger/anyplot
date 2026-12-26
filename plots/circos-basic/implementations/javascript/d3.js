// anyplot.ai
// circos-basic: Circos Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const SENDER = "Sending region"; // role: source
const RECEIVER = "Receiving region"; // role: target
const FLOW = "Electricity (GWh)"; // role: value
const RENEWABLE = "Renewable share (%)"; // role: track_data

// Data: replace this block with your own records, one object per direction of a pair
// (RENEWABLE is the track value of the sending region, repeated on each of its rows)
const data = [
  { [SENDER]: "Norfell", [RECEIVER]: "Eastmoor", [FLOW]: 620, [RENEWABLE]: 62 },
  { [SENDER]: "Eastmoor", [RECEIVER]: "Norfell", [FLOW]: 480, [RENEWABLE]: 34 },
  { [SENDER]: "Westvale", [RECEIVER]: "Norfell", [FLOW]: 410, [RENEWABLE]: 88 },
  { [SENDER]: "Norfell", [RECEIVER]: "Westvale", [FLOW]: 300, [RENEWABLE]: 62 },
  { [SENDER]: "Norfell", [RECEIVER]: "Highmere", [FLOW]: 250, [RENEWABLE]: 62 },
  { [SENDER]: "Highmere", [RECEIVER]: "Norfell", [FLOW]: 190, [RENEWABLE]: 47 },
  { [SENDER]: "Dunmark", [RECEIVER]: "Norfell", [FLOW]: 150, [RENEWABLE]: 20 },
  { [SENDER]: "Norfell", [RECEIVER]: "Dunmark", [FLOW]: 110, [RENEWABLE]: 62 },
  { [SENDER]: "Eastmoor", [RECEIVER]: "Westvale", [FLOW]: 330, [RENEWABLE]: 34 },
  { [SENDER]: "Westvale", [RECEIVER]: "Eastmoor", [FLOW]: 240, [RENEWABLE]: 88 },
  { [SENDER]: "Lowfen", [RECEIVER]: "Eastmoor", [FLOW]: 520, [RENEWABLE]: 95 },
  { [SENDER]: "Eastmoor", [RECEIVER]: "Lowfen", [FLOW]: 400, [RENEWABLE]: 34 },
  { [SENDER]: "Eastmoor", [RECEIVER]: "Corvale", [FLOW]: 180, [RENEWABLE]: 34 },
  { [SENDER]: "Corvale", [RECEIVER]: "Eastmoor", [FLOW]: 130, [RENEWABLE]: 56 },
  { [SENDER]: "Westvale", [RECEIVER]: "Highmere", [FLOW]: 280, [RENEWABLE]: 88 },
  { [SENDER]: "Highmere", [RECEIVER]: "Westvale", [FLOW]: 200, [RENEWABLE]: 47 },
  { [SENDER]: "Ashby", [RECEIVER]: "Westvale", [FLOW]: 130, [RENEWABLE]: 71 },
  { [SENDER]: "Westvale", [RECEIVER]: "Ashby", [FLOW]: 95, [RENEWABLE]: 88 },
  { [SENDER]: "Highmere", [RECEIVER]: "Lowfen", [FLOW]: 360, [RENEWABLE]: 47 },
  { [SENDER]: "Lowfen", [RECEIVER]: "Highmere", [FLOW]: 270, [RENEWABLE]: 95 },
  { [SENDER]: "Highmere", [RECEIVER]: "Ashby", [FLOW]: 210, [RENEWABLE]: 47 },
  { [SENDER]: "Ashby", [RECEIVER]: "Highmere", [FLOW]: 150, [RENEWABLE]: 71 },
  { [SENDER]: "Lowfen", [RECEIVER]: "Dunmark", [FLOW]: 440, [RENEWABLE]: 95 },
  { [SENDER]: "Dunmark", [RECEIVER]: "Lowfen", [FLOW]: 320, [RENEWABLE]: 20 },
  { [SENDER]: "Corvale", [RECEIVER]: "Lowfen", [FLOW]: 230, [RENEWABLE]: 56 },
  { [SENDER]: "Lowfen", [RECEIVER]: "Corvale", [FLOW]: 165, [RENEWABLE]: 95 },
  { [SENDER]: "Dunmark", [RECEIVER]: "Ashby", [FLOW]: 170, [RENEWABLE]: 20 },
  { [SENDER]: "Ashby", [RECEIVER]: "Dunmark", [FLOW]: 120, [RENEWABLE]: 71 },
  { [SENDER]: "Corvale", [RECEIVER]: "Dunmark", [FLOW]: 300, [RENEWABLE]: 56 },
  { [SENDER]: "Dunmark", [RECEIVER]: "Corvale", [FLOW]: 220, [RENEWABLE]: 20 },
  { [SENDER]: "Ashby", [RECEIVER]: "Corvale", [FLOW]: 260, [RENEWABLE]: 71 },
  { [SENDER]: "Corvale", [RECEIVER]: "Ashby", [FLOW]: 180, [RENEWABLE]: 56 },
  { [SENDER]: "Westvale", [RECEIVER]: "Corvale", [FLOW]: 140, [RENEWABLE]: 88 },
  { [SENDER]: "Corvale", [RECEIVER]: "Westvale", [FLOW]: 100, [RENEWABLE]: 56 },
];

// Plot: reads only data and the constants above
// --- Chord matrix and track derived from data ---------------------------------
const rows = data.filter((d) => d[FLOW] != null && d[SENDER] != null && d[RECEIVER] != null);
const regions = Array.from(new Set([...rows.map((d) => d[SENDER]), ...rows.map((d) => d[RECEIVER])]));
const regionIndex = new Map(regions.map((name, i) => [name, i]));
// matrix[i][j] = GWh sent from regions[i] to regions[j]
const matrix = regions.map(() => regions.map(() => 0));
for (const d of rows) matrix[regionIndex.get(d[SENDER])][regionIndex.get(d[RECEIVER])] += d[FLOW];

// Inner track: one renewable share per region, averaged over its sending rows
const shareBySender = d3.rollup(
  data.filter((d) => d[RENEWABLE] != null),
  (v) => d3.mean(v, (d) => d[RENEWABLE]),
  (d) => d[SENDER],
);
const share = regions.map((name) => shareBySender.get(name) ?? 0);

// --- Layout -------------------------------------------------------------------
const outerRadius = (width * 0.8) / 2;
const cx = width / 2;
const cy = height / 2;

const segmentOuter = outerRadius;
const segmentInner = outerRadius - 30;
const trackOuter = segmentInner - 12;
const trackInner = trackOuter - 46;
const ribbonRadius = trackInner - 16;

// full bar = 100 %, bars grow from zero
const trackScale = d3.scaleLinear().domain([0, 100]).range([0, trackOuter - trackInner]);

// --- Chord layout: one ribbon per pair, as wide at each end as the GWh leaving that region
const chordLayout = d3.chord().padAngle(0.05).sortSubgroups(d3.descending);
const chords = chordLayout(matrix);

// --- SVG mount ----------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${cx},${cy})`);

// --- Ribbons: colored by the region that sends more (chord source is the larger side)
const ribbon = d3.ribbon().radius(ribbonRadius);
g.append("g")
  .attr("fill-opacity", 0.7)
  .selectAll("path")
  .data(chords)
  .join("path")
  .attr("d", ribbon)
  .attr("fill", (d) => t.palette[d.source.index])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1)
  .append("title")
  .text(
    (d) =>
      `${regions[d.source.index]} \u2192 ${regions[d.target.index]}: ${d.source.value} GWh\n` +
      `${regions[d.target.index]} \u2192 ${regions[d.source.index]}: ${d.target.value} GWh`,
  );

// --- Segment groups -----------------------------------------------------------
const group = g.append("g").selectAll("g").data(chords.groups).join("g");

// track background (full-scale reference band)
const trackArc = d3.arc().innerRadius(trackInner).outerRadius(trackOuter);
group.append("path").attr("d", trackArc).attr("fill", t.grid);

// track value (renewable share, scaled from zero)
group
  .append("path")
  .attr("d", (d) => d3.arc().innerRadius(trackInner).outerRadius(trackInner + trackScale(share[d.index]))(d))
  .attr("fill", (d) => t.palette[d.index])
  .attr("fill-opacity", 0.85)
  .append("title")
  .text((d) => `${regions[d.index]}: ${share[d.index]} % renewable`);

// outer segment arc
const segmentArc = d3.arc().innerRadius(segmentInner).outerRadius(segmentOuter);
group
  .append("path")
  .attr("d", segmentArc)
  .attr("fill", (d) => t.palette[d.index])
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 2)
  .append("title")
  .text((d) => `${regions[d.index]}: ${d.value} GWh sent`);

// region names: level text beside each arc
group
  .append("text")
  .each((d) => {
    d.midAngle = (d.startAngle + d.endAngle) / 2;
  })
  .attr("x", (d) => Math.sin(d.midAngle) * (segmentOuter + 14))
  .attr("y", (d) => -Math.cos(d.midAngle) * (segmentOuter + 14) - Math.cos(d.midAngle) * 8)
  .attr("dy", "0.35em")
  .attr("text-anchor", (d) => (Math.sin(d.midAngle) > 0.25 ? "start" : Math.sin(d.midAngle) < -0.25 ? "end" : "middle"))
  .attr("fill", t.ink)
  .style("font-size", "20px")
  .style("font-weight", "500")
  .text((d) => regions[d.index]);

// --- Title --------------------------------------------------------------------
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 44)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "24px")
  .style("font-weight", "600")
  .text("circos-basic · javascript · d3 · anyplot.ai");

// --- Captions (encoding legend) -----------------------------------------------
const captions = [
  `Ribbon ends: electricity that region sends (GWh a year) · ribbon color: the region that sends more`,
  `Inner bars: renewable share, full bar = 100 %`,
];
svg
  .append("g")
  .selectAll("text")
  .data(captions)
  .join("text")
  .attr("x", width / 2)
  .attr("y", (d, i) => height - 52 + i * 26)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "16px")
  .text((d) => d);
