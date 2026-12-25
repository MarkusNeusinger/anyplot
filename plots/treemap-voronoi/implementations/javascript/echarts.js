// anyplot.ai
// treemap-voronoi: Voronoi Treemap with Area-Proportional Cells
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-24
//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Constants: the layout is a weighted (power) Voronoi diagram, refined Lloyd-style
const LAYOUT_SEED = 7;
const CIRCLE_SIDES = 180;
const LIGHT_MIX = "#FAF8F1";  // shades of a group hue blend toward these two Imprint surface tones
const DARK_MIX = "#1A1A17";

const makeLcg = (seed) => () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
const polygonArea = (poly) =>
  Math.abs(poly.reduce((s, [x, y], i) => { const [x2, y2] = poly[(i + 1) % poly.length]; return s + x * y2 - x2 * y; }, 0)) / 2;
const polygonCentroid = (poly) => {
  let a = 0, cx = 0, cy = 0;
  poly.forEach(([x, y], i) => {
    const [x2, y2] = poly[(i + 1) % poly.length];
    const f = x * y2 - x2 * y;
    a += f; cx += (x + x2) * f; cy += (y + y2) * f;
  });
  return a === 0 ? poly[0] : [cx / (3 * a), cy / (3 * a)];
};
// keeps the part of a convex polygon where a·x + b·y <= c (one half-plane per other seed)
const clipHalfPlane = (poly, a, b, c) => {
  const out = [];
  poly.forEach((p, i) => {
    const q = poly[(i + 1) % poly.length];
    const fp = a * p[0] + b * p[1] - c, fq = a * q[0] + b * q[1] - c;
    if (fp <= 0) out.push(p);
    if ((fp < 0 && fq > 0) || (fp > 0 && fq < 0)) {
      const s = fp / (fp - fq);
      out.push([p[0] + s * (q[0] - p[0]), p[1] + s * (q[1] - p[1])]);
    }
  });
  return out;
};
const powerCells = (region, sites, weights) => sites.map((p, i) => sites.reduce((cell, q, j) => (j === i || cell.length < 3 ? cell
  : clipHalfPlane(cell, 2 * (q[0] - p[0]), 2 * (q[1] - p[1]), q[0] ** 2 + q[1] ** 2 - p[0] ** 2 - p[1] ** 2 - weights[j] + weights[i])), region));
// moves seeds to their cell centroids and scales weights by target / current area until the areas match
const voronoiTreemap = (region, shares, rng, iterations = 400) => {
  if (shares.length === 1) return { cells: [region], error: 0 };
  const total = polygonArea(region);
  const xs = region.map((p) => p[0]), ys = region.map((p) => p[1]);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const inside = ([x, y]) => region.every((p, i) => {
    const q = region[(i + 1) % region.length];
    return (q[0] - p[0]) * (y - p[1]) - (q[1] - p[1]) * (x - p[0]) >= 0;
  });
  const sites = shares.map(() => { let p; do { p = [x0 + rng() * (x1 - x0), y0 + rng() * (y1 - y0)]; } while (!inside(p)); return p; });
  const weights = shares.map((s) => (s * total) / Math.PI / 10);
  let best = { cells: null, error: Infinity };
  for (let it = 0; it < iterations && best.error > 0.002; it++) {
    const cells = powerCells(region, sites, weights);
    const areas = cells.map((c) => (c.length < 3 ? 0 : polygonArea(c)));
    const error = areas.reduce((s, a, i) => s + Math.abs(a - shares[i] * total), 0) / total;
    if (error < best.error) best = { cells, error };
    cells.forEach((c, i) => { if (c.length >= 3) sites[i] = polygonCentroid(c); });
    areas.forEach((a, i) => { weights[i] *= Math.min(2, Math.max(0.5, (shares[i] * total) / Math.max(a, 1e-9 * total))); });
    sites.forEach((p, i) => {
      const nearest = Math.min(...sites.map((q, j) => (j === i ? Infinity : (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2)));
      weights[i] = Math.min(weights[i], nearest);
    });
  }
  return best;
};
const mixHex = (c0, c1, f) => "#" + [0, 1, 2].map((k) => {
  const ch = (c) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return Math.round(ch(c0) + (ch(c1) - ch(c0)) * f).toString(16).padStart(2, "0");
}).join("");
const luminance = (c) => {
  const lin = [0, 1, 2].map((k) => { const v = parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16) / 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; });
  return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
};
const contrast = (a, b) => { const [l1, l2] = [luminance(a), luminance(b)].sort((x, y) => y - x); return (l1 + 0.05) / (l2 + 0.05); };
// room for text centred on (x, y) along direction (dx, dy) inside a convex polygon: twice the nearer edge distance
const centredRoom = (poly, [x, y], [dx, dy]) => {
  const hits = [];
  poly.forEach((p, i) => {
    const q = poly[(i + 1) % poly.length];
    const ex = q[0] - p[0], ey = q[1] - p[1];
    const den = dx * ey - dy * ex;
    if (Math.abs(den) < 1e-12) return;
    const s = ((p[0] - x) * ey - (p[1] - y) * ex) / den;
    const u = ((p[0] - x) * dy - (p[1] - y) * dx) / den;
    if (u >= 0 && u <= 1) hits.push(s);
  });
  return hits.length < 2 ? 0 : 2 * Math.max(0, Math.min(Math.max(...hits), -Math.min(...hits)));
};

