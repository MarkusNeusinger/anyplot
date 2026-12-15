// anyplot.ai
// circlepacking-basic: Circle Packing Chart
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-02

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
  return luminance > 0.45 ? TEXT_DARK : TEXT_LIGHT;
}

function fitText(ctx, text, maxWidth) {
  if (ctx.measureText(text).width <= maxWidth) return text;
  let truncated = text;
  while (truncated.length > 1 && ctx.measureText(truncated + "…").width > maxWidth) {
    truncated = truncated.slice(0, -1);
  }
  return truncated + "…";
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
  afterDraw(chart) {
    const { ctx } = chart;
    const { cx, cy, scale } = computeTransform(chart);

    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";

    const drawNode = (node, depth) => {
      const x = cx + node.absX * scale;
      const y = cy + node.absY * scale;
      const r = node.radius * scale;

      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2);
      if (depth === 0) {
        ctx.setLineDash([4, 4]);
        ctx.lineWidth = 1.5;
        ctx.strokeStyle = t.inkSoft;
        ctx.stroke();
        ctx.setLineDash([]);
      } else if (depth === 1) {
        ctx.fillStyle = withAlpha(node.color, 0.12);
        ctx.fill();
        ctx.lineWidth = 2;
        ctx.strokeStyle = node.color;
        ctx.stroke();
      } else {
        ctx.fillStyle = node.color;
        ctx.fill();
        ctx.lineWidth = 1.5;
        ctx.strokeStyle = t.pageBg;
        ctx.stroke();
      }

      if (node.children) node.children.forEach((c) => drawNode(c, depth + 1));
    };
    drawNode(root, 0);

    // Labels drawn after every circle so text always sits on top.
    const labelNode = (node, depth) => {
      const x = cx + node.absX * scale;
      const y = cy + node.absY * scale;
      const r = node.radius * scale;

      if (depth === 0) {
        ctx.font = "500 13px -apple-system, sans-serif";
        ctx.fillStyle = t.inkSoft;
        ctx.fillText(`Total ${node.label}`, x, y - r + 16);
      } else if (depth === 1 && r > 46) {
        // Sits inside the GROUP_MARGIN ring around the packed leaves, which
        // by construction no leaf circle reaches — guaranteed clear of the
        // leaf labels drawn beneath it, regardless of how they're arranged.
        ctx.font = "600 14px -apple-system, sans-serif";
        ctx.fillStyle = t.ink;
        ctx.fillText(fitText(ctx, node.label, r * 1.3), x, y - r + 15);
      } else if (depth === 2 && r > 24) {
        // Shrink the font toward a legible floor before truncating, so
        // longer holding names survive whole more often than a fixed
        // radius-only font size would allow.
        const maxWidth = r * 1.8;
        let fontSize = Math.min(15, Math.max(11, Math.round(r * 0.42)));
        ctx.font = `500 ${fontSize}px -apple-system, sans-serif`;
        while (fontSize > 9 && ctx.measureText(node.label).width > maxWidth) {
          fontSize -= 1;
          ctx.font = `500 ${fontSize}px -apple-system, sans-serif`;
        }
        ctx.fillStyle = contrastText(node.color);
        ctx.fillText(fitText(ctx, node.label, maxWidth), x, y);
      }

      if (node.children) node.children.forEach((c) => labelNode(c, depth + 1));
    };
    labelNode(root, 0);

    ctx.restore();
  },
};

// Leaf circles are hand-drawn pixels with no data points of their own, so
// hovering them natively needs an invisible bubble dataset placed exactly on
// top. `data`/`min`/`max` stay empty/[-1,1] for the first render; once the
// chart has laid out once we know the real chartArea and back-map every
// leaf's already-drawn pixel center through the live scale (getValueForPixel)
// so the two coordinate systems line up exactly, then redraw.
const chart = new Chart(canvas, {
  type: "bubble",
  data: { datasets: [{ data: [], backgroundColor: "transparent", hoverBackgroundColor: "transparent", borderWidth: 0, hoverBorderWidth: 0 }] },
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

const { cx, cy, scale } = computeTransform(chart);
const leafHoverPoints = collectLeaves(root, 0, []).map((leaf) => ({
  x: chart.scales.x.getValueForPixel(cx + leaf.absX * scale),
  y: chart.scales.y.getValueForPixel(cy + leaf.absY * scale),
  r: leaf.radius * scale,
  label: leaf.label,
  value: leaf.value,
}));
chart.data.datasets[0].data = leafHoverPoints;
chart.update("none");
