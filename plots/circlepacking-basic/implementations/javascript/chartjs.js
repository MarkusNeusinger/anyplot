// anyplot.ai
// circlepacking-basic: Circle Packing Chart
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-02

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
const LEAF_GAP = 3;
const CATEGORY_GAP = 8;
const GROUP_MARGIN = 8;
const ROOT_PADDING = 0.03; // root radius = enclosing radius of the groups + 3 %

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
    // Every pair of already placed circles is tried, not only neighbours on
    // the front, so holes inside the cluster get filled.
    for (let j = 0; j < chain.length; j++) {
      for (let k = j + 1; k < chain.length; k++) {
        const a = chain[j];
        const b = chain[k];
        for (const candidate of tangentCandidates(a, b, circle.radius, gap)) {
          if (overlapsAny(candidate, circle.radius, chain, gap)) continue;
          // Score by the radius of the circle enclosing the cluster with this
          // placement (ties go to the spot nearest the origin), so the
          // packing stays compact around its own center.
          const enclosing = enclosingCircle([...chain, { ...candidate, radius: circle.radius }], 60).r;
          const dist = enclosing + 1e-3 * Math.hypot(candidate.x, candidate.y);
          if (dist < bestDist) {
            bestDist = dist;
            best = { ...candidate, insertAfter: chain.length - 1 };
          }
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
function enclosingCircle(children, iterations = 1500) {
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
  // Refinement (Badoiu-Clarkson): step the center toward the farthest point of
  // the set with a shrinking step, which converges on the minimal enclosing
  // circle and so lets the root ring hug the groups.
  for (let i = 1; i <= iterations; i++) {
    let far = null;
    let farExtent = -Infinity;
    for (const c of children) {
      const d = Math.hypot(c.x - cx, c.y - cy);
      if (d + c.radius > farExtent) {
        farExtent = d + c.radius;
        far = c;
      }
    }
    const d = Math.hypot(far.x - cx, far.y - cy) || 1e-9;
    const px = far.x + ((far.x - cx) / d) * far.radius;
    const py = far.y + ((far.y - cy) / d) * far.radius;
    cx += (px - cx) / (i + 1);
    cy += (py - cy) / (i + 1);
  }
  r = Math.max(...children.map((c) => Math.hypot(c.x - cx, c.y - cy) + c.radius));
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
  node.radius = depth === 0 ? r * (1 + ROOT_PADDING) : r + GROUP_MARGIN;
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

function luminanceOf(hex) {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);
  const lin = (c) => (c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4));
  return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b);
}

// Whichever of the two inks has the higher WCAG contrast against the fill.
function contrastText(hex) {
  const l = luminanceOf(hex);
  const contrast = (ink) => (Math.max(l, luminanceOf(ink)) + 0.05) / (Math.min(l, luminanceOf(ink)) + 0.05);
  return contrast(TEXT_DARK) >= contrast(TEXT_LIGHT) ? TEXT_DARK : TEXT_LIGHT;
}

// Splits a name over at most two lines at the word break that balances the
// widths; returns null when no split fits inside the circle at this font.
function fitLabelLines(ctx, text, r) {
  const words = text.split(" ");
  const options = [[text]];
  for (let k = 1; k < words.length; k++) options.push([words.slice(0, k).join(" "), words.slice(k).join(" ")]);
  const lineHeight = 17;
  const fits = options.filter((lines) =>
    lines.every((line, i) => {
      const dy = (i - (lines.length - 1) / 2) * lineHeight;
      const reach = Math.sqrt(Math.max(0, r * r - (Math.abs(dy) + lineHeight / 2) ** 2));
      return ctx.measureText(line).width <= 2 * reach * 0.92;
    })
  );
  if (fits.length === 0) return null;
  const widest = (lines) => Math.max(...lines.map((line) => ctx.measureText(line).width));
  return fits.sort((a, b) => a.length - b.length || widest(a) - widest(b))[0];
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
// The leaf circles are the points of one bubble dataset (x, y, r in the
// chart's own scales, per-point color), so Chart.js draws and hovers them. A
// small plugin adds what a bubble chart lacks: the root ring and category
// discs under the leaves, and the labels above them.
const circlePackingPlugin = {
  id: "circlePacking",
  // The root ring and the category discs sit under the leaf bubbles, which the
  // dataset draws between this hook and afterDatasetsDraw.
  beforeDatasetsDraw(chart) {
    const { ctx } = chart;
    const { cx, cy, scale } = computeTransform(chart);

    ctx.save();
    const drawNode = (node, depth) => {
      if (depth > 1) return;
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
      } else {
        ctx.fillStyle = withAlpha(node.color, 0.12);
        ctx.fill();
        ctx.lineWidth = 2;
        ctx.strokeStyle = node.color;
        ctx.stroke();
      }

      if (node.children) node.children.forEach((c) => drawNode(c, depth + 1));
    };
    drawNode(root, 0);
    ctx.restore();
  },
  // Labels go on top of the leaf bubbles.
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
        // The ring hugs the groups, so its caption sits in the free top-left
        // corner of the chart area instead of inside the ring.
        ctx.font = "500 14px -apple-system, sans-serif";
        ctx.fillStyle = t.inkSoft;
        ctx.textAlign = "left";
        ctx.fillText(`Total ${node.label}`, chart.chartArea.left + 4, chart.chartArea.top + 10);
        ctx.textAlign = "center";
      } else if (depth === 1 && r > 46) {
        // Sits inside the GROUP_MARGIN ring around the packed leaves, which
        // by construction no leaf circle reaches — guaranteed clear of the
        // leaf labels drawn beneath it, regardless of how they're arranged.
        ctx.font = "600 14px -apple-system, sans-serif";
        ctx.fillStyle = t.ink;
        ctx.fillText(fitText(ctx, node.label, r * 1.3), x, y - r + 15);
      } else if (depth === 2) {
        // Names are never cut: one line, else two lines, at 14 px or larger.
        // A circle too small for its full name at 14 px stays unlabeled (the
        // hover tooltip still names it).
        ctx.fillStyle = contrastText(node.color);
        for (const fontSize of [16, 15, 14]) {
          ctx.font = `500 ${fontSize}px -apple-system, sans-serif`;
          const lines = fitLabelLines(ctx, node.label, r);
          if (!lines) continue;
          lines.forEach((line, i) => ctx.fillText(line, x, y + (i - (lines.length - 1) / 2) * 17));
          break;
        }
      }

      if (node.children) node.children.forEach((c) => labelNode(c, depth + 1));
    };
    labelNode(root, 0);

    ctx.restore();
  },
};

// `data` stays empty for the first render; once the chart has laid out we know
// the real chartArea, so each leaf's pixel center is back-mapped through the
// live scale (getValueForPixel) into bubble x/y and the chart redraws.
const chart = new Chart(canvas, {
  type: "bubble",
  data: { datasets: [{ data: [], borderColor: t.pageBg, borderWidth: 1.5, hoverBorderColor: t.pageBg, hoverBorderWidth: 1.5, hoverRadius: 0 }] },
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
const leaves = collectLeaves(root, 0, []);
const leafPoints = leaves.map((leaf) => ({
  x: chart.scales.x.getValueForPixel(cx + leaf.absX * scale),
  y: chart.scales.y.getValueForPixel(cy + leaf.absY * scale),
  r: leaf.radius * scale,
  label: leaf.label,
  value: leaf.value,
}));
const leafColors = leaves.map((leaf) => leaf.color);
chart.data.datasets[0].data = leafPoints;
chart.data.datasets[0].backgroundColor = leafColors;
chart.data.datasets[0].hoverBackgroundColor = leafColors;
chart.update("none");
