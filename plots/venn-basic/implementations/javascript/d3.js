// anyplot.ai
// venn-basic: Venn Diagram
// Library: d3 7.9.2 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;
const { width, height } = window.ANYPLOT_SIZE;

// Columns: set these to your data's column names
const SET_A = "Bees"; // role: set_a
const SET_B = "Butterflies"; // role: set_b
const SET_C = "Hoverflies"; // role: set_c
const SIZE = "Plant species"; // role: size

// Data: replace this block with your own records, one object per row.
// An invented meadow: plant species visited by bees, butterflies and hoverflies.
// Each row flags the sets it covers and counts every plant species in all of them (inclusive sizes).
const data = [
  { [SET_A]: true, [SET_B]: false, [SET_C]: false, [SIZE]: 57 },
  { [SET_A]: false, [SET_B]: true, [SET_C]: false, [SIZE]: 38 },
  { [SET_A]: false, [SET_B]: false, [SET_C]: true, [SIZE]: 46 },
  { [SET_A]: true, [SET_B]: true, [SET_C]: false, [SIZE]: 19 },
  { [SET_A]: true, [SET_B]: false, [SET_C]: true, [SIZE]: 26 },
  { [SET_A]: false, [SET_B]: true, [SET_C]: true, [SIZE]: 14 },
  { [SET_A]: true, [SET_B]: true, [SET_C]: true, [SIZE]: 11 },
];

// Plot: reads only data and the constants above
// Set names are the boolean columns (the third is optional); at most three sets fit a readable Venn.
const names = [SET_A, SET_B, SET_C].filter((name) => data.some((d) => d[name] != null));
const n = names.length;
const full = (1 << n) - 1;
const popcount = (m) => names.reduce((c, _, i) => c + ((m >> i) & 1), 0);
const unit = SIZE.toLowerCase();

// Inclusive size per region mask (bit i set = inside set i)
const inclusive = new Array(full + 1).fill(0);
for (const d of data) {
  const mask = names.reduce((m, name, i) => m | (d[name] ? 1 << i : 0), 0);
  if (mask > 0 && d[SIZE] != null) inclusive[mask] += d[SIZE];
}

// Exclusive count of a region: inclusion-exclusion over the supersets of its mask
const exclusive = (mask) => {
  let sum = 0;
  for (let m = mask; m <= full; m++) {
    if ((m & mask) === mask) sum += (popcount(m) - popcount(mask)) % 2 ? -inclusive[m] : inclusive[m];
  }
  return Math.max(0, sum);
};

const sets = names.map((name, i) => ({ name, size: inclusive[1 << i], color: t.palette[i] }));
const regions = d3.range(1, full + 1).map((mask) => ({
  mask,
  value: exclusive(mask),
  label: d3.range(n).filter((i) => (mask >> i) & 1).map((i) => names[i]).join(" and "),
}));
const total = d3.sum(regions, (d) => d.value);

// Area of the lens two circles share at centre distance d
const lens = (r1, r2, d) => {
  if (d >= r1 + r2) return 0;
  if (d <= Math.abs(r1 - r2)) return Math.PI * Math.min(r1, r2) ** 2;
  const a1 = Math.acos((d * d + r1 * r1 - r2 * r2) / (2 * d * r1));
  const a2 = Math.acos((d * d + r2 * r2 - r1 * r1) / (2 * d * r2));
  return r1 * r1 * (a1 - Math.sin(2 * a1) / 2) + r2 * r2 * (a2 - Math.sin(2 * a2) / 2);
};
// Centre distance at which the lens of two circles has the area of their shared count
const distanceFor = (r1, r2, area) => {
  let lo = Math.abs(r1 - r2);
  let hi = r1 + r2;
  for (let k = 0; k < 60; k++) {
    const mid = (lo + hi) / 2;
    if (lens(r1, r2, mid) > area) lo = mid;
    else hi = mid;
  }
  return (lo + hi) / 2;
};

// Unit layout: area = count, so radii follow sqrt(size) and each pair's whole overlap has its shared count
const r0 = sets.map((d) => Math.sqrt(d.size / Math.PI));
const pairD = (i, j) => distanceFor(r0[i], r0[j], inclusive[(1 << i) | (1 << j)]);
let c0 = [{ x: 0, y: 0 }];
if (n > 1) c0.push({ x: pairD(0, 1), y: 0 });
if (n > 2) {
  const dAB = pairD(0, 1);
  const dAC = pairD(0, 2);
  const dBC = pairD(1, 2);
  const px = (dAB * dAB + dAC * dAC - dBC * dBC) / (2 * dAB);
  c0.push({ x: px, y: -Math.sqrt(Math.max(0, dAC * dAC - px * px)) }); // third set on top
}

