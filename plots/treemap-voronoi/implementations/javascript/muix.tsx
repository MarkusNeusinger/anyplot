// anyplot.ai
// treemap-voronoi: Voronoi Treemap with Area-Proportional Cells
// Library: muix 9.18.1 | JavaScript 22.24.0
// Quality: 83/100 | Created: 2026-12-24
//# anyplot-orientation: square
import * as React from "react";
import { ChartsContainer } from "@mui/x-charts/ChartsContainer";
import { useXScale, useYScale } from "@mui/x-charts/hooks";

const t = window.ANYPLOT_TOKENS;

// Constants
const LAYOUT_SEED = 20261224;
const CIRCLE_SIDES = 160;
const MAX_ITER = 800;
const TARGET_ERROR = 0.002;
const LABEL_FONT = 14;

// Pure geometry: polygons are arrays of [x, y], counter-clockwise
const polyArea = (P) =>
  Math.abs(P.reduce((s, p, i) => s + p[0] * P[(i + 1) % P.length][1] - P[(i + 1) % P.length][0] * p[1], 0)) / 2;

const polyCentroid = (P) => {
  let a = 0, cx = 0, cy = 0;
  P.forEach((p, i) => {
    const q = P[(i + 1) % P.length];
    const k = p[0] * q[1] - q[0] * p[1];
    a += k;
    cx += (p[0] + q[0]) * k;
    cy += (p[1] + q[1]) * k;
  });
  return [cx / (3 * a), cy / (3 * a)];
};