// Columns: set these to your data's column names
const DISCIPLINE = "Discipline";  // role: group
const PROGRAM = "Program";  // role: item
const GRANT = "Annual grant (thousand EUR)";  // role: value

// Data: replace this block with your own records, one object per row
const data = [
  { [DISCIPLINE]: "Music", [PROGRAM]: "Symphony orchestra", [GRANT]: 1450 },
  { [DISCIPLINE]: "Music", [PROGRAM]: "Opera house", [GRANT]: 1280 },
  { [DISCIPLINE]: "Music", [PROGRAM]: "Music schools", [GRANT]: 420 },
  { [DISCIPLINE]: "Music", [PROGRAM]: "Jazz festival", [GRANT]: 310 },
  { [DISCIPLINE]: "Music", [PROGRAM]: "Community choirs", [GRANT]: 180 },
  { [DISCIPLINE]: "Music", [PROGRAM]: "New music ensemble", [GRANT]: 160 },
  { [DISCIPLINE]: "Theatre", [PROGRAM]: "Municipal theatre", [GRANT]: 1350 },
  { [DISCIPLINE]: "Theatre", [PROGRAM]: "Independent stages", [GRANT]: 380 },
  { [DISCIPLINE]: "Theatre", [PROGRAM]: "Youth theatre", [GRANT]: 240 },
  { [DISCIPLINE]: "Theatre", [PROGRAM]: "Street theatre festival", [GRANT]: 120 },
  { [DISCIPLINE]: "Visual arts", [PROGRAM]: "City art museum", [GRANT]: 980 },
  { [DISCIPLINE]: "Visual arts", [PROGRAM]: "Artist studios", [GRANT]: 260 },
  { [DISCIPLINE]: "Visual arts", [PROGRAM]: "Gallery grants", [GRANT]: 210 },
  { [DISCIPLINE]: "Visual arts", [PROGRAM]: "Public art", [GRANT]: 190 },
  { [DISCIPLINE]: "Visual arts", [PROGRAM]: "Photo biennial", [GRANT]: 140 },
  { [DISCIPLINE]: "Film & media", [PROGRAM]: "Regional film fund", [GRANT]: 640 },
  { [DISCIPLINE]: "Film & media", [PROGRAM]: "Arthouse cinema", [GRANT]: 220 },
  { [DISCIPLINE]: "Film & media", [PROGRAM]: "Media lab", [GRANT]: 170 },
  { [DISCIPLINE]: "Film & media", [PROGRAM]: "Documentary grants", [GRANT]: 150 },
  { [DISCIPLINE]: "Dance", [PROGRAM]: "Ballet company", [GRANT]: 720 },
  { [DISCIPLINE]: "Dance", [PROGRAM]: "Contemporary dance", [GRANT]: 260 },
  { [DISCIPLINE]: "Dance", [PROGRAM]: "Dance education", [GRANT]: 130 },
  { [DISCIPLINE]: "Literature", [PROGRAM]: "Library readings", [GRANT]: 280 },
  { [DISCIPLINE]: "Literature", [PROGRAM]: "Literary festival", [GRANT]: 160 },
  { [DISCIPLINE]: "Literature", [PROGRAM]: "Translation grants", [GRANT]: 90 },
  { [DISCIPLINE]: "Literature", [PROGRAM]: "Poetry prize", [GRANT]: 50 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DISCIPLINE] != null && d[PROGRAM] != null && Number.isFinite(d[GRANT]) && d[GRANT] > 0);
const disciplines = [...new Set(rows.map((d) => d[DISCIPLINE]))];
const total = rows.reduce((s, d) => s + d[GRANT], 0);
const groupTotals = disciplines.map((g) => rows.filter((d) => d[DISCIPLINE] === g).reduce((s, d) => s + d[GRANT], 0));

const chart = echarts.init(document.getElementById("container"));
const width = chart.getWidth();
const height = chart.getHeight();
const title = "City Arts Grants · treemap-voronoi · javascript · echarts · anyplot.ai";
const titleSize = Math.round(22 * Math.min(1, 67 / title.length));
const radius = Math.min(width - 80, height - 190) / 2;
const center = [width / 2, 104 + radius];
const circle = Array.from({ length: CIRCLE_SIDES }, (_, k) => {
  const angle = -Math.PI / 2 + (2 * Math.PI * k) / CIRCLE_SIDES;
  return [center[0] + radius * Math.cos(angle), center[1] + radius * Math.sin(angle)];
});

