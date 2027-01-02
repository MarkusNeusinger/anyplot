// anyplot.ai
// area-elevation-profile: Terrain Elevation Profile Along Transect
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 100, right: 70, bottom: 80, left: 90 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Short helper: the terrain's elevation (m) at a distance (km) along the transect
function elevAt(dist) {
  const peak = (h, c, w) => h * Math.exp(-Math.pow((dist - c) / w, 2));
  const ripple = 40 * Math.sin(dist * 1.9) + 25 * Math.sin(dist * 4.7) + 12 * Math.sin(dist * 9.3);
  return Math.max(640, 820 + peak(1180, 24, 11) + peak(-320, 40, 7) + peak(1480, 62, 13) + peak(-380, 80, 6) + peak(1060, 98, 9) + ripple);
}

// Columns: set these to your data's column names
const DISTANCE = "Distance (km)";  // role: distance
const ELEVATION = "Elevation (m)";  // role: elevation
const LANDMARK = "Landmark";  // role: landmark_name
const START_NAME = "Start";  // role: start_name
const END_NAME = "End";  // role: end_name

// Data: replace this block with your own records, one object per row
// A 120 km alpine trail sampled every 250 m, with seven named landmarks
const landmarkAt = { 24.5: "Pine Ridge Pass", 40: "Deer Meadow", 60.5: "Eagle Summit", 80: "Stone Hut", 96.75: "North Peak" };
const data = Array.from({ length: 481 }, (_, i) => {
  const dist = i * 0.25;
  return { [DISTANCE]: dist, [ELEVATION]: elevAt(dist), [LANDMARK]: landmarkAt[dist] ?? null, [START_NAME]: i === 0 ? "Trailhead" : null, [END_NAME]: i === 480 ? "Valley End" : null };
});

// Plot: reads only data and the constants above
const labelOf = (d) => d[START_NAME] ?? d[END_NAME] ?? d[LANDMARK];
const landmarks = data.filter((d) => labelOf(d) != null && Number.isFinite(d[ELEVATION]));
const [xMin, xMax] = d3.extent(data, (d) => d[DISTANCE]);

// --- SVG mount --------------------------------------------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const g   = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

// --- Scales -----------------------------------------------------------------
const xScale = d3.scaleLinear().domain([xMin, xMax]).range([0, iw]);
const [eMin, eMax] = d3.extent(data, (d) => d[ELEVATION]);
const yScale = d3.scaleLinear()
  .domain([Math.max(0, eMin - 120), eMax + 280])
  .nice()
  .range([ih, 0]);

// Compute actual vertical exaggeration from final scale domains
const [yDomMin, yDomMax] = yScale.domain();
const veActual = Math.round((ih * (xMax - xMin) * 1000) / ((yDomMax - yDomMin) * iw));

// --- Gradient fill definition -----------------------------------------------
const defs = svg.append("defs");
const grad = defs.append("linearGradient")
  .attr("id", "elevFill")
  .attr("x1", "0%").attr("y1", "0%")
  .attr("x2", "0%").attr("y2", "100%");
grad.append("stop").attr("offset", "0%")
  .attr("stop-color", t.palette[0]).attr("stop-opacity", 0.6);
grad.append("stop").attr("offset", "100%")
  .attr("stop-color", t.palette[0]).attr("stop-opacity", 0.05);

// --- Y-axis gridlines -------------------------------------------------------
g.append("g")
  .attr("class", "y-grid")
  .call(d3.axisLeft(yScale).tickSize(-iw).tickFormat("").ticks(6))
  .call(grd => {
    grd.selectAll(".tick line").attr("stroke", t.grid);
    grd.select(".domain").remove();
  });

const sampled = data.filter((d) => Number.isFinite(d[ELEVATION]) && Number.isFinite(d[DISTANCE]));

// --- Area fill --------------------------------------------------------------
g.append("path")
  .datum(sampled)
  .attr("fill", "url(#elevFill)")
  .attr("d", d3.area()
    .x(d => xScale(d[DISTANCE]))
    .y0(ih)
    .y1(d => yScale(d[ELEVATION]))
    .curve(d3.curveCatmullRom.alpha(0.5)));

// --- Elevation profile line -------------------------------------------------
g.append("path")
  .datum(sampled)
  .attr("fill", "none")
  .attr("stroke", t.palette[0])
  .attr("stroke-width", 2.5)
  .attr("d", d3.line()
    .x(d => xScale(d[DISTANCE]))
    .y(d => yScale(d[ELEVATION]))
    .curve(d3.curveCatmullRom.alpha(0.5)));

