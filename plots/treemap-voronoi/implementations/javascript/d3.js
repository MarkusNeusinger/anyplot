// anyplot.ai
// treemap-voronoi: Voronoi Treemap with Area-Proportional Cells
// Library: d3 7.9.2 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-25
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Constants
const TARGET_ERROR = 0.004; // stop once the summed absolute area error is below this share of the region
const MAX_ITERATIONS = 600;
const CIRCLE_SIDES = 180; // the bounding circle, drawn as a many-sided polygon

// Keeps the part of a convex polygon where a*x + b*y <= c (Sutherland–Hodgman, one edge)
const clipHalfPlane = (poly, a, b, c) => {
  const out = [];
  poly.forEach((p, k) => {
    const q = poly[(k + 1) % poly.length];
    const fp = a * p[0] + b * p[1] - c;
    const fq = a * q[0] + b * q[1] - c;
    if (fp <= 0) out.push(p);
    if ((fp < 0 && fq > 0) || (fp > 0 && fq < 0)) {
      const s = fp / (fp - fq);
      out.push([p[0] + s * (q[0] - p[0]), p[1] + s * (q[1] - p[1])]);
    }
  });
  return out;
};

// Power diagram cell of every site inside a convex region: one half-plane per other site
const powerCells = (sites, region) =>
  sites.map((si, i) =>
    sites.reduce((poly, sj, j) => {
      if (j === i || poly.length < 3) return poly;
      const c = sj.x * sj.x + sj.y * sj.y - sj.w - (si.x * si.x + si.y * si.y - si.w);
      return clipHalfPlane(poly, 2 * (sj.x - si.x), 2 * (sj.y - si.y), c);
    }, region)
  );

// Caps each weight at the squared distance to its nearest site, so no site swallows a neighbour
const capWeights = (sites) =>
  sites.forEach((a) => {
    const d2 = d3.min(sites, (b) => (b === a ? Infinity : (a.x - b.x) ** 2 + (a.y - b.y) ** 2));
    a.w = Math.min(a.w, d2);
  });

// Iterative weighted Voronoi layout (Lloyd-style centroid moves + area-driven weights)
const voronoiTreemap = (region, values, rand) => {
  const regionArea = Math.abs(d3.polygonArea(region));
  const total = d3.sum(values);
  const [x0, x1] = d3.extent(region, (p) => p[0]);
  const [y0, y1] = d3.extent(region, (p) => p[1]);
  const sites = values.map((v) => {
    let p;
    do p = [x0 + rand() * (x1 - x0), y0 + rand() * (y1 - y0)];
    while (!d3.polygonContains(region, p));
    return { x: p[0], y: p[1], w: regionArea / values.length / 20, target: (v / total) * regionArea };
  });
  let cells = powerCells(sites, region);
  for (let it = 0; it < MAX_ITERATIONS; it++) {
    const areas = cells.map((c) => (c.length > 2 ? Math.abs(d3.polygonArea(c)) : 0));
    if (d3.sum(sites, (s, i) => Math.abs(areas[i] - s.target)) / regionArea < TARGET_ERROR) break;
    sites.forEach((s, i) => {
      if (areas[i] > 0) [s.x, s.y] = d3.polygonCentroid(cells[i]);
      s.w = Math.max(s.w * (areas[i] > 0 ? Math.min(s.target / areas[i], 2) : 2), 1e-3);
    });
    capWeights(sites);
    cells = powerCells(sites, region);
  }
  return cells;
};

