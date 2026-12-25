// anyplot.ai
// area-snowpack-layers: Snowpack Layer Evolution over a Winter by Grain Type
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: 87/100 | Created: 2026-12-25
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 120, right: 50, bottom: 80, left: 96 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Constants: grain types in the order of the international classification, colored as close to
// its convention as the Imprint palette allows (red names melt forms here, not danger)
const GRAIN_TYPES = [
  { name: "New snow", code: "PP", color: t.palette[0] },
  { name: "Rounded grains", code: "RG", color: t.palette[3] },
  { name: "Faceted crystals", code: "FC", color: t.palette[5] },
  { name: "Depth hoar", code: "DH", color: t.palette[2] },
  { name: "Surface hoar", code: "SH", color: t.palette[6] },
  { name: "Melt forms", code: "MF", color: t.palette[4] },
];
const SURFACE_HOAR = "Surface hoar";
const HEIGHT_TITLE = "Height above ground (cm)";
const STATION = "Säumerjoch, 2,250 m";

// Columns: set these to your data's column names
const DATE = "Date"; // role: date
const LAYER = "Layer"; // role: layer
const LAYER_BOTTOM = "Layer bottom (cm)"; // role: layer_bottom_cm
const LAYER_TOP = "Layer top (cm)"; // role: layer_top_cm
const GRAIN_TYPE = "Grain type"; // role: grain_type

