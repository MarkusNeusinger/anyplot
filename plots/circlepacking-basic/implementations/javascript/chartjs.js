// anyplot.ai
// circlepacking-basic: Circle Packing Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ID = "id"; // role: id
const PARENT = "parent"; // role: parent
const VALUE = "Value ($M)"; // role: value
const LABEL = "label"; // role: label

// Data: investment portfolio composition ($M), flat node list. Replace this
// block with your own records, one object per node. The value is set only on
// leaf holdings; category and root totals are derived bottom-up.
const data = [
  { [ID]: "portfolio", [PARENT]: null, [LABEL]: "Portfolio", [VALUE]: null },
  { [ID]: "equities", [PARENT]: "portfolio", [LABEL]: "Equities", [VALUE]: null },
  { [ID]: "tech-growth", [PARENT]: "equities", [LABEL]: "Tech Growth Fund", [VALUE]: 42 },
  { [ID]: "dividend-aristocrats", [PARENT]: "equities", [LABEL]: "Dividend Aristocrats", [VALUE]: 31 },
  { [ID]: "healthcare-sector", [PARENT]: "equities", [LABEL]: "Healthcare Sector", [VALUE]: 24 },
  { [ID]: "international-index", [PARENT]: "equities", [LABEL]: "International Index", [VALUE]: 20 },
  { [ID]: "emerging-markets", [PARENT]: "equities", [LABEL]: "Emerging Markets", [VALUE]: 18 },
  { [ID]: "small-cap-value", [PARENT]: "equities", [LABEL]: "Small Cap Value", [VALUE]: 15 },
  { [ID]: "fixed-income", [PARENT]: "portfolio", [LABEL]: "Fixed Income", [VALUE]: null },
  { [ID]: "treasury-10y", [PARENT]: "fixed-income", [LABEL]: "Treasury Bonds 10Y", [VALUE]: 35 },
  { [ID]: "corporate-aa", [PARENT]: "fixed-income", [LABEL]: "Corporate Bonds AA", [VALUE]: 27 },
  { [ID]: "municipal-bonds", [PARENT]: "fixed-income", [LABEL]: "Municipal Bonds", [VALUE]: 19 },
  { [ID]: "high-yield", [PARENT]: "fixed-income", [LABEL]: "High Yield Bonds", [VALUE]: 14 },
  { [ID]: "tips", [PARENT]: "fixed-income", [LABEL]: "TIPS", [VALUE]: 10 },
  { [ID]: "real-estate", [PARENT]: "portfolio", [LABEL]: "Real Estate", [VALUE]: null },
  { [ID]: "reit-index", [PARENT]: "real-estate", [LABEL]: "REIT Index", [VALUE]: 26 },
  { [ID]: "commercial-property", [PARENT]: "real-estate", [LABEL]: "Commercial Property Fund", [VALUE]: 21 },
  { [ID]: "residential-reit", [PARENT]: "real-estate", [LABEL]: "Residential REIT", [VALUE]: 16 },
  { [ID]: "industrial-warehouses", [PARENT]: "real-estate", [LABEL]: "Industrial Warehouses", [VALUE]: 12 },
  { [ID]: "commodities", [PARENT]: "portfolio", [LABEL]: "Commodities", [VALUE]: null },
  { [ID]: "gold-etf", [PARENT]: "commodities", [LABEL]: "Gold ETF", [VALUE]: 22 },
  { [ID]: "silver-etf", [PARENT]: "commodities", [LABEL]: "Silver ETF", [VALUE]: 13 },
  { [ID]: "oil-futures", [PARENT]: "commodities", [LABEL]: "Oil Futures Fund", [VALUE]: 11 },
  { [ID]: "agri-commodities", [PARENT]: "commodities", [LABEL]: "Agricultural Commodities", [VALUE]: 9 },
  { [ID]: "alternatives", [PARENT]: "portfolio", [LABEL]: "Alternatives", [VALUE]: null },
  { [ID]: "private-equity", [PARENT]: "alternatives", [LABEL]: "Private Equity", [VALUE]: 17 },
  { [ID]: "hedge-funds", [PARENT]: "alternatives", [LABEL]: "Hedge Funds", [VALUE]: 12 },
  { [ID]: "venture-capital", [PARENT]: "alternatives", [LABEL]: "Venture Capital", [VALUE]: 8 },
];

// Plot: reads only data and the constants above
// Skip palette[4] (#AE3030): it is the semantic anchor for loss/error, and no
// category here carries that meaning.
const CATEGORY_COLORS = t.palette.filter((_, i) => i !== 4);