// Keeps the part of polygon P where a·x + b·y <= c (one half-plane cut)
const clipHalfPlane = (P, a, b, c) => {
  const out = [];
  P.forEach((p, i) => {
    const q = P[(i + 1) % P.length];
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

// Power diagram: each weighted site's cell is the region cut by one half-plane per other site
const powerCells = (region, sites) =>
  sites.map((s, i) =>
    sites.reduce(
      (cell, o, j) =>
        j === i || cell.length < 3
          ? cell
          : clipHalfPlane(cell, 2 * (o.x - s.x), 2 * (o.y - s.y), o.x * o.x + o.y * o.y - s.x * s.x - s.y * s.y - o.w + s.w),
      region,
    ),
  );

const makeLcg = (seed) => () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;

// Iterative weighted Voronoi: sites move to their cell's centroid (Lloyd) and weights grow or
// shrink with the area gap, until the cells' absolute area errors sum to TARGET_ERROR of the region
const voronoiLayout = (region, shares, rand) => {
  const total = polyArea(region);
  const targets = shares.map((s) => s * total);
  const xs = region.map((p) => p[0]);
  const ys = region.map((p) => p[1]);
  const inside = (x, y) =>
    region.every((p, i) => {
      const q = region[(i + 1) % region.length];
      return (q[0] - p[0]) * (y - p[1]) - (q[1] - p[1]) * (x - p[0]) >= 0;
    });
  const sites = shares.map(() => {
    let x, y;
    do {
      x = Math.min(...xs) + rand() * (Math.max(...xs) - Math.min(...xs));
      y = Math.min(...ys) + rand() * (Math.max(...ys) - Math.min(...ys));
    } while (!inside(x, y));
    return { x, y, w: 0 };
  });
  let best = { error: Infinity, cells: [] };
  for (let it = 0; it < MAX_ITER && best.error > TARGET_ERROR; it++) {
    const cells = powerCells(region, sites);
    const areas = cells.map((c) => (c.length < 3 ? 0 : polyArea(c)));
    const error = areas.reduce((s, a, i) => s + Math.abs(a - targets[i]), 0) / total;
    if (error < best.error) best = { error, cells };
    sites.forEach((s, i) => {
      if (cells[i].length >= 3) [s.x, s.y] = polyCentroid(cells[i]);
      s.w += (targets[i] - areas[i]) / Math.PI;
    });
    // No weight may exceed another by the squared site distance, or the lighter cell vanishes
    sites.forEach((s, i) =>
      sites.forEach((o, j) => {
        const d2 = (s.x - o.x) ** 2 + (s.y - o.y) ** 2;
        if (j !== i && s.w - o.w > 0.8 * d2) s.w = o.w + 0.8 * d2;
      }),
    );
  }
  return best;
};

// Blend a hex colour toward white (f > 0) or black (f < 0): shades of one hue
const shade = (hex, f) =>
  "#" +
  [0, 1, 2]
    .map((k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16))
    .map((c) => Math.round(f > 0 ? c + (255 - c) * f : c * (1 + f)).toString(16).padStart(2, "0"))
    .join("");

const luminance = (hex) =>
  [0, 1, 2]
    .map((k) => parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255)
    .map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4))
    .reduce((s, c, k) => s + c * [0.2126, 0.7152, 0.0722][k], 0);

const contrast = (a, b) => {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};

// Width of a convex polygon along the horizontal line y (or vertical line x when vertical)
const chord = (P, v, vertical) => {
  const [u, w] = vertical ? [1, 0] : [0, 1];
  const hits = [];
  P.forEach((p, i) => {
    const q = P[(i + 1) % P.length];
    if ((p[w] - v) * (q[w] - v) <= 0 && p[w] !== q[w]) hits.push(p[u] + ((v - p[w]) / (q[w] - p[w])) * (q[u] - p[u]));
  });
  return hits.length < 2 ? 0 : Math.max(...hits) - Math.min(...hits);
};

// Columns: set these to your data's column names
const GROUP = "Cost group"; // role: group
const ITEM = "Cost item"; // role: item
const VALUE = "Cost (thousand EUR)"; // role: value

// Data: replace this block with your own records, one object per row
// Invented cost plan for building a detached two-storey family house
const data = [
  { [GROUP]: "Shell & structure", [ITEM]: "Masonry walls", [VALUE]: 58 },
  { [GROUP]: "Shell & structure", [ITEM]: "Windows & doors", [VALUE]: 41 },
  { [GROUP]: "Shell & structure", [ITEM]: "Concrete floors", [VALUE]: 34 },
  { [GROUP]: "Shell & structure", [ITEM]: "Stairs", [VALUE]: 9 },
  { [GROUP]: "Interior finishes", [ITEM]: "Kitchen", [VALUE]: 26 },
  { [GROUP]: "Interior finishes", [ITEM]: "Drywall & plaster", [VALUE]: 23 },
  { [GROUP]: "Interior finishes", [ITEM]: "Flooring", [VALUE]: 19 },
  { [GROUP]: "Interior finishes", [ITEM]: "Tiling", [VALUE]: 14 },
  { [GROUP]: "Interior finishes", [ITEM]: "Painting", [VALUE]: 9 },
  { [GROUP]: "Interior finishes", [ITEM]: "Interior doors", [VALUE]: 8 },
  { [GROUP]: "Building services", [ITEM]: "Heat pump", [VALUE]: 29 },
  { [GROUP]: "Building services", [ITEM]: "Electrical", [VALUE]: 24 },
  { [GROUP]: "Building services", [ITEM]: "Plumbing", [VALUE]: 21 },
  { [GROUP]: "Building services", [ITEM]: "Solar PV", [VALUE]: 15 },
  { [GROUP]: "Building services", [ITEM]: "Ventilation", [VALUE]: 13 },
  { [GROUP]: "Site & foundation", [ITEM]: "Foundation slab", [VALUE]: 32 },
  { [GROUP]: "Site & foundation", [ITEM]: "Excavation", [VALUE]: 14 },
  { [GROUP]: "Site & foundation", [ITEM]: "Utility hookups", [VALUE]: 11 },
  { [GROUP]: "Site & foundation", [ITEM]: "Drainage", [VALUE]: 8 },
  { [GROUP]: "Roof", [ITEM]: "Roof framing", [VALUE]: 22 },
  { [GROUP]: "Roof", [ITEM]: "Roof tiles", [VALUE]: 18 },
  { [GROUP]: "Roof", [ITEM]: "Insulation", [VALUE]: 12 },
  { [GROUP]: "Roof", [ITEM]: "Gutters", [VALUE]: 5 },
  { [GROUP]: "Planning & fees", [ITEM]: "Architect", [VALUE]: 38 },
  { [GROUP]: "Planning & fees", [ITEM]: "Permits", [VALUE]: 7 },
  { [GROUP]: "Planning & fees", [ITEM]: "Surveying", [VALUE]: 4 },
  { [GROUP]: "Exterior works", [ITEM]: "Façade render", [VALUE]: 17 },
  { [GROUP]: "Exterior works", [ITEM]: "Carport", [VALUE]: 16 },
  { [GROUP]: "Exterior works", [ITEM]: "Driveway", [VALUE]: 11 },
  { [GROUP]: "Exterior works", [ITEM]: "Landscaping", [VALUE]: 9 },
];

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[VALUE] != null && d[VALUE] > 0 && d[GROUP] != null);
const total = rows.reduce((s, d) => s + d[VALUE], 0);
const groups = [...new Set(rows.map((d) => d[GROUP]))].map((name, gi) => {
  const items = rows.filter((d) => d[GROUP] === name);
  return { name, color: t.palette[gi], items, sum: items.reduce((s, d) => s + d[VALUE], 0) };
});