// --- Landmark annotations ---------------------------------------------------
landmarks.forEach((lm) => {
  const xPos   = xScale(lm[DISTANCE]);
  const yTerr  = yScale(lm[ELEVATION]);
  const anchor = lm[DISTANCE] < xMin + 0.07 * (xMax - xMin) ? "start" : lm[DISTANCE] > xMax - 0.07 * (xMax - xMin) ? "end" : "middle";
  const nameText = labelOf(lm);
  const valueText = `${Math.round(lm[ELEVATION])} m`;

  // Landmark name (measured first, so the block can clear the terrain under its own width)
  const nameEl = g.append("text")
    .attr("x", xPos)
    .attr("text-anchor", anchor).attr("fill", t.ink)
    .style("font-size", "15px").style("font-weight", "600")
    .text(nameText);
  const valueEl = g.append("text")
    .attr("x", xPos)
    .attr("text-anchor", anchor).attr("fill", t.inkSoft)
    .style("font-size", "14px")
    .text(valueText);
  const textW = Math.max(nameEl.node().getComputedTextLength(), valueEl.node().getComputedTextLength());
  const xLeft = anchor === "start" ? xPos : anchor === "end" ? xPos - textW : xPos - textW / 2;
  const xRight = xLeft + textW;
  // Highest terrain (smallest y) under the label's width, plus the dot itself
  const topY = d3.min(
    data.filter((d) => Number.isFinite(d[ELEVATION]) && xScale(d[DISTANCE]) >= xLeft - 6 && xScale(d[DISTANCE]) <= xRight + 6),
    (d) => yScale(d[ELEVATION])
  ) ?? yTerr;
  const labelY = Math.max(16, Math.min(topY, yTerr) - 42);

  // Dashed vertical line from terrain down to x-axis baseline
  g.append("line")
    .attr("x1", xPos).attr("y1", yTerr)
    .attr("x2", xPos).attr("y2", ih)
    .attr("stroke", t.inkSoft).attr("stroke-width", 1)
    .attr("stroke-dasharray", "4,3").attr("stroke-opacity", 0.45);

  // Dot at terrain surface
  g.append("circle")
    .attr("cx", xPos).attr("cy", yTerr).attr("r", 4.5)
    .attr("fill", t.ink)
    .attr("stroke", t.pageBg).attr("stroke-width", 2);

  // Thin connector from dot up to label
  g.append("line")
    .attr("x1", xPos).attr("y1", yTerr - 7)
    .attr("x2", xPos).attr("y2", labelY + 22 + 7)
    .attr("stroke", t.inkSoft).attr("stroke-width", 0.8).attr("stroke-opacity", 0.4);

  nameEl.attr("y", labelY);
  valueEl.attr("y", labelY + 22);
});

// --- Axes -------------------------------------------------------------------
const xAxisG = g.append("g")
  .attr("transform", `translate(0,${ih})`)
  .call(d3.axisBottom(xScale).ticks(10).tickSizeOuter(0)
    .tickFormat(d => `${d} km`));

const yAxisG = g.append("g")
  .call(d3.axisLeft(yScale).ticks(6).tickSizeOuter(0)
    .tickFormat(d => `${d3.format(",d")(d)} m`));

for (const ax of [xAxisG, yAxisG]) {
  ax.selectAll("text").attr("fill", t.inkSoft).style("font-size", "14px");
  ax.selectAll(".tick line").attr("stroke", t.grid);
  ax.select(".domain").attr("stroke", t.inkSoft);
}

// --- Axis labels ------------------------------------------------------------
svg.append("text")
  .attr("x", margin.left + iw / 2).attr("y", height - 20)
  .attr("text-anchor", "middle").attr("fill", t.inkSoft).style("font-size", "15px")
  .text(DISTANCE);

svg.append("text")
  .attr("transform", "rotate(-90)")
  .attr("x", -(margin.top + ih / 2)).attr("y", 26)
  .attr("text-anchor", "middle").attr("fill", t.inkSoft).style("font-size", "15px")
  .text(ELEVATION);

// --- Vertical exaggeration note ---------------------------------------------
svg.append("text")
  .attr("x", margin.left + iw - 8).attr("y", margin.top - 16)
  .attr("text-anchor", "end").attr("fill", t.inkSoft)
  .style("font-size", "14px").style("font-style", "italic")
  .text(`Vertical exaggeration: ${veActual}×`);

// --- Title ------------------------------------------------------------------
svg.append("text")
  .attr("x", width / 2).attr("y", 50)
  .attr("text-anchor", "middle").attr("fill", t.ink)
  .style("font-size", "22px").style("font-weight", "600")
  .text("area-elevation-profile · javascript · d3 · anyplot.ai");

// --- Hover tooltip ----------------------------------------------------------
const tip = d3.select("#container").append("div")
  .style("position", "absolute").style("pointer-events", "none").style("display", "none")
  .style("background", t.pageBg).style("color", t.ink).style("border", `1px solid ${t.grid}`)
  .style("padding", "6px 10px").style("border-radius", "4px").style("font-size", "14px");
const bisect = d3.bisector((d) => d[DISTANCE]).center;
g.append("rect").attr("width", iw).attr("height", ih).attr("fill", "transparent")
  .on("mousemove", (event) => {
    const d = sampled[bisect(sampled, xScale.invert(d3.pointer(event, g.node())[0]))];
    const box = document.querySelector("#container").getBoundingClientRect();
    tip.style("display", "block").style("left", `${event.clientX - box.left + 14}px`).style("top", `${event.clientY - box.top + 14}px`)
      .text(`${d[DISTANCE].toFixed(2)} km · ${Math.round(d[ELEVATION])} m`);
  })
  .on("mouseleave", () => tip.style("display", "none"));
