// anyplot.ai
// contour-3d: 3D Contour Plot
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-26

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;
const margin = { top: 100, right: 200, bottom: 50, left: 40 };
const iw = width - margin.left - margin.right;
const ih = height - margin.top - margin.bottom;

// Columns: set these to your data's column names
const X = "Parameter X"; // role: x
const Y = "Parameter Y"; // role: y
const Z = "Objective Value"; // role: z

// Data: replace this block with your own records, one row per grid point (x, y, z)
const data = d3.cross(d3.range(42), d3.range(42), (j, i) => {
  const x = -5 + (10 * i) / 41;
  const y = -5 + (10 * j) / 41;
  const peak = 3.2 * Math.exp(-((x + 2) ** 2 + (y + 1.5) ** 2) / (2 * 1.8 ** 2));
  const valley = 2.6 * Math.exp(-((x - 2) ** 2 + (y - 1.8) ** 2) / (2 * 2.0 ** 2));
  return { [X]: x, [Y]: y, [Z]: peak - valley };
});

// Plot: reads only data and the constants above
const Z_EXAGGERATION = 1.3;
const xs = Array.from(new Set(data.map((d) => d[X]))).sort(d3.ascending);
const ys = Array.from(new Set(data.map((d) => d[Y]))).sort(d3.ascending);
const NX = xs.length;
const NY = ys.length;
const zLookup = new Map(data.filter((d) => d[Z] != null).map((d) => [`${d[X]}|${d[Y]}`, d[Z]]));
// grid nodes without a row take the mean of the rows present
const zFill = d3.mean(Array.from(zLookup.values()));
const zGrid = ys.map((y) => xs.map((x) => zLookup.get(`${x}|${y}`) ?? zFill));
const zFlat = zGrid.flat();
const zRawMin = d3.min(zFlat);
const zRawMax = d3.max(zFlat);
const zAbsMax = Math.max(Math.abs(zRawMin), Math.abs(zRawMax));

// The two critical points of the landscape, labeled on the surface to sharpen
// the data story beyond color alone.
const known = data.filter((d) => d[Z] != null);
const extrema = [
  { row: d3.greatest(known, (d) => d[Z]), label: "Maximum" },
  { row: d3.least(known, (d) => d[Z]), label: "Minimum" },
].map(({ row, label }) => ({ x: row[X], y: row[Y], z: row[Z], label }));

// --- Contour bands + isolines via marching squares on the raw grid ---------
const N_BANDS = 9;
const levels = d3.range(1, N_BANDS).map((k) => -zAbsMax + (k * 2 * zAbsMax) / N_BANDS);
const boundaries = [-zAbsMax, ...levels, zAbsMax];
const divScale = d3
  .scaleLinear()
  .domain(t.divMarks.map(([p]) => -zAbsMax + p * 2 * zAbsMax))
  .range(t.divMarks.map(([, c]) => c))
  .clamp(true);
const bandColors = d3.range(N_BANDS).map((k) => divScale((boundaries[k] + boundaries[k + 1]) / 2));

const contourGen = d3.contours().size([NX, NY]).thresholds(levels);
const bands = contourGen(zFlat); // ascending features; bands[k].value === levels[k]

// d3.contours reports cell centres at index + 0.5 and closes shapes on the 0 and NX / NY edges
const toUnit = (g, n) => Math.min(1, Math.max(0, (g - 0.5) / (n - 1)));
const gridToX = (i) => xs[0] + toUnit(i, NX) * (xs[NX - 1] - xs[0]);
const gridToY = (j) => ys[0] + toUnit(j, NY) * (ys[NY - 1] - ys[0]);
const onEdge = (a, b) =>
  (a[0] === b[0] && (a[0] === 0 || a[0] === NX)) || (a[1] === b[1] && (a[1] === 0 || a[1] === NY));

// --- Scene geometry in data space (camera-independent, built once) ---------
const xMin = xs[0];
const xMax = xs[NX - 1];
const yMin = ys[0];
const yMax = ys[NY - 1];
const zMinScaled = zRawMin * Z_EXAGGERATION;
const zMaxScaled = zRawMax * Z_EXAGGERATION;
const floorZ = zMinScaled - 0.35 * (zMaxScaled - zMinScaled);
const floorCorners = [
  [xMin, yMin, floorZ],
  [xMax, yMin, floorZ],
  [xMax, yMax, floorZ],
  [xMin, yMax, floorZ],
];