// Nodes without a value and without valued descendants are left out; a table
// whose root row is missing gets a plain "Portfolio" root over its top rows.
function buildTree(record, seen) {
  const node = { label: record[LABEL], value: record[VALUE] };
  const childRecords = data.filter((d) => d[PARENT] === record[ID] && !seen.has(d[ID]));
  const children = childRecords.map((c) => buildTree(c, new Set([...seen, c[ID]]))).filter(Boolean);
  if (children.length > 0) node.children = children;
  else if (!Number.isFinite(node.value)) return null;
  return node;
}

const ids = new Set(data.map((d) => d[ID]));
const tops = data.filter((d) => d[PARENT] == null || !ids.has(d[PARENT]));
const root =
  tops.length === 1
    ? buildTree(tops[0], new Set([tops[0][ID]]))
    : { label: "Portfolio", children: tops.map((r) => buildTree(r, new Set([r[ID]]))).filter(Boolean) };
root.children.forEach((category, i) => {
  // Beyond the palette's colors, further categories share the muted "rest" grey.
  category.color = CATEGORY_COLORS[i] ?? t.inkSoft;
  (category.children ?? []).forEach((leaf) => {
    leaf.color = category.color;
  });
});

// --- Circle packing layout ---------------------------------------------------
// Leaf circle area (radius²) is proportional to `value`. A container's radius
// comes from packing its children with a front-chain enclosure algorithm —
// each new circle is placed tangent to the two nearest circles already on the
// packed cluster's frontier, closest candidate to the center wins — the same
// idea behind D3's pack layout, reimplemented here without the dependency.
// World units are arbitrary; everything is rescaled to fit the canvas at
// draw time.
const LEAF_SCALE = 4.2;
const LEAF_GAP = 4;
const CATEGORY_GAP = 14;
const GROUP_MARGIN = 10;
const ROOT_MARGIN = 18;

// Both intersections of the two circles centered `gap`-plus-radius away from
// `a` and `b` respectively — the two points a third circle of radius `r` can
// sit at while staying tangent to both.
function tangentCandidates(a, b, r, gap) {
  const ra = a.radius + r + gap;
  const rb = b.radius + r + gap;
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  const d2 = dx * dx + dy * dy;
  const d = Math.sqrt(d2);
  if (d < 1e-9) return [];
  const l = (d2 + ra * ra - rb * rb) / (2 * d);
  const hSq = ra * ra - l * l;
  if (hSq < 0) return [];
  const h = Math.sqrt(hSq);
  const ux = dx / d;
  const uy = dy / d;
  const px = a.x + ux * l;
  const py = a.y + uy * l;
  return [
    { x: px - uy * h, y: py + ux * h },
    { x: px + uy * h, y: py - ux * h },
  ];
}

function overlapsAny(candidate, r, placed, gap) {
  return placed.some((c) => Math.hypot(candidate.x - c.x, candidate.y - c.y) < c.radius + r + gap - 1e-6);
}

// Packs `children` around the origin with no overlaps, largest first. Each
// new circle is tried tangent to every consecutive pair on the current front
// chain; the valid candidate closest to the origin is kept, keeping the
// cluster tight instead of sprawling outward.
function packSiblings(children, gap) {
  const n = children.length;
  if (n === 0) return;
  if (n === 1) {
    children[0].x = 0;
    children[0].y = 0;
    return;
  }
  const order = children.slice().sort((a, b) => b.radius - a.radius);
  order[0].x = 0;
  order[0].y = 0;
  order[1].x = order[0].radius + order[1].radius + gap;
  order[1].y = 0;
  if (n === 2) return;

  const chain = [order[0], order[1]];
  for (let i = 2; i < n; i++) {
    const circle = order[i];
    let best = null;
    let bestDist = Infinity;
    for (let j = 0; j < chain.length; j++) {
      const a = chain[j];
      const b = chain[(j + 1) % chain.length];
      for (const candidate of tangentCandidates(a, b, circle.radius, gap)) {
        if (overlapsAny(candidate, circle.radius, chain, gap)) continue;
        const dist = Math.hypot(candidate.x, candidate.y);
        if (dist < bestDist) {
          bestDist = dist;
          best = { ...candidate, insertAfter: j };
        }
      }
    }
    if (!best) {
      // Degenerate fallback (collinear frontier) — practically unreached for
      // the modest, varied-radius sibling counts used in this chart.
      const cx = chain.reduce((sum, c) => sum + c.x, 0) / chain.length;
      const cy = chain.reduce((sum, c) => sum + c.y, 0) / chain.length;
      best = { x: cx, y: cy, insertAfter: chain.length - 1 };
    }
    circle.x = best.x;
    circle.y = best.y;
    chain.splice(best.insertAfter + 1, 0, circle);
  }
}