// Hierarchy top-down: discipline regions inside the circle, then programs inside each region
const rng = makeLcg(LAYOUT_SEED);
const groupLayout = voronoiTreemap(circle, groupTotals.map((v) => v / total), rng);
const measure = document.createElement("canvas").getContext("2d");
const textWidth = (text, font) => { measure.font = font; return measure.measureText(text).width; };
const cellsByGroup = disciplines.map((g, gi) => {
  const items = rows.filter((d) => d[DISCIPLINE] === g);
  const layout = voronoiTreemap(groupLayout.cells[gi], items.map((d) => d[GRANT] / groupTotals[gi]), rng);
  return items.map((d, k) => {
    const f = items.length === 1 ? 0 : -0.3 + (0.75 * k) / (items.length - 1);
    const fill = f < 0 ? mixHex(t.palette[gi], DARK_MIX, -f) : mixHex(t.palette[gi], LIGHT_MIX, f);
    const poly = layout.cells[k];
    const centroid = polygonCentroid(poly);
    const share = `${((100 * d[GRANT]) / total).toFixed(1)} %`;
    const words = d[PROGRAM].split(" ");
    const half = Math.ceil(words.length / 2);
    const wrapped = words.length > 1 ? [words.slice(0, half).join(" "), words.slice(half).join(" ")] : null;
    // label tiers: full size first; the smallest cells step down so that every cell with room carries name and share
    const tiers = [14, 12, 10.5].flatMap((size) => [[d[PROGRAM]], wrapped].filter(Boolean).map((lines) => ({ lines, size })));
    const roomY = centredRoom(poly, centroid, [0, 1]) * 0.85;
    const nameLines = tiers.find(({ lines, size }) => {
      const lineHeight = (18 * size) / 14;
      const halfHeight = (lineHeight * (lines.length + 1)) / 2 + 4;
      const roomX = Math.min(...[-halfHeight, 0, halfHeight].map((dy) => centredRoom(poly, [centroid[0], centroid[1] + dy], [1, 0]))) * 0.9;
      return Math.max(...lines.map((s) => textWidth(s, `bold ${size}px sans-serif`)), textWidth(share, `${size - 1}px sans-serif`)) <= roomX
        && 2 * halfHeight <= roomY;
    });
    return { name: d[PROGRAM], value: d[GRANT], share, poly, centroid, fill, nameLines,
             ink: contrast(fill, t.ink) >= contrast(fill, t.pageBg) ? t.ink : t.pageBg };
  });
});

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: { text: title, left: "center", top: 26, textStyle: { color: t.ink, fontSize: titleSize, fontWeight: 600 },
    subtext: `${GRANT} · total ${total.toLocaleString("en-US")}`, subtextStyle: { color: t.inkSoft, fontSize: 17 }, itemGap: 8 },
  legend: {
    data: disciplines, bottom: 34, icon: "circle", itemWidth: 16, itemHeight: 16, itemGap: 26,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  tooltip: {
    trigger: "item", backgroundColor: t.elevatedBg, borderColor: t.grid, textStyle: { color: t.ink },
    formatter: (p) => `${p.seriesName}<br/><b>${p.name}</b>: ${p.value} · ${cellsByGroup[p.seriesIndex][p.dataIndex].share}<br/>${GRANT}`,
  },
  series: [
    ...disciplines.map((g, gi) => ({
      type: "custom",
      name: g,
      coordinateSystem: "none",
      itemStyle: { color: t.palette[gi] },
      data: cellsByGroup[gi].map((c) => ({ name: c.name, value: c.value })),
      renderItem: (params) => {
        const c = cellsByGroup[gi][params.dataIndex];
        const label = c.nameLines ? [{
          type: "text", x: c.centroid[0], y: c.centroid[1], silent: true,
          style: {
            text: [...c.nameLines.lines.map((s) => `{n|${s}}`), `{p|${c.share}}`].join("\n"),
            align: "center", verticalAlign: "middle", fill: c.ink,
            rich: { n: { fontSize: c.nameLines.size, fontWeight: "bold", lineHeight: (18 * c.nameLines.size) / 14, fill: c.ink },
                    p: { fontSize: c.nameLines.size - 1, lineHeight: (18 * c.nameLines.size) / 14, fill: c.ink } },
          },
        }] : [];
        return { type: "group", children: [
          { type: "polygon", shape: { points: c.poly }, style: { fill: c.fill, stroke: t.pageBg, lineWidth: 1.5, lineJoin: "round" } },
          ...label,
        ] };
      },
    })),
    {
      type: "custom",
      name: "Discipline borders",
      coordinateSystem: "none",
      silent: true,
      tooltip: { show: false },
      data: disciplines.map((g) => ({ name: g, value: 0 })),
      renderItem: (params) => ({
        type: "polygon", shape: { points: groupLayout.cells[params.dataIndex] },
        style: { fill: "none", stroke: t.pageBg, lineWidth: 6, lineJoin: "round" },
      }),
    },
  ],
});