// Scale so the drawing spans 90 % of the width, centred between title block and bottom edge
const left = d3.min(c0, (c, i) => c.x - r0[i]);
const right = d3.max(c0, (c, i) => c.x + r0[i]);
const top = d3.min(c0, (c, i) => c.y - r0[i]);
const bottom = d3.max(c0, (c, i) => c.y + r0[i]);
const scale = Math.min((width * 0.9) / (right - left), (height * 0.78) / (bottom - top));
const headHeight = height * 0.115;
const offX = (width - (right - left) * scale) / 2 - left * scale;
const offY = headHeight + (height - headHeight - (bottom - top) * scale) / 2 - top * scale;
const centers = c0.map((c) => ({ x: offX + c.x * scale, y: offY + c.y * scale }));
const rad = r0.map((r) => r * scale);
const centroid = { x: d3.mean(centers, (c) => c.x), y: d3.mean(centers, (c) => c.y) };

// Label anchor of a region: the point inside it farthest from every circle edge
const labelPos = (mask) => {
  let best = { x: centers[0].x, y: centers[0].y, score: -Infinity };
  for (let x = d3.min(centers, (c, i) => c.x - rad[i]); x <= d3.max(centers, (c, i) => c.x + rad[i]); x += 3) {
    for (let y = d3.min(centers, (c, i) => c.y - rad[i]); y <= d3.max(centers, (c, i) => c.y + rad[i]); y += 3) {
      let score = Infinity;
      for (let i = 0; i < n; i++) {
        const inside = Math.hypot(x - centers[i].x, y - centers[i].y) < rad[i];
        const edge = Math.abs(Math.hypot(x - centers[i].x, y - centers[i].y) - rad[i]);
        score = Math.min(score, ((mask >> i) & 1) === (inside ? 1 : 0) ? edge : -edge);
      }
      if (score > best.score) best = { x, y, score };
    }
  }
  return best;
};

const svg = d3.select("#container").append("svg").attr("width", width).attr("height", height);

// Circles, light translucent fills so each overlap reads as a blend
svg
  .selectAll("circle.fill")
  .data(sets)
  .join("circle")
  .attr("class", "fill")
  .attr("cx", (d, i) => centers[i].x)
  .attr("cy", (d, i) => centers[i].y)
  .attr("r", (d, i) => rad[i])
  .attr("fill", (d) => d.color)
  .attr("fill-opacity", 0.32);

// Exclusive count of each region with its hover text; the halo keeps it readable over any fill
svg
  .selectAll("text.region")
  .data(regions)
  .join("text")
  .attr("class", "region")
  .attr("x", (d) => labelPos(d.mask).x)
  .attr("y", (d) => labelPos(d.mask).y)
  .attr("text-anchor", "middle")
  .attr("dominant-baseline", "central")
  .style("font-size", "30px")
  .style("font-weight", "600")
  .style("paint-order", "stroke")
  .attr("stroke", t.pageBg)
  .attr("stroke-width", 5)
  .attr("fill", t.ink)
  .text((d) => d.value)
  .append("title")
  .text((d) => `${d.label} only: ${d.value} ${unit}`);

// Thin outlines in the main text colour, in front of the fills and the counts
svg
  .selectAll("circle.outline")
  .data(sets)
  .join("circle")
  .attr("class", "outline")
  .attr("cx", (d, i) => centers[i].x)
  .attr("cy", (d, i) => centers[i].y)
  .attr("r", (d, i) => rad[i])
  .attr("fill", "none")
  .attr("stroke", t.ink)
  .attr("stroke-width", 1.5)
  .style("pointer-events", "none");

// Set name and size in the free corner beside each circle
const side = (i) => (n === 1 ? 0 : Math.sign(centers[i].x - centroid.x) || 0);
const tagAbove = (i) => (n === 3 ? centers[i].y < centroid.y : true);
const tag = svg
  .selectAll("g.tag")
  .data(sets)
  .join("g")
  .attr("class", "tag")
  .attr("transform", (d, i) => {
    const x = side(i) > 0 ? width * 0.97 : width * 0.03;
    const y = tagAbove(i) ? centers[i].y - rad[i] * 0.95 : height - 66;
    return `translate(${x}, ${y})`;
  })
  .attr("text-anchor", (d, i) => (side(i) > 0 ? "end" : "start"));

tag
  .append("text")
  .attr("y", (d, i) => -4)
  .attr("fill", t.ink)
  .style("font-size", "30px")
  .style("font-weight", "700")
  .text((d) => d.name);

tag
  .append("text")
  .attr("y", (d, i) => 28)
  .attr("fill", t.inkSoft)
  .style("font-size", "24px")
  .text((d) => `${d.size} ${unit}`);

// Title and what is counted
svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", height * 0.05)
  .attr("text-anchor", "middle")
  .attr("fill", t.ink)
  .style("font-size", "30px")
  .style("font-weight", "600")
  .text("venn-basic · javascript · d3 · anyplot.ai");

svg
  .append("text")
  .attr("x", width / 2)
  .attr("y", height * 0.05 + 38)
  .attr("text-anchor", "middle")
  .attr("fill", t.inkSoft)
  .style("font-size", "24px")
  .text(`${SIZE} by visiting insects, ${total} altogether`);
