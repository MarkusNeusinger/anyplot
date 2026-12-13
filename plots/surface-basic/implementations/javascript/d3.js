// anyplot.ai
// surface-basic: Basic 3D Surface Plot
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 100, right: 260, bottom: 70, left: 120 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const X = "Position X (m)"; // role: x
const Y = "Position Y (m)"; // role: y
const Z = "Wave Amplitude"; // role: z

// Data: standing-wave interference amplitude on a 38 x 38 grid, one record per grid point
const GRID_N = 38;
const EXTENT = 4;
const axisValues = d3.range(GRID_N).map((i) => -EXTENT + (2 * EXTENT * i) / (GRID_N - 1));
const data = axisValues.flatMap((x) => axisValues.map((y) => ({ [X]: x, [Y]: y, [Z]: Math.sin(x) * Math.cos(y) })));

// Plot: reads only data and the constants above
const xs = Array.from(new Set(data.map((d) => d[X]))).sort(d3.ascending);
const ys = Array.from(new Set(data.map((d) => d[Y]))).sort(d3.ascending);
const zLookup = new Map(data.map((d) => [`${d[X]}|${d[Y]}`, d[Z]]));
const zGrid = xs.map((x) => ys.map((y) => zLookup.get(`${x}|${y}`)));
const [xLo, xHi] = d3.extent(xs);
const [yLo, yHi] = d3.extent(ys);
const [zMin, zMax] = d3.extent(data, (d) => d[Z]);
const gridX = xs.length;
const gridY = ys.length;

// Vertical exaggeration so height variation reads clearly against the x/y span
const zWorld = (z) => z * 0.65 * Math.max(xHi - xLo, yHi - yLo) / 2;

// Azimuth spin around Z, then elevation tilt; mutable so drag-to-rotate can re-project
let azimuth = (-35 * Math.PI) / 180;
let elevation = (26 * Math.PI) / 180;
const MIN_ELEVATION = (6 * Math.PI) / 180;
const MAX_ELEVATION = (80 * Math.PI) / 180;

function project(x, y, z, az, el) {
  const x1 = x * Math.cos(az) - y * Math.sin(az);
  const y1 = x * Math.sin(az) + y * Math.cos(az);
  return { sx: x1, sy: y1 * Math.cos(el) - z * Math.sin(el), depth: y1 * Math.sin(el) + z * Math.cos(el) };
}

const originX = margin.left + iw / 2;
const originY = margin.top + ih / 2;

// x runs along the front-right edge, y along the front-left edge, z up the left corner
const axisSegments = {
  x: [[xLo, yHi, zWorld(zMin)], [xHi, yHi, zWorld(zMin)]],
  y: [[xLo, yLo, zWorld(zMin)], [xLo, yHi, zWorld(zMin)]],
  z: [[xLo, yLo, zWorld(zMin)], [xLo, yLo, zWorld(zMax)]],
};

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const surfaceG = svg.append("g").attr("class", "surface");
const axisG = svg.append("g").attr("class", "axes");

// Diverging Imprint ramp (fields stops): amplitude has a meaningful zero midpoint
const absMax = Math.max(Math.abs(zMin), Math.abs(zMax));
const color = d3
  .scaleLinear()
  .domain([-absMax, 0, absMax])
  .range(t.divFields.map(([, c]) => c))
  .clamp(true);

const lineGen = d3.line();
const xTicks = d3.scaleLinear().domain([xLo, xHi]).ticks(5);
const yTicks = d3.scaleLinear().domain([yLo, yHi]).ticks(5);
const zTicks = d3.scaleLinear().domain([zMin, zMax]).ticks(5);
const TICK_FONT = 17;
const LABEL_FONT = 21;

// View-fit state set by render(); toScreen maps a projected point onto the plot area
const fit = { sxCenter: 0, syCenter: 0, scaleX: 1, scaleY: 1 };
const proj = (x, y, z) => project(x, y, z, azimuth, elevation);
const toScreen = (p) => [originX + (p.sx - fit.sxCenter) * fit.scaleX, originY + (p.sy - fit.syCenter) * fit.scaleY];
const midpoint = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
const fmtTick = (v) => d3.format(".1f")(v).replace(/\.0$/, "");