// Ritter-style bounding circle: grow a running circle to cover whichever
// packed circle currently sits farthest outside it, a few passes over the
// set. Used to recenter each cluster on its true center rather than the
// arbitrary point the packing started from.
function enclosingCircle(children) {
  let cx = children[0].x;
  let cy = children[0].y;
  let r = children[0].radius;
  const grow = (c) => {
    const d = Math.hypot(c.x - cx, c.y - cy);
    if (d + c.radius > r + 1e-6) {
      const newR = (r + d + c.radius) / 2;
      const k = d > 1e-6 ? (newR - r) / d : 0;
      cx += (c.x - cx) * k;
      cy += (c.y - cy) * k;
      r = newR;
    }
  };
  for (let pass = 0; pass < 4; pass++) children.forEach(grow);
  return { cx, cy, r };
}

function layout(node, depth) {
  if (!node.children) {
    node.radius = Math.sqrt(node.value) * LEAF_SCALE;
    return;
  }
  node.children.forEach((c) => layout(c, depth + 1));
  packSiblings(node.children, depth === 0 ? CATEGORY_GAP : LEAF_GAP);
  const { cx, cy, r } = enclosingCircle(node.children);
  node.children.forEach((c) => {
    c.x -= cx;
    c.y -= cy;
  });
  node.radius = r + (depth === 0 ? ROOT_MARGIN : GROUP_MARGIN);
  node.value = node.children.reduce((sum, c) => sum + c.value, 0);
}

function placeAbsolute(node, originX, originY) {
  node.absX = originX + (node.x || 0);
  node.absY = originY + (node.y || 0);
  if (node.children) node.children.forEach((c) => placeAbsolute(c, node.absX, node.absY));
}

layout(root, 0);
placeAbsolute(root, 0, 0);

// --- Drawing helpers ---------------------------------------------------------
const TEXT_DARK = "#1A1A17";
const TEXT_LIGHT = "#F0EFE8";

function withAlpha(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

function contrastText(hex) {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  const lin = (c) => (c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4));
  const luminance = 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
  // Pick whichever of the two ink colors has the higher contrast ratio.
  return (luminance + 0.05) / 0.0113 > 1.05 / (luminance + 0.05) ? TEXT_DARK : TEXT_LIGHT;
}

// Greedy word wrap at the current ctx font.
function wrapWords(ctx, text, maxWidth) {
  const lines = [];
  let line = "";
  text.split(" ").forEach((w) => {
    const trial = line ? line + " " + w : w;
    if (line && ctx.measureText(trial).width > maxWidth) {
      lines.push(line);
      line = w;
    } else line = trial;
  });
  lines.push(line);
  return lines;
}

// Largest font (16 px down to 11 px) at which the label wraps into at most
// three lines that each fit the circle's chord at their height.
function fitLabel(ctx, text, r) {
  for (let size = 16; size >= 11; size--) {
    ctx.font = `500 ${size}px -apple-system, sans-serif`;
    const lh = size * 1.15;
    const lines = wrapWords(ctx, text, r * 1.7);
    if (lines.length > 3) continue;
    const ok = lines.every((l, i) => {
      const dy = Math.abs((i - (lines.length - 1) / 2) * lh) + lh / 2;
      return dy < r && ctx.measureText(l).width <= 1.8 * Math.sqrt(r * r - dy * dy) * 0.92;
    });
    if (ok) return { lines, lh };
  }
  // Fallback: shrink until the widest word fits inside the circle.
  let size = 12;
  let lines;
  do {
    ctx.font = `500 ${size}px -apple-system, sans-serif`;
    lines = wrapWords(ctx, text, r * 1.5);
    size--;
  } while (size >= 8 && Math.max(...lines.map((l) => ctx.measureText(l).width)) > r * 1.5);
  return { lines, lh: (size + 1) * 1.15 };
}

// Transform from world units (node.absX/absY/radius) to canvas pixels: fit
// the root circle to the smaller chartArea dimension, centered. Shared by
// the manual draw pass and the synthetic hover points so both stay aligned.
function computeTransform(chart) {
  const { chartArea } = chart;
  const cx = (chartArea.left + chartArea.right) / 2;
  const cy = (chartArea.top + chartArea.bottom) / 2;
  const available = Math.min(chartArea.width, chartArea.height) / 2 - 8;
  const scale = available / root.radius;
  return { cx, cy, scale };
}

// Leaf nodes only — the smaller circles whose labels are most likely
// truncated in the static render, so a hover path is worth the most there.
function collectLeaves(node, depth, out) {
  if (depth === 2) out.push(node);
  else if (node.children) node.children.forEach((c) => collectLeaves(c, depth + 1, out));
  return out;
}