// Top-down hierarchy: group regions inside the circle, then item cells inside each region
const rand = makeLcg(LAYOUT_SEED);
const circle = Array.from({ length: CIRCLE_SIDES }, (_, k) => [
  Math.cos((2 * Math.PI * k) / CIRCLE_SIDES),
  Math.sin((2 * Math.PI * k) / CIRCLE_SIDES),
]);
const groupLayout = voronoiLayout(circle, groups.map((g) => g.sum / total), rand);
const cells = groups.flatMap((g, gi) => {
  const region = groupLayout.cells[gi];
  const itemLayout = voronoiLayout(region, g.items.map((d) => d[VALUE] / g.sum), rand);
  const ranks = g.items.map((d) => g.items.filter((o) => o[VALUE] > d[VALUE]).length);
  return g.items.map((d, k) => {
    const fill = shade(g.color, g.items.length > 1 ? -0.22 + (0.6 * ranks[k]) / (g.items.length - 1) : 0);
    return {
      group: g.name,
      item: d[ITEM] ?? "",
      value: d[VALUE],
      polygon: itemLayout.cells[k],
      fill,
      ink: contrast(fill, t.ink) > contrast(fill, t.pageBg) ? t.ink : t.pageBg,
    };
  });
});

const toPath = (P, x, y) => "M" + P.map((p) => `${x(p[0])},${y(p[1])}`).join("L") + "Z";
const pct = (v) => `${((100 * v) / total).toFixed(1)}%`;

function VoronoiCells() {
  const x = useXScale();
  const y = useYScale();
  const pxPerUnit = x(1) - x(0);
  return (
    <g>
      {cells.map((c) => (
        <path key={`${c.group}-${c.item}`} d={toPath(c.polygon, x, y)} fill={c.fill} stroke={t.pageBg} strokeWidth={1.5}>
          <title>{`${c.group} · ${c.item}: ${c.value} (${pct(c.value)})`}</title>
        </path>
      ))}
      {groupLayout.cells.map((P, gi) => (
        <path key={groups[gi].name} d={toPath(P, x, y)} fill="none" stroke={t.pageBg} strokeWidth={6} strokeLinejoin="round" />
      ))}
      {cells.map((c) => {
        const [cx, cy] = polyCentroid(c.polygon);
        const labelW = Math.max(c.item.length * 0.56, 5) * LABEL_FONT + 12;
        const fits = chord(c.polygon, cy, false) * pxPerUnit > labelW && chord(c.polygon, cx, true) * pxPerUnit > 2.9 * LABEL_FONT;
        return fits ? (
          <text key={`label-${c.group}-${c.item}`} x={x(cx)} y={y(cy)} textAnchor="middle" fill={c.ink} fontSize={LABEL_FONT}>
            <tspan x={x(cx)} dy="-0.2em" fontWeight={600}>{c.item}</tspan>
            <tspan x={x(cx)} dy="1.25em">{pct(c.value)}</tspan>
          </text>
        ) : null;
      })}
    </g>
  );
}

// Legend ranks the groups by share, so it reads as the cost breakdown; colours stay tied to data order
function Legend() {
  return (
    <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "center", gap: "8px 26px", padding: "0 40px" }}>
      {[...groups].sort((a, b) => b.sum - a.sum).map((g) => (
        <div key={g.name} style={{ display: "flex", alignItems: "center", gap: "8px", fontSize: "16px", color: t.inkSoft }}>
          <span style={{ display: "inline-flex", borderRadius: "3px", overflow: "hidden" }}>
            {[-0.22, 0.08, 0.38].map((f) => (
              <span key={f} style={{ width: "9px", height: "16px", backgroundColor: shade(g.color, f) }} />
            ))}
          </span>
          <span style={{ color: t.ink, fontWeight: 600 }}>{g.name}</span>
          <span>{`${pct(g.sum)}`}</span>
        </div>
      ))}
    </div>
  );
}

const TITLE = "House Build Costs · treemap-voronoi · javascript · muix · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / TITLE.length));
const SUBTITLE = `Cell area ∝ ${VALUE} · total ${total.toLocaleString("en-US")} across ${rows.length} items in ${groups.length} groups`;
const HEADER_H = 78;
const LEGEND_H = 84;

export default function Chart() {
  const { width, height } = window.ANYPLOT_SIZE;
  const side = Math.min(width, height - HEADER_H - LEGEND_H);
  return (
    <div style={{ width, height, display: "flex", flexDirection: "column", alignItems: "center" }}>
      <div style={{ height: HEADER_H, textAlign: "center", paddingTop: "14px" }}>
        <div style={{ fontSize: `${titleFontSize}px`, fontWeight: 500, color: t.ink }}>{TITLE}</div>
        <div style={{ fontSize: "15px", color: t.inkSoft, marginTop: "6px" }}>{SUBTITLE}</div>
      </div>
      <ChartsContainer
        width={side}
        height={side}
        series={[]}
        margin={12}
        xAxis={[{ id: "x", scaleType: "linear", min: -1, max: 1, position: "none" }]}
        yAxis={[{ id: "y", scaleType: "linear", min: -1, max: 1, position: "none" }]}
        skipAnimation
      >
        <VoronoiCells />
      </ChartsContainer>
      <div style={{ height: LEGEND_H, display: "flex", alignItems: "center" }}>
        <Legend />
      </div>
    </div>
  );
}