// Unit normal of the segment a-b that points away from the box center
function outward(a, b, boxCenter) {
  const dx = b[0] - a[0];
  const dy = b[1] - a[1];
  const len = Math.hypot(dx, dy) || 1;
  let nx = -dy / len;
  let ny = dx / len;
  const m = midpoint(a, b);
  if (nx * (m[0] - boxCenter[0]) + ny * (m[1] - boxCenter[1]) < 0) {
    nx = -nx;
    ny = -ny;
  }
  return [nx, ny];
}

function drawTicks(worldToPoint, values, normal, offset) {
  for (const v of values) {
    const p = toScreen(proj(...worldToPoint(v)));
    axisG
      .append("text")
      .attr("x", p[0] + normal[0] * offset)
      .attr("y", p[1] + normal[1] * offset)
      .attr("dy", "0.35em")
      .attr("text-anchor", "middle")
      .attr("fill", t.inkSoft)
      .style("font-size", `${TICK_FONT}px`)
      .text(fmtTick(v));
  }
}

function addTitle(pos, text, rotate = false) {
  const el = axisG
    .append("text")
    .attr("x", pos[0])
    .attr("y", pos[1])
    .attr("dy", "0.35em")
    .attr("text-anchor", "middle")
    .attr("fill", t.ink)
    .style("font-size", `${LABEL_FONT}px`)
    .text(text);
  if (rotate) el.attr("transform", `rotate(-90 ${pos[0]} ${pos[1]})`);
}

// Re-projects and redraws the surface and axis triad for the current view
function render() {
  // Fit the projected bounding box into the plot area
  const corners = [];
  for (const x of [xLo, xHi]) {
    for (const y of [yLo, yHi]) {
      for (const z of [zWorld(zMin), zWorld(zMax)]) corners.push(proj(x, y, z));
    }
  }
  const sxExtent = d3.extent(corners, (d) => d.sx);
  const syExtent = d3.extent(corners, (d) => d.sy);
  fit.scaleX = 0.92 * (iw / (sxExtent[1] - sxExtent[0]));
  fit.scaleY = 0.92 * (ih / (syExtent[1] - syExtent[0]));
  fit.sxCenter = (sxExtent[0] + sxExtent[1]) / 2;
  fit.syCenter = (syExtent[0] + syExtent[1]) / 2;

  // One quad per grid cell, painter's algorithm back-to-front
  const quads = [];
  for (let i = 0; i < gridX - 1; i++) {
    for (let j = 0; j < gridY - 1; j++) {
      const cell = [
        [xs[i], ys[j], zGrid[i][j]],
        [xs[i + 1], ys[j], zGrid[i + 1][j]],
        [xs[i + 1], ys[j + 1], zGrid[i + 1][j + 1]],
        [xs[i], ys[j + 1], zGrid[i][j + 1]],
      ];
      if (cell.some((c) => c[2] == null)) continue;
      const projected = cell.map(([x, y, z]) => proj(x, y, zWorld(z)));
      quads.push({
        points: projected.map(toScreen),
        value: d3.mean(cell, (c) => c[2]),
        depth: d3.mean(projected, (p) => p.depth),
      });
    }
  }
  quads.sort((a, b) => a.depth - b.depth);

  surfaceG
    .selectAll("path")
    .data(quads)
    .join("path")
    .attr("d", (d) => lineGen(d.points) + "Z")
    .attr("fill", (d) => color(d.value))
    .attr("stroke", t.pageBg)
    .attr("stroke-width", 0.6)
    .attr("stroke-opacity", 0.5);

  // Axis triad from the bounding-box corner
  axisG.selectAll("*").remove();
  const seg = {};
  for (const key of ["x", "y", "z"]) {
    seg[key] = axisSegments[key].map((pt) => toScreen(proj(...pt)));
    axisG
      .append("line")
      .attr("x1", seg[key][0][0])
      .attr("y1", seg[key][0][1])
      .attr("x2", seg[key][1][0])
      .attr("y2", seg[key][1][1])
      .attr("stroke", t.inkSoft)
      .attr("stroke-width", 1.5);
  }

  // Tick labels sit outward from each axis line (away from the surface's screen center)
  const screenCorners = corners.map(toScreen);
  const boxCenter = [d3.mean(screenCorners, (p) => p[0]), d3.mean(screenCorners, (p) => p[1])];
  const xNormal = outward(...seg.x, boxCenter);
  const yNormal = outward(...seg.y, boxCenter);
  // the x tick at xLo shares the front corner with the y tick at yHi, so it is skipped
  drawTicks((v) => [v, yHi, zWorld(zMin)], xTicks.filter((v) => v > xLo), xNormal, 24);
  drawTicks((v) => [xLo, v, zWorld(zMin)], yTicks, yNormal, 24);

  // z ticks: placed to the left of the vertical axis
  for (const v of zTicks) {
    const p = toScreen(proj(xLo, yLo, zWorld(v)));
    axisG
      .append("text")
      .attr("x", p[0] - 12)
      .attr("y", p[1])
      .attr("dy", "0.35em")
      .attr("text-anchor", "end")
      .attr("fill", t.inkSoft)
      .style("font-size", `${TICK_FONT}px`)
      .text(d3.format(".1f")(v));
  }

  // Axis titles anchored at each axis line's own midpoint, pushed out past its tick labels
  const xTitle = midpoint(...seg.x);
  const yTitle = midpoint(...seg.y);
  const zTitle = midpoint(...seg.z);
  addTitle([xTitle[0] + xNormal[0] * 68, xTitle[1] + xNormal[1] * 68], X);
  addTitle([yTitle[0] + yNormal[0] * 68, yTitle[1] + yNormal[1] * 68], Y);
  addTitle([zTitle[0] - 78, zTitle[1]], Z, true);
}
render();