// Surface quads, filled by the mean height of their corners
const surfaceQuads = d3
  .cross(d3.range(NY - 1), d3.range(NX - 1), (j, i) => [j, i])
  .map(([j, i]) => {
    const corners = [
      [i, j],
      [i + 1, j],
      [i + 1, j + 1],
      [i, j + 1],
    ].map(([ci, cj]) => [xs[ci], ys[cj], zGrid[cj][ci] * Z_EXAGGERATION]);
    const avgZ = d3.mean(corners, (c) => c[2]) / Z_EXAGGERATION;
    const center = [0, 1, 2].map((a) => d3.mean(corners, (c) => c[a]));
    return { kind: "quad", corners, color: divScale(avgZ), center };
  });

// Isolines draped on the surface at each level's true height, as short segments
// that take part in the same depth sort as the quads
const isoSegments = [];
for (const feature of bands) {
  const levelZ = feature.value * Z_EXAGGERATION;
  for (const polygon of feature.coordinates) {
    for (const ring of polygon) {
      for (let k = 0; k < ring.length - 1; k++) {
        if (onEdge(ring[k], ring[k + 1])) continue; // grid-edge closure is not a level curve
        const a = [gridToX(ring[k][0]), gridToY(ring[k][1]), levelZ];
        const b = [gridToX(ring[k + 1][0]), gridToY(ring[k + 1][1]), levelZ];
        isoSegments.push({ kind: "iso", a, b, center: [0, 1, 2].map((ax) => (a[ax] + b[ax]) / 2) });
      }
    }
  }
}
const sceneItems = [...surfaceQuads, ...isoSegments];
const ISO_DEPTH_BIAS = 0.3; // about one grid cell: a line sits just in front of the quad it lies on

// Floor: the contour bands flattened onto the base plane, one opaque fill per band
const floorLayers = [{ rings: [floorCorners], color: bandColors[0] }];
bands.forEach((feature, idx) => {
  for (const polygon of feature.coordinates) {
    floorLayers.push({
      rings: polygon.map((ring) => ring.map(([gi, gj]) => [gridToX(gi), gridToY(gj), floorZ])),
      color: bandColors[idx + 1],
    });
  }
});

const TICK_LEN = 0.5;
const Z_TICK_LEN = 0.4;
const CORNER_GUARD = 0.15;
const TICK_FONT = 15;
const TITLE_FONT = 18;
const NUM_GAP = 5; // px between a tick end and its numeral
const TITLE_GAP = 12; // px between the numerals and the axis name

// --- Camera state: elevation/azimuth orthographic projection ---------------
const INITIAL_ELEVATION = 30;
const INITIAL_AZIMUTH = -55;
const cross3 = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const dot3 = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const unit3 = (v) => v.map((c) => c / Math.hypot(...v));
let camDir, camRight, camUp; // set by orient()
let fit = { midX: 0, midY: 0, scale: 1 }; // set by refit()
const project = (p) => [dot3(p, camRight), dot3(p, camUp)];
const toScreen = (p) => {
  const [vx, vy] = project(p);
  return [margin.left + iw / 2 + (vx - fit.midX) * fit.scale, margin.top + ih / 2 - (vy - fit.midY) * fit.scale];
};
const pathOf = (pts) => pts.map((p, k) => `${k === 0 ? "M" : "L"}${p[0].toFixed(2)},${p[1].toFixed(2)}`).join("");