// Data: replace this block with your own records, one object per layer and date
const data = (() => {
  // A small daily snowpack model: each layer keeps its mass per area (kg/m²) and settles to a
  // higher density, so its thickness (mass / density) only shrinks; the spring melt eats from the top
  let seed = 2025;
  const rand = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
  const start = Date.UTC(2024, 10, 1);
  const nDays = 212; // 1 Nov 2024 to 31 May 2025
  const storms = new Map([
    [5, 22], [17, 14], [25, 8], [32, 26], [43, 34], [50, 9], [56, 30], [64, 10], [72, 46], [85, 18],
    [95, 40], [101, 8], [108, 28], [114, 12], [120, 36], [127, 9], [133, 24], [147, 20], [161, 14],
  ]); // day after 1 Nov -> new snow (cm)
  const hoarDay = 69; // clear nights before the 12 Jan storm grow surface hoar
  const coldSpell = 92; // a clear, cold spell facets the snow surface
  const meltStart = 140; // spring melt from 21 Mar
  const layers = [];
  const rows = [];
  let nextId = 1;
  for (let day = 0; day < nDays; day++) {
    if (storms.has(day)) {
      const cm = storms.get(day) * (0.9 + 0.2 * rand());
      const rho = 85 + 30 * rand();
      layers.push({ id: nextId++, mass: (cm / 100) * rho, rho, type: "New snow", age: 0, facetAge: 0 });
    }
    if (day === hoarDay) layers.push({ id: nextId++, mass: 0.018 * 120, rho: 120, type: SURFACE_HOAR, age: 0, facetAge: 0 });

    let snowHeight = layers.reduce((s, l) => s + (100 * l.mass) / l.rho, 0);
    let load = 0;
    let bottom = snowHeight;
    const wetDepth = day >= meltStart ? (day - meltStart) * 2.2 : 0;
    for (let i = layers.length - 1; i >= 0; i--) {
      const l = layers[i];
      const top = bottom;
      bottom -= (100 * l.mass) / l.rho;
      l.age += 1;
      if (wetDepth > 0 && top >= snowHeight - wetDepth) l.type = "Melt forms";
      else if (l.type === "New snow" && day < 61 && snowHeight < 70 && bottom < 40 && l.age > 6) l.type = "Faceted crystals";
      else if (l.type === "New snow" && day === coldSpell && i === layers.length - 1) l.type = "Faceted crystals";
      else if (l.type === "New snow" && l.age > 7) l.type = "Rounded grains";
      if (l.type === "Faceted crystals" && day < 90 && bottom < 20) l.facetAge += 1;
      if (l.type === "Faceted crystals" && l.facetAge > 22) l.type = "Depth hoar";
      const rhoMax = { "Melt forms": 470, "Depth hoar": 290, "Surface hoar": 200, "Faceted crystals": 320 }[l.type] ?? 380;
      const rate = l.type === "Melt forms" ? 0.06 : l.type === SURFACE_HOAR ? 0.01 : Math.min(0.06, 0.012 + 0.0003 * load);
      l.rho = Math.max(l.rho, l.rho + (rhoMax - l.rho) * rate);
      load += l.mass;
    }

    let melt = day >= meltStart ? Math.min(28, (day - meltStart) * 0.26) : 0;
    while (melt > 0 && layers.length) {
      const top = layers[layers.length - 1];
      const take = Math.min(melt, top.mass);
      top.mass -= take;
      melt -= take;
      if (top.mass < 0.05) layers.pop();
    }

    if (day % 2 === 0 && layers.length) {
      const iso = new Date(start + day * 86400000).toISOString().slice(0, 10);
      let edge = 0;
      for (const l of layers) {
        const thick = Math.floor((10000 * l.mass) / l.rho) / 100;
        const next = Math.round((edge + thick) * 100) / 100;
        rows.push({ [DATE]: iso, [LAYER]: l.id, [LAYER_BOTTOM]: edge, [LAYER_TOP]: next, [GRAIN_TYPE]: l.type });
        edge = next;
      }
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data
  .filter((d) => d[DATE] != null && d[LAYER] != null && d[LAYER_BOTTOM] != null && d[LAYER_TOP] != null)
  .map((d) => ({ time: +new Date(d[DATE]), layer: d[LAYER], bottom: d[LAYER_BOTTOM], top: d[LAYER_TOP], grain: d[GRAIN_TYPE] }));
const times = [...new Set(rows.map((r) => r.time))].sort((a, b) => a - b);
const step = d3.median(d3.pairs(times, (a, b) => b - a)) ?? 86400000;
const nextTime = new Map(times.map((tm, i) => [tm, Math.min(times[i + 1] ?? Infinity, tm + step)]));

// Colors: known grain types keep their convention color, others take the unused Imprint hues
const known = new Map(GRAIN_TYPES.map((g) => [g.name, g]));
const extraHues = t.palette.filter((c) => !GRAIN_TYPES.some((g) => g.color === c));
const grains = [...new Set(rows.map((r) => r.grain))];
const legendItems = [
  ...GRAIN_TYPES.filter((g) => grains.includes(g.name)),
  ...grains.filter((g) => !known.has(g)).map((g, i) => ({ name: String(g), code: null, color: extraHues[i] })),
];
const colorOf = new Map(legendItems.map((g) => [g.name, g.color]));

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// Scales: the date axis covers whole months of the winter, the height axis starts at the ground
const firstTime = times[0];
const lastTime = nextTime.get(times[times.length - 1]);
const x = d3.scaleUtc().domain([d3.utcMonth.floor(new Date(firstTime)), d3.utcMonth.ceil(new Date(lastTime))]).range([0, iw]);
const maxHeight = d3.max(rows, (r) => r.top);
const y = d3.scaleLinear().domain([0, maxHeight * 1.12]).nice().range([ih, 0]);

// Grid and axes
g.append("g").selectAll("line").data(y.ticks(8).filter((v) => v > 0)).join("line")
  .attr("x1", 0).attr("x2", iw).attr("y1", (v) => y(v)).attr("y2", (v) => y(v))
  .attr("stroke", t.grid).attr("stroke-width", 1);
const monthFormat = (dt) => d3.utcFormat(dt.getUTCMonth() === 0 ? "%b %Y" : "%b")(dt);
const xAxis = g.append("g").attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(x).ticks(d3.utcMonth.every(1)).tickFormat(monthFormat).tickSizeOuter(0));
const yAxis = g.append("g").call(d3.axisLeft(y).ticks(8).tickSizeOuter(0));
for (const ax of [xAxis, yAxis]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "15px");
  ax.selectAll(".tick line").attr("stroke", t.inkSoft);
  ax.select(".domain").attr("stroke", t.inkSoft);
}
xAxis.selectAll("text").attr("dy", "1.1em");
g.append("text").attr("x", iw / 2).attr("y", ih + 64).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "17px").text(DATE);
g.append("text").attr("transform", "rotate(-90)").attr("x", -ih / 2).attr("y", -64)
  .attr("text-anchor", "middle").attr("fill", t.ink).style("font-size", "17px").text(HEIGHT_TITLE);

// Layer bands: each layer is one stepped band, split where its grain type changes or a date is missing
const segments = [];
for (const layerRows of d3.group(rows, (r) => r.layer).values()) {
  const sorted = layerRows.slice().sort((a, b) => a.time - b.time);
  let current = null;
  for (const r of sorted) {
    const contiguous = current && current.end === r.time;
    if (!contiguous || current.grain !== r.grain) {
      current = { grain: r.grain, points: [], end: null };
      segments.push(current);
    }
    current.points.push(r);
    current.end = nextTime.get(r.time);
  }
}
for (const s of segments) s.points.push({ ...s.points[s.points.length - 1], time: s.end });

const band = d3.area().x((p) => x(p.time)).y0((p) => y(p.bottom)).y1((p) => y(p.top)).curve(d3.curveStepAfter);
const edge = d3.line().x((p) => x(p.time)).y((p) => y(p.top)).curve(d3.curveStepAfter);
g.append("g").selectAll("path").data(segments).join("path")
  .attr("d", (s) => band(s.points))
  .attr("fill", (s) => colorOf.get(s.grain))
  .attr("stroke", (s) => colorOf.get(s.grain)).attr("stroke-width", 0.5);
g.append("g").selectAll("path").data(segments).join("path")
  .attr("d", (s) => edge(s.points)).attr("fill", "none")
  .attr("stroke", t.pageBg).attr("stroke-opacity", 0.45).attr("stroke-width", 0.6);

// Snow height: the top of the stack as a neutral-ink outline, rising from the ground at the first snow
const heightRuns = [];
for (const tm of times) {
  const h = d3.max(rows.filter((r) => r.time === tm), (r) => r.top);
  const run = heightRuns[heightRuns.length - 1];
  if (!run || run.end !== tm) heightRuns.push({ points: [{ time: tm, top: 0 }], end: null });
  const last = heightRuns[heightRuns.length - 1];
  last.points.push({ time: tm, top: h });
  last.end = nextTime.get(tm);
}
for (const run of heightRuns) {
  const lastTop = run.points[run.points.length - 1].top;
  run.points.push({ time: run.end, top: lastTop }, { time: run.end, top: 0 });
}
g.append("g").selectAll("path").data(heightRuns).join("path")
  .attr("d", (run) => edge(run.points)).attr("fill", "none")
  .attr("stroke", t.ink).attr("stroke-width", 2.6).attr("stroke-linejoin", "round");

// Surface hoar label: names the first buried surface hoar layer, with a leader line ending on the band
const snowHeightAt = new Map(times.map((tm) => [tm, d3.max(rows.filter((r) => r.time === tm), (r) => r.top)]));
const hoarRows = rows.filter((r) => r.grain === SURFACE_HOAR).sort((a, b) => a.time - b.time);
const buried = hoarRows.filter((r) => snowHeightAt.get(r.time) > r.top + 0.5);
if (buried.length) {
  const hoarLayer = buried[0].layer;
  const life = buried.filter((r) => r.layer === hoarLayer);
  const anchor = life[Math.floor(life.length * 0.3)];
  const ax = x((anchor.time + nextTime.get(anchor.time)) / 2);
  const ay = y((anchor.bottom + anchor.top) / 2);
  const labelY = Math.max(16, y(maxHeight) - 28);
  g.append("line").attr("x1", ax).attr("x2", ax).attr("y1", labelY + 8).attr("y2", ay)
    .attr("stroke", t.ink).attr("stroke-width", 1.3);
  g.append("circle").attr("cx", ax).attr("cy", ay).attr("r", 2.6).attr("fill", t.ink);
  g.append("text").attr("x", ax).attr("y", labelY).attr("text-anchor", "middle")
    .attr("fill", t.ink).style("font-size", "16px").style("font-weight", "600")
    .attr("stroke", t.pageBg).attr("stroke-width", 4).attr("paint-order", "stroke")
    .text(`${SURFACE_HOAR}, buried ${d3.utcFormat("%-d %b")(new Date(buried[0].time))}`);
}

// Legend: grain types in words, with their two-letter codes
const legend = svg.append("g").attr("transform", `translate(${margin.left},${margin.top - 34})`);
let lx = 0;
for (const item of legendItems) {
  const entry = legend.append("g").attr("transform", `translate(${lx},0)`);
  entry.append("rect").attr("width", 22).attr("height", 16).attr("y", -12).attr("rx", 2).attr("fill", item.color);
  const label = entry.append("text").attr("x", 30).attr("y", 1).attr("fill", t.inkSoft).style("font-size", "15px")
    .text(item.code ? `${item.name} (${item.code})` : item.name);
  lx += 30 + label.node().getComputedTextLength() + 34;
}
legend.append("line").attr("x1", lx).attr("x2", lx + 26).attr("y1", -4).attr("y2", -4)
  .attr("stroke", t.ink).attr("stroke-width", 2.6);
legend.append("text").attr("x", lx + 34).attr("y", 1).attr("fill", t.inkSoft).style("font-size", "15px")
  .text("Snow height");

// Title: station and winter, then the mandated anyplot part
const years = d3.extent(times, (tm) => new Date(tm).getUTCFullYear());
const title = `${STATION} · winter ${years[0]}–${String(years[1]).slice(-2)} · area-snowpack-layers · javascript · d3 · anyplot.ai`;
svg.append("text").attr("x", width / 2).attr("y", 46).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", `${Math.round(22 * Math.min(1, 67 / title.length))}px`).style("font-weight", "600")
  .text(title);