// Drag-to-rotate: re-projects the surface and axes live in the interactive HTML
svg.style("cursor", "grab").call(
  d3
    .drag()
    .on("start", () => svg.style("cursor", "grabbing"))
    .on("drag", (event) => {
      azimuth += event.dx * 0.008;
      elevation = Math.max(MIN_ELEVATION, Math.min(MAX_ELEVATION, elevation - event.dy * 0.008));
      render();
    })
    .on("end", () => svg.style("cursor", "grab")),
);

// Colorbar (height/color mapping)
const barX = width - margin.right + 90;
const barTop = margin.top + 40;
const barHeight = ih - 80;
const barWidth = 26;
const legendScale = d3.scaleLinear().domain([absMax, -absMax]).range([0, barHeight]);
const gradient = svg
  .append("defs")
  .append("linearGradient")
  .attr("id", "surface-basic-colorbar")
  .attr("x1", "0")
  .attr("x2", "0")
  .attr("y1", "0")
  .attr("y2", "1");
d3.range(0, 1.001, 0.1).forEach((stop) => {
  gradient
    .append("stop")
    .attr("offset", `${stop * 100}%`)
    .attr("stop-color", color(absMax - stop * 2 * absMax));
});
svg
  .append("rect")
  .attr("x", barX)
  .attr("y", barTop)
  .attr("width", barWidth)
  .attr("height", barHeight)
  .attr("fill", "url(#surface-basic-colorbar)")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1);
const legendG = svg
  .append("g")
  .attr("transform", `translate(${barX + barWidth},${barTop})`)
  .call(d3.axisRight(legendScale).ticks(5).tickFormat(d3.format(".1f")));
legendG.selectAll("text").attr("fill", t.inkSoft).style("font-size", `${TICK_FONT}px`);
legendG.selectAll("line").attr("stroke", t.grid);
legendG.select(".domain").attr("stroke", t.inkSoft);
svg
  .append("text")
  .attr("x", barX + barWidth / 2)
  .attr("y", barTop - 20)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${LABEL_FONT}px`)
  .text("Amplitude");

// Title
const title = "Wave Interference Surface · surface-basic · javascript · d3 · anyplot.ai";
const baselineFontSize = 30;
const titleFontSize = title.length > 67 ? Math.round(baselineFontSize * (67 / title.length)) : baselineFontSize;
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(title);