// Axis frame, rebuilt for every camera: the x and y axes run along the two floor
// edges that meet at the corner nearest the viewer, and the z axis stands at the
// left end of those two edges, so every tick points away from the surface
const inner = (v, lo, hi) => Math.abs(v - lo) > CORNER_GUARD * (hi - lo) && Math.abs(v - hi) > CORNER_GUARD * (hi - lo);
const axisFrame = () => {
  const corners = [
    [xMin, yMin],
    [xMax, yMin],
    [xMax, yMax],
    [xMin, yMax],
  ];
  const [fx, fy] = d3.greatest(corners, ([cx, cy]) => dot3([cx, cy, floorZ], camDir));
  const ox = fx === xMin ? xMax : xMin;
  const oy = fy === yMin ? yMax : yMin;
  const sx = fx === xMin ? -1 : 1; // outward side of the y edge
  const sy = fy === yMin ? -1 : 1; // outward side of the x edge
  const [zx, zy] = d3.least(
    [
      [ox, fy],
      [fx, oy],
    ],
    ([cx, cy]) => project([cx, cy, floorZ])[0]
  );
  const szx = zx === xMin ? -1 : 1;
  const szy = zy === yMin ? -1 : 1;
  const ticks = [
    ...d3
      .ticks(xMin, xMax, 4)
      .filter((v) => inner(v, xMin, xMax))
      .map((v) => ({ a: [v, fy, floorZ], b: [v, fy + sy * TICK_LEN, floorZ], text: d3.format(".0f")(v) })),
    ...d3
      .ticks(yMin, yMax, 4)
      .filter((v) => inner(v, yMin, yMax))
      .map((v) => ({ a: [fx, v, floorZ], b: [fx + sx * TICK_LEN, v, floorZ], text: d3.format(".0f")(v) })),
    // z ticks sit at the heights the surface is drawn at (value times the exaggeration)
    ...d3.ticks(zRawMin, zRawMax, 4).map((v) => {
      const h = v * Z_EXAGGERATION;
      return { a: [zx, zy, h], b: [zx + szx * Z_TICK_LEN, zy + szy * Z_TICK_LEN, h], text: d3.format(".1f")(v), z: true };
    }),
  ];
  const zMid = (floorZ + zMaxScaled) / 2;
  return {
    lines: [
      [[fx, fy, floorZ], [ox, fy, floorZ]],
      [[fx, fy, floorZ], [fx, oy, floorZ]],
      [[zx, zy, floorZ], [zx, zy, zMaxScaled]],
    ],
    ticks,
    // an axis name stands beside the middle of its own axis, beyond the numerals
    titles: [
      { a: [(fx + ox) / 2, fy, floorZ], b: [(fx + ox) / 2, fy + sy * TICK_LEN, floorZ], text: X, numW: 2 * 9, numH: TICK_FONT },
      { a: [fx, (fy + oy) / 2, floorZ], b: [fx + sx * TICK_LEN, (fy + oy) / 2, floorZ], text: Y, numW: 2 * 9, numH: TICK_FONT },
      { a: [zx, zy, zMid], b: [zx + szx * Z_TICK_LEN, zy + szy * Z_TICK_LEN, zMid], text: Z, numW: 4 * 9, numH: TICK_FONT, z: true },
    ],
    // far points the fit has to keep on the canvas: numerals and names beyond the tick ends
    reach: [
      [(fx + ox) / 2, fy + sy * 4.2, floorZ],
      [fx + sx * 4.2, (fy + oy) / 2, floorZ],
      [zx + szx * 4.2, zy + szy * 4.2, zMid],
      [zx + szx * 2.2, zy + szy * 2.2, zMaxScaled],
      [zx + szx * 2.2, zy + szy * 2.2, floorZ],
    ],
  };
};

// --- SVG mount: static groups, filled by refresh() --------------------------
const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const floorGroup = svg.append("g").attr("fill-rule", "evenodd").attr("stroke", "none");
const floorFrame = svg.append("path").attr("fill", "none").attr("stroke", t.inkSoft).attr("stroke-width", 1.2).attr("stroke-opacity", 0.6);
const surfaceGroup = svg.append("g").attr("stroke-linecap", "round");
const extremaGroup = svg.append("g");
const axisGroup = svg.append("g");
const axisLines = axisGroup.append("g").attr("stroke", t.inkSoft).attr("stroke-width", 2);
const axisTicks = axisGroup.append("g").attr("stroke", t.inkSoft).attr("stroke-width", 1.4);
const axisLabels = axisGroup.append("g");

// Depth of a scene item along the view direction; an isoline gets a small bias in front of its quad
const depth = (d) => dot3(d.center, camDir) + (d.kind === "iso" ? ISO_DEPTH_BIAS : 0);
// Screen direction of a tick (from its start to its end), or the fallback when it points along the view
const outward = (a, b, fallback) => {
  const [ax, ay] = toScreen(a);
  const [bx, by] = toScreen(b);
  const n = Math.hypot(bx - ax, by - ay);
  return n < 6 ? fallback : [(bx - ax) / n, (by - ay) / n];
};
// Centre of a w x h label whose near edge stands `gap` px beyond `end` in direction `dir`
const beyond = (end, dir, w, h, gap) => [end[0] + dir[0] * gap + (dir[0] * w) / 2, end[1] + dir[1] * gap + (dir[1] * h) / 2];