// Text ink with the higher WCAG contrast against a fill
const luminance = (hex) => {
  const { r, g, b } = d3.rgb(hex);
  const lin = (v) => ((v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
};
const inkOn = (fill) => {
  const lf = luminance(fill);
  const contrast = (ink) => (Math.max(lf, luminance(ink)) + 0.05) / (Math.min(lf, luminance(ink)) + 0.05);
  return contrast("#1A1A17") >= contrast("#F0EFE8") ? "#1A1A17" : "#F0EFE8";
};

// Columns: set these to your data's column names
const COST_AREA = "Cost area"; // role: group
const COST_ITEM = "Cost item"; // role: item
const COST = "Monthly cost (thousand EUR)"; // role: value

// Data: replace this block with your own records, one object per row
const data = [
  ["Personnel", "Drivers", 890],
  ["Personnel", "Warehouse staff", 380],
  ["Personnel", "Dispatch & planning", 140],
  ["Personnel", "Management", 110],
  ["Fuel & Energy", "Diesel", 610],
  ["Fuel & Energy", "HVO biofuel", 120],
  ["Fuel & Energy", "EV charging", 70],
  ["Fuel & Energy", "AdBlue", 25],
  ["Fleet", "Truck leasing", 420],
  ["Fleet", "Maintenance & repairs", 210],
  ["Fleet", "Trailer leasing", 150],
  ["Fleet", "Vehicle insurance", 95],
  ["Fleet", "Tyres", 65],
  ["Subcontracting", "Subcontracted haulage", 330],
  ["Subcontracting", "Last-mile partners", 210],
  ["Warehousing", "Hub rent", 260],
  ["Warehousing", "Forklifts & handling", 75],
  ["Warehousing", "Utilities", 60],
  ["Warehousing", "Packaging", 45],
  ["Road & Tolls", "Motorway tolls", 240],
  ["Road & Tolls", "Ferry & tunnel fees", 55],
  ["Road & Tolls", "Parking", 30],
  ["IT & Admin", "Office & admin", 85],
  ["IT & Admin", "Customs brokerage", 65],
  ["IT & Admin", "Telematics", 50],
  ["IT & Admin", "Routing software", 40],
].map(([area, item, cost]) => ({ [COST_AREA]: area, [COST_ITEM]: item, [COST]: cost }));

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[COST] != null && d[COST] > 0 && d[COST_AREA] != null);
const groups = Array.from(d3.group(rows, (d) => d[COST_AREA]), ([name, items]) => ({ name, items }));
const grandTotal = d3.sum(rows, (d) => d[COST]);
const pct = d3.format(".1%");

// Layout: group regions inside the circle first, then the items inside each region
const cx = width / 2;
const cy = 585;
const radius = 470;
const circle = d3.range(CIRCLE_SIDES).map((k) => {
  const a = (2 * Math.PI * k) / CIRCLE_SIDES;
  return [cx + radius * Math.cos(a), cy + radius * Math.sin(a)];
});
let seed = 42;
const rand = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
const groupCells = voronoiTreemap(circle, groups.map((g) => d3.sum(g.items, (d) => d[COST])), rand);
groups.forEach((g, gi) => {
  g.color = t.palette[gi];
  g.cell = groupCells[gi];
  const cells = voronoiTreemap(g.cell, g.items.map((d) => d[COST]), rand);
  const ranked = d3.sort(d3.range(g.items.length), (k) => -g.items[k][COST]);
  const shade = d3.interpolateRgb(d3.interpolateRgb(g.color, "#000000")(0.3), d3.interpolateRgb(g.color, "#FFFFFF")(0.35));
  ranked.forEach((k, rank) => {
    const d = g.items[k];
    d.cell = cells[k];
    d.fill = d3.color(shade(g.items.length > 1 ? rank / (g.items.length - 1) : 0.4)).formatHex();
  });
});

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);
const line = d3.line().curve(d3.curveLinearClosed);

// Item cells, then thick group borders on top
svg.append("g").selectAll("path").data(rows.filter((d) => d.cell.length > 2)).join("path")
  .attr("d", (d) => line(d.cell))
  .attr("fill", (d) => d.fill)
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 1.6)
  .attr("stroke-linejoin", "round");
svg.append("g").selectAll("path").data(groups.filter((g) => g.cell.length > 2)).join("path")
  .attr("d", (g) => line(g.cell))
  .attr("fill", "none")
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 7)
  .attr("stroke-linejoin", "round")
  .attr("pointer-events", "none");
svg.append("path").attr("d", line(circle)).attr("pointer-events", "none").attr("fill", "none").attr("stroke", t.inkSoft).attr("stroke-width", 1.5);

// Item labels: the name (on one line, or split over two) above the share, placed where the whole block
// fits inside the cell with a clear margin to its borders; type shrinks by up to 20 % before a cell stays bare
const measurer = svg.append("text").attr("visibility", "hidden");
const textWidth = (str, size, weight) =>
  measurer.style("font-size", `${size}px`).style("font-weight", weight).text(str).node().getComputedTextLength();
const NAME_SIZE = 16;
const SHARE_SIZE = 15;
const LABEL_MARGIN = 7; // clearance between label text and the cell border, in px
const MIN_SCALE = 0.8;
const LINE_GAP = 1.22;

// Candidate line layouts for a label: name on one line, or split at the space that balances the halves
const layoutsFor = (name, share) => {
  const shareLine = { text: share, size: SHARE_SIZE, weight: 400 };
  if (!name) return [[shareLine]];
  const words = name.split(" ");
  const options = [[{ text: name, size: NAME_SIZE, weight: 600 }, shareLine]];
  if (words.length > 1) {
    const splits = d3.range(1, words.length).map((k) => [words.slice(0, k).join(" "), words.slice(k).join(" ")]);
    const [first, second] = d3.least(splits, ([a, b]) => Math.abs(a.length - b.length));
    options.push([first, second].map((text) => ({ text, size: NAME_SIZE, weight: 600 })).concat(shareLine));
  }
  return options;
};