// --- Mount --------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart --------------------------------------------------------------
// The bubble type hosts the canvas, title, and layout; the packed circles
// are drawn directly against the resolved `chartArea` in a plugin rather
// than through the dataset — that avoids remapping our already-final pixel
// radii through Chart.js's data-driven x/y scales. The dataset is used only
// below to place invisible hover targets on top of the leaf circles.
const circlePackingPlugin = {
  id: "circlePacking",
  // Once the final chartArea is known, back-map every leaf's pixel center
  // through the live scales; the bubble radius is already in pixels.
  afterUpdate(chart) {
    const { cx, cy, scale } = computeTransform(chart);
    const ds = chart.data.datasets[0];
    const points = collectLeaves(root, 0, []).map((leaf) => ({
      x: chart.scales.x.getValueForPixel(cx + leaf.absX * scale),
      y: chart.scales.y.getValueForPixel(cy + leaf.absY * scale),
      r: leaf.radius * scale,
      color: leaf.color,
      label: leaf.label,
      value: leaf.value,
    }));
    const stale = ds.data.length !== points.length || ds.data.some((p, i) => Math.abs(p.r - points[i].r) > 0.01);
    if (!stale) return;
    ds.data = points;
    ds.backgroundColor = points.map((p) => p.color);
    ds.hoverBackgroundColor = ds.backgroundColor;
    chart.update("none");
  },
  // Containers sit under the leaf bubbles Chart.js draws from the dataset.
  beforeDatasetsDraw(chart) {
    const { ctx } = chart;
    const { cx, cy, scale } = computeTransform(chart);
    ctx.save();
    const drawContainer = (node, depth) => {
      if (depth > 1) return;
      ctx.beginPath();
      ctx.arc(cx + node.absX * scale, cy + node.absY * scale, node.radius * scale, 0, Math.PI * 2);
      if (depth === 0) {
        ctx.setLineDash([4, 4]);
        ctx.lineWidth = 1.5;
        ctx.strokeStyle = t.inkSoft;
        ctx.stroke();
        ctx.setLineDash([]);
      } else {
        ctx.fillStyle = withAlpha(node.color, 0.12);
        ctx.fill();
        ctx.lineWidth = 2;
        ctx.strokeStyle = node.color;
        ctx.stroke();
      }
      (node.children ?? []).forEach((c) => drawContainer(c, depth + 1));
    };
    drawContainer(root, 0);
    ctx.restore();
  },
  // Labels go on top of the bubbles.
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    const { cx, cy, scale } = computeTransform(chart);
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    const labelNode = (node, depth) => {
      const x = cx + node.absX * scale;
      const y = cy + node.absY * scale;
      const r = node.radius * scale;
      if (depth === 0) {
        ctx.font = "500 14px -apple-system, sans-serif";
        ctx.fillStyle = t.inkSoft;
        ctx.fillText(`Total ${node.label}`, x, y - r + 16);
      } else if (depth === 1 && r > 46) {
        // Sits in the GROUP_MARGIN ring around the packed leaves, clear of them.
        ctx.font = "600 15px -apple-system, sans-serif";
        ctx.fillStyle = t.ink;
        ctx.fillText(node.label, x, y - r + 15);
      } else if (depth === 2) {
        const fit = fitLabel(ctx, node.label, r);
        if (fit) {
          ctx.fillStyle = contrastText(node.color);
          fit.lines.forEach((l, i) => ctx.fillText(l, x, y + (i - (fit.lines.length - 1) / 2) * fit.lh));
        }
      }
      (node.children ?? []).forEach((c) => labelNode(c, depth + 1));
    };
    labelNode(root, 0);
    ctx.restore();
  },
};

// The leaves are the bubble dataset: Chart.js draws and hovers them. `data`
// stays empty for the first layout; once the chartArea is known, every leaf's
// pixel center is back-mapped through the live scale (getValueForPixel) and
// the radius is already in pixels, then the chart redraws.
const chart = new Chart(canvas, {
  type: "bubble",
  data: { datasets: [{ data: [], borderColor: t.pageBg, borderWidth: 1.5, hoverBorderWidth: 1.5, hoverRadius: 0 }] },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 24 },
    interaction: { mode: "nearest", intersect: true },
    scales: {
      x: { display: false, min: -1, max: 1 },
      y: { display: false, min: -1, max: 1 },
    },
    plugins: {
      legend: { display: false },
      tooltip: {
        enabled: true,
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.ink,
        borderColor: t.grid,
        borderWidth: 1,
        callbacks: {
          title: (items) => items[0]?.raw?.label ?? "",
          label: (item) => `${VALUE}: ${item.raw.value}`,
        },
      },
      title: {
        display: true,
        text: "Investment Portfolio Composition · circlepacking-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 16, weight: "500" },
        padding: { bottom: 16 },
      },
    },
  },
  plugins: [circlePackingPlugin],
});