const extremaPts = extremaGroup.selectAll("g").data(extrema).join("g");
extremaPts.append("circle").attr("r", 4).attr("fill", t.pageBg).attr("stroke", t.ink).attr("stroke-width", 1.4);
extremaPts
  .append("text")
  .attr("dy", -12)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 3)
  .attr("paint-order", "stroke")
  .style("font-size", "15px")
  .style("font-weight", "600")
  .text((d) => d.label);

// Re-projects the whole scene for the current camera, on load and on every drag
function refresh(elevation, azimuth) {
  const el = (elevation * Math.PI) / 180;
  const az = (azimuth * Math.PI) / 180;
  camDir = [Math.cos(el) * Math.cos(az), Math.cos(el) * Math.sin(az), Math.sin(el)];
  camRight = unit3(cross3([0, 0, 1], camDir));
  camUp = unit3(cross3(camDir, camRight));

  const frame = axisFrame();
  const extent = [
    ...surfaceQuads.flatMap((q) => q.corners),
    ...floorCorners,
    ...frame.lines.flat(),
    ...frame.ticks.flatMap((k) => [k.a, k.b]),
    ...frame.reach,
  ].map(project);
  const [x0, x1] = d3.extent(extent, (p) => p[0]);
  const [y0, y1] = d3.extent(extent, (p) => p[1]);
  fit = { midX: (x0 + x1) / 2, midY: (y0 + y1) / 2, scale: 0.97 * Math.min(iw / (x1 - x0), ih / (y1 - y0)) };

  floorGroup
    .selectAll("path")
    .data(floorLayers)
    .join("path")
    .attr("d", (d) => d.rings.map((r) => pathOf(r.map(toScreen)) + "Z").join(""))
    .attr("fill", (d) => d.color);
  floorFrame.attr("d", pathOf(floorCorners.map(toScreen)) + "Z");

  // Far to near, quads and isoline segments in one list: a nearer quad hides the
  // arcs behind it, and an arc draws on top of the quad it lies on
  sceneItems.sort((a, b) => depth(a) - depth(b));
  surfaceGroup
    .selectAll("path")
    .data(sceneItems)
    .join("path")
    .attr("d", (d) => (d.kind === "quad" ? pathOf(d.corners.map(toScreen)) + "Z" : pathOf([d.a, d.b].map(toScreen))))
    .attr("fill", (d) => (d.kind === "quad" ? d.color : "none"))
    .attr("stroke", (d) => (d.kind === "quad" ? d.color : t.pageBg))
    .attr("stroke-width", (d) => (d.kind === "quad" ? 0.6 : 1.6))
    .attr("stroke-opacity", (d) => (d.kind === "quad" ? 1 : 0.85));

  extremaPts.attr("transform", (d) => `translate(${toScreen([d.x, d.y, d.z * Z_EXAGGERATION])})`);

  axisLines.selectAll("path").data(frame.lines).join("path").attr("d", (d) => pathOf(d.map(toScreen)));
  axisTicks.selectAll("path").data(frame.ticks).join("path").attr("d", (d) => pathOf([d.a, d.b].map(toScreen)));
  // Numerals and names are placed in screen space from the screen direction of their own tick,
  // so each one stands beside its tick end whichever way the camera looks
  const floorCenter = toScreen([(xMin + xMax) / 2, (yMin + yMax) / 2, floorZ]);
  const labels = [];
  for (const k of frame.ticks) {
    const end = toScreen(k.b);
    const away = Math.hypot(end[0] - floorCenter[0], end[1] - floorCenter[1]) || 1;
    const dir = outward(k.a, k.b, k.z ? [-1, 0] : [(end[0] - floorCenter[0]) / away, (end[1] - floorCenter[1]) / away]);
    const w = k.text.length * 8.5;
    labels.push({ text: k.text, pos: beyond(end, dir, w, TICK_FONT, NUM_GAP), tick: true, rot: 0 });
  }
  for (const k of frame.titles) {
    const end = toScreen(k.b);
    const away = Math.hypot(end[0] - floorCenter[0], end[1] - floorCenter[1]) || 1;
    const dir = outward(k.a, k.b, k.z ? [-1, 0] : [(end[0] - floorCenter[0]) / away, (end[1] - floorCenter[1]) / away]);
    const room = NUM_GAP + Math.abs(dir[0]) * k.numW + Math.abs(dir[1]) * k.numH + TITLE_GAP;
    const w = k.z ? TITLE_FONT : k.text.length * 10;
    const h = k.z ? k.text.length * 10 : TITLE_FONT;
    labels.push({ text: k.text, pos: beyond(end, dir, w, h, room), tick: false, rot: k.z ? -90 : 0 });
  }
  axisLabels
    .selectAll("text")
    .data(labels)
    .join("text")
    .attr("transform", (d) => `translate(${d.pos})${d.rot ? ` rotate(${d.rot})` : ""}`)
    .attr("text-anchor", "middle")
    .attr("dominant-baseline", "middle")
    .attr("fill", (d) => (d.tick ? t.inkSoft : t.ink))
    .style("font-size", (d) => `${d.tick ? TICK_FONT : TITLE_FONT}px`)
    .style("font-weight", (d) => (d.tick ? "400" : "600"))
    .text((d) => d.text);
}