// Largest scale at which the block fits around some point of the cell; returns its baselines and the scale
const fitLabel = (cell, layouts) => {
  const [centreX, centreY] = d3.polygonCentroid(cell);
  const [x0, x1] = d3.extent(cell, (p) => p[0]);
  const [y0, y1] = d3.extent(cell, (p) => p[1]);
  const spots = d3.cross(d3.range(x0, x1, 4), d3.range(y0, y1, 4))
    .filter((p) => d3.polygonContains(cell, p))
    .sort((a, b) => Math.hypot(a[0] - centreX, a[1] - centreY) - Math.hypot(b[0] - centreX, b[1] - centreY));
  for (let scale = 1; scale >= MIN_SCALE - 1e-9; scale -= 0.05) {
    for (const lines of layouts) {
      const widths = lines.map((l) => textWidth(l.text, l.size * scale, l.weight));
      const pitch = lines.map((l) => l.size * scale * LINE_GAP);
      const blockHeight = d3.sum(pitch);
      for (const [px, py] of spots) {
        let top = py - blockHeight / 2;
        const baselines = [];
        const fits = lines.every((l, k) => {
          const rowTop = top;
          top += pitch[k];
          baselines.push(rowTop + pitch[k] * 0.78);
          const corners = [
            [px - widths[k] / 2 - LABEL_MARGIN, rowTop - LABEL_MARGIN * 0.4],
            [px + widths[k] / 2 + LABEL_MARGIN, rowTop - LABEL_MARGIN * 0.4],
            [px - widths[k] / 2 - LABEL_MARGIN, rowTop + pitch[k] + LABEL_MARGIN * 0.4],
            [px + widths[k] / 2 + LABEL_MARGIN, rowTop + pitch[k] + LABEL_MARGIN * 0.4],
          ];
          return corners.every((c) => d3.polygonContains(cell, c));
        });
        if (fits) return { x: px, baselines, lines, scale };
      }
    }
  }
  return null;
};

const labelGroup = svg.append("g").attr("pointer-events", "none");
rows.filter((d) => d.cell.length > 2).forEach((d) => {
  const fit = fitLabel(d.cell, layoutsFor(d[COST_ITEM] ?? "", pct(d[COST] / grandTotal)));
  if (!fit) return;
  const text = labelGroup.append("text").attr("text-anchor", "middle").attr("fill", inkOn(d.fill));
  fit.lines.forEach((l, k) => {
    text.append("tspan").attr("x", fit.x).attr("y", fit.baselines[k])
      .style("font-size", `${l.size * fit.scale}px`).style("font-weight", l.weight).text(l.text);
  });
});
measurer.remove();

// Hover box in the page's own colours: item, cost area, monthly cost and share of the total
const tip = d3.select("#container").append("div")
  .style("position", "fixed").style("display", "none").style("pointer-events", "none").style("z-index", 10)
  .style("padding", "10px 14px").style("border-radius", "6px").style("font-size", "15px").style("line-height", "1.45")
  .style("background", t.elevatedBg).style("color", t.ink).style("border", `1px solid ${t.inkSoft}`)
  .style("box-shadow", "0 2px 8px rgba(0,0,0,0.25)");
const showTip = (event, d) => {
  tip.selectAll("*").remove();
  tip.append("div").style("font-weight", "600").text(d[COST_ITEM] ?? "(unnamed item)");
  [[COST_AREA, d[COST_AREA]], [COST, d3.format(",")(d[COST])], ["Share of total", pct(d[COST] / grandTotal)]]
    .forEach(([label, value]) => tip.append("div").text(`${label}: ${value}`));
  const box = tip.style("display", "block").node().getBoundingClientRect();
  const left = Math.min(event.clientX + 16, window.innerWidth - box.width - 8);
  const top = Math.min(event.clientY + 16, window.innerHeight - box.height - 8);
  tip.style("left", `${Math.max(left, 8)}px`).style("top", `${Math.max(top, 8)}px`);
};
svg.select("g").selectAll("path")
  .on("pointerenter pointermove", showTip)
  .on("pointerleave", () => tip.style("display", "none"));

// Title and subtitle
svg.append("text").attr("x", width / 2).attr("y", 48).attr("text-anchor", "middle")
  .attr("fill", t.ink).style("font-size", "24px").style("font-weight", "600")
  .text("treemap-voronoi · javascript · d3 · anyplot.ai");
svg.append("text").attr("x", width / 2).attr("y", 80).attr("text-anchor", "middle")
  .attr("fill", t.inkSoft).style("font-size", "16px")
  .text(`${COST} by ${COST_AREA.toLowerCase()} and ${COST_ITEM.toLowerCase()} · total ${d3.format(",")(grandTotal)} · cell area ∝ cost`);

// Legend: one swatch per group with its share of the total
const columns = Math.min(groups.length, 4);
const colWidth = 270;
const legend = svg.append("g")
  .attr("transform", `translate(${(width - columns * colWidth) / 2},${cy + radius + 42})`);
const entry = legend.selectAll("g").data(groups).join("g")
  .attr("transform", (g, i) => `translate(${(i % columns) * colWidth},${Math.floor(i / columns) * 34})`);
entry.append("rect").attr("width", 20).attr("height", 20).attr("y", -15).attr("rx", 3).attr("fill", (g) => g.color);
entry.append("text").attr("x", 30).attr("fill", t.ink).style("font-size", "16px")
  .text((g) => `${g.name}  ${pct(d3.sum(g.items, (d) => d[COST]) / grandTotal)}`);