// --- Interaction: drag-to-orbit (spec asks for rotation on interactive libs) -
let elevation = INITIAL_ELEVATION;
let azimuth = INITIAL_AZIMUTH;
refresh(elevation, azimuth);

const ORBIT_SENSITIVITY = 0.35;
const ELEVATION_LIMIT = 85;
svg.style("cursor", "grab").call(
  d3
    .drag()
    .on("start", () => svg.style("cursor", "grabbing"))
    .on("drag", (event) => {
      azimuth += event.dx * ORBIT_SENSITIVITY;
      elevation = Math.max(-ELEVATION_LIMIT, Math.min(ELEVATION_LIMIT, elevation - event.dy * ORBIT_SENSITIVITY));
      refresh(elevation, azimuth);
    })
    .on("end", () => svg.style("cursor", "grab"))
);

// --- Colorbar: discrete contour-band legend for the value scale -------------
const cbWidth = 26;
const cbX = width - margin.right + 50;
const cbTop = margin.top + 40;
const cbBottom = height - margin.bottom - 40;
const cbScale = d3.scaleLinear().domain([-zAbsMax, zAbsMax]).range([cbBottom, cbTop]);
const colorbarSegments = d3.range(N_BANDS).map((k) => ({
  y0: cbScale(boundaries[k]),
  y1: cbScale(boundaries[k + 1]),
  color: bandColors[k],
}));

const cbGroup = svg.append("g");
cbGroup
  .selectAll("rect")
  .data(colorbarSegments)
  .join("rect")
  .attr("x", cbX)
  .attr("y", (d) => Math.min(d.y0, d.y1))
  .attr("width", cbWidth)
  .attr("height", (d) => Math.abs(d.y1 - d.y0))
  .attr("fill", (d) => d.color);

cbGroup
  .append("rect")
  .attr("x", cbX)
  .attr("y", cbTop)
  .attr("width", cbWidth)
  .attr("height", cbBottom - cbTop)
  .attr("fill", "none")
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.2);

const cbTicks = d3.ticks(-zAbsMax, zAbsMax, 6);
cbGroup
  .selectAll("line.cb-tick")
  .data(cbTicks)
  .join("line")
  .attr("class", "cb-tick")
  .attr("x1", cbX + cbWidth)
  .attr("x2", cbX + cbWidth + 8)
  .attr("y1", (d) => cbScale(d))
  .attr("y2", (d) => cbScale(d))
  .attr("stroke", t.inkSoft)
  .attr("stroke-width", 1.2);

cbGroup
  .selectAll("text.cb-label")
  .data(cbTicks)
  .join("text")
  .attr("class", "cb-label")
  .attr("x", cbX + cbWidth + 14)
  .attr("y", (d) => cbScale(d))
  .attr("dominant-baseline", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "15px")
  .text((d) => d3.format(".1f")(d));

cbGroup
  .append("text")
  .attr("x", cbX + cbWidth / 2)
  .attr("y", cbTop - 18)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "16px")
  .style("font-weight", "600")
  .text(Z);

// --- Title ----------------------------------------------------------------
const TITLE = "Optimization Landscape · contour-3d · javascript · d3 · anyplot.ai";
const TITLE_BASE_FONT = 22;
const TITLE_FLOOR_FONT = 15;
const titleFontSize = Math.max(TITLE_FLOOR_FONT, Math.round(TITLE_BASE_FONT * Math.min(1, 67 / TITLE.length)));

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", 56)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", `${titleFontSize}px`)
  .style("font-weight", "600")
  .text(TITLE);
