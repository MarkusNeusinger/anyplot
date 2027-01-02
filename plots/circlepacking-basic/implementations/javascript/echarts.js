// anyplot.ai
// circlepacking-basic: Circle Packing Chart
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ID = "id"; // role: id
const PARENT = "parent"; // role: parent
const VALUE = "value"; // role: value
const LABEL = "label"; // role: label

// Data: R&D budget hierarchy (root -> division -> team), $ millions
const data = [
  { [ID]: "root", [PARENT]: null, [VALUE]: null, [LABEL]: "R&D Portfolio" },
  { [ID]: "cloud", [PARENT]: "root", [VALUE]: null, [LABEL]: "Cloud Platform" },
  { [ID]: "ai", [PARENT]: "root", [VALUE]: null, [LABEL]: "AI Research" },
  { [ID]: "hardware", [PARENT]: "root", [VALUE]: null, [LABEL]: "Hardware Engineering" },
  { [ID]: "mobile", [PARENT]: "root", [VALUE]: null, [LABEL]: "Mobile Apps" },

  { [ID]: "cloud-compute", [PARENT]: "cloud", [VALUE]: 18, [LABEL]: "Compute Infra" },
  { [ID]: "cloud-storage", [PARENT]: "cloud", [VALUE]: 12, [LABEL]: "Storage Systems" },
  { [ID]: "cloud-network", [PARENT]: "cloud", [VALUE]: 9, [LABEL]: "Networking" },
  { [ID]: "cloud-k8s", [PARENT]: "cloud", [VALUE]: 15, [LABEL]: "Kubernetes Platform" },
  { [ID]: "cloud-db", [PARENT]: "cloud", [VALUE]: 11, [LABEL]: "Database Services" },
  { [ID]: "cloud-devops", [PARENT]: "cloud", [VALUE]: 7, [LABEL]: "DevOps Tooling" },

  { [ID]: "ai-llm", [PARENT]: "ai", [VALUE]: 26, [LABEL]: "Large Language Models" },
  { [ID]: "ai-vision", [PARENT]: "ai", [VALUE]: 14, [LABEL]: "Computer Vision" },
  { [ID]: "ai-rl", [PARENT]: "ai", [VALUE]: 8, [LABEL]: "Reinforcement Learning" },
  { [ID]: "ai-mlops", [PARENT]: "ai", [VALUE]: 10, [LABEL]: "MLOps" },
  { [ID]: "ai-labeling", [PARENT]: "ai", [VALUE]: 6, [LABEL]: "Data Labeling" },
  { [ID]: "ai-safety", [PARENT]: "ai", [VALUE]: 9, [LABEL]: "AI Safety" },

  { [ID]: "hw-chip", [PARENT]: "hardware", [VALUE]: 22, [LABEL]: "Chip Design" },
  { [ID]: "hw-sensors", [PARENT]: "hardware", [VALUE]: 10, [LABEL]: "Sensors" },
  { [ID]: "hw-power", [PARENT]: "hardware", [VALUE]: 7, [LABEL]: "Power Systems" },
  { [ID]: "hw-thermal", [PARENT]: "hardware", [VALUE]: 6, [LABEL]: "Thermal Engineering" },
  { [ID]: "hw-proto", [PARENT]: "hardware", [VALUE]: 9, [LABEL]: "Prototyping Lab" },
  { [ID]: "hw-qa", [PARENT]: "hardware", [VALUE]: 5, [LABEL]: "Quality Testing" },

  { [ID]: "mob-ios", [PARENT]: "mobile", [VALUE]: 13, [LABEL]: "iOS Development" },
  { [ID]: "mob-android", [PARENT]: "mobile", [VALUE]: 13, [LABEL]: "Android Development" },
  { [ID]: "mob-sdk", [PARENT]: "mobile", [VALUE]: 8, [LABEL]: "Cross-platform SDK" },
  { [ID]: "mob-analytics", [PARENT]: "mobile", [VALUE]: 5, [LABEL]: "App Analytics" },
  { [ID]: "mob-ux", [PARENT]: "mobile", [VALUE]: 6, [LABEL]: "UX Research" },
  { [ID]: "mob-push", [PARENT]: "mobile", [VALUE]: 4, [LABEL]: "Push Notifications" },
];

// Plot: build the tree from the rows
const byId = {};
data.forEach((d) => {
  byId[d[ID]] = { id: d[ID], value: d[VALUE], label: String(d[LABEL] ?? d[ID]), parent: d[PARENT], children: [] };
});
// A row whose parent is absent is left out, like a row without a value.
data.forEach((d) => {
  if (d[PARENT] != null && byId[d[PARENT]]) byId[d[PARENT]].children.push(byId[d[ID]]);
});
const root = data.map((d) => byId[d[ID]]).find((n) => !byId[n.parent]);

// --- Circle packing: deterministic spiral seed + iterative repulsion -------
// (per spec notes: "pack circles efficiently using force simulation";
// no d3/library layout is used — this is a from-scratch physical relaxation)
const GOLDEN_ANGLE = Math.PI * (3 - Math.sqrt(5));
const PADDING = 0.15;
const ITERATIONS = 400;

const packCircles = (nodes) => {
  const n = nodes.length;
  if (n === 0) return 0;
  if (n === 1) {
    nodes[0].x = 0;
    nodes[0].y = 0;
    return nodes[0].r;
  }
  const sorted = nodes.slice().sort((a, b) => b.r - a.r);
  sorted.forEach((node, i) => {
    const spiralR = 2.2 * Math.sqrt(i) * (sorted[0].r + 0.4);
    node.x = spiralR * Math.cos(i * GOLDEN_ANGLE);
    node.y = spiralR * Math.sin(i * GOLDEN_ANGLE);
  });
  for (let iter = 0; iter < ITERATIONS; iter += 1) {
    for (let i = 0; i < n; i += 1) {
      const a = sorted[i];
      for (let j = i + 1; j < n; j += 1) {
        const b = sorted[j];
        const dx = b.x - a.x;
        const dy = b.y - a.y;
        const dist = Math.sqrt(dx * dx + dy * dy) || 0.0001;
        const minDist = a.r + b.r + PADDING;
        if (dist < minDist) {
          const overlap = (minDist - dist) / 2;
          const nx = dx / dist;
          const ny = dy / dist;
          a.x -= nx * overlap;
          a.y -= ny * overlap;
          b.x += nx * overlap;
          b.y += ny * overlap;
        }
      }
    }
    for (let i = 0; i < n; i += 1) {
      sorted[i].x *= 0.993;
      sorted[i].y *= 0.993;
    }
  }
  let enclosing = 0;
  for (let i = 0; i < n; i += 1) {
    const d = Math.sqrt(sorted[i].x * sorted[i].x + sorted[i].y * sorted[i].y) + sorted[i].r;
    if (d > enclosing) enclosing = d;
  }
  return enclosing + PADDING * 2;
};

// Leaf radius scales with sqrt(value) so area (not radius) encodes value.
// Internal-node radius is the enclosing circle of its packed children.
const layoutNode = (node) => {
  if (node.children.length === 0) {
    node.r = Math.sqrt(node.value ?? 0);
    return;
  }
  node.children.forEach(layoutNode);
  node.r = packCircles(node.children);
};
layoutNode(root);

const placeAbsolute = (node, ox, oy) => {
  node.absX = ox;
  node.absY = oy;
  node.children.forEach((child) => placeAbsolute(child, ox + child.x, oy + child.y));
};
placeAbsolute(root, 0, 0);

// --- Budget rollups (for tooltips: every node, not just leaves, gets a $ total) --
const computeTotal = (node) => {
  node.total = node.children.length === 0 ? (node.value ?? 0) : node.children.reduce((sum, c) => sum + computeTotal(c), 0);
  return node.total;
};
computeTotal(root);

// --- Solid depth-2 fill: mix the hue with a fixed literal (not the theme
// background) so the composited pixel color is identical in both themes —
// canvas alpha over a theme-dependent backdrop would otherwise drift.
const hexToRgb = (hex) => [parseInt(hex.slice(1, 3), 16), parseInt(hex.slice(3, 5), 16), parseInt(hex.slice(5, 7), 16)];
const mixColor = (hexA, hexB, ratio) => {
  const a = hexToRgb(hexA);
  const b = hexToRgb(hexB);
  return `#${a.map((v, i) => Math.round(v * ratio + b[i] * (1 - ratio)).toString(16).padStart(2, "0")).join("")}`;
};
const luminance = (hex) => {
  const [r, g, b] = hexToRgb(hex).map((v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const contrast = (hexA, hexB) => {
  const [hi, lo] = [luminance(hexA), luminance(hexB)].sort((a, b) => b - a);
  return (hi + 0.05) / (lo + 0.05);
};

// --- Flatten with depth-based Imprint coloring ------------------------------
// Divisions (depth 1) take Imprint positions 1-4 in declared order; leaves
// (depth 2) inherit their division's hue, darkened by a fixed literal ratio
// (not theme-dependent alpha) to read as nested.
const DIVISION_TINT = "#FAF8F1";
const LEAF_SHADE = "#1A1A17";
const flatData = [];
const flatten = (node, depth, color) => {
  flatData.push({
    x: node.absX,
    y: node.absY,
    r: node.r,
    depth,
    label: node.label,
    amount: node.total,
    color,
    parentId: node.parent,
    id: node.id,
  });
  node.children.forEach((child, idx) => {
    const childColor = depth === 0 ? t.palette[idx % t.palette.length] : color;
    flatten(child, depth + 1, childColor);
  });
};
flatten(root, 0, t.muted);

// --- Label layout ------------------------------------------------------------
// Leaf names sit inside their own circle (no chip behind them), on one to
// three lines, at the largest size that fits. Division names sit next to
// their own circle, in free space, clear of every leaf and of each other.
const domain = root.r * 1.06;
const mountSize = window.ANYPLOT_SIZE;
const GRID_LR = 0.09;
const GRID_TOP = 0.12;
const GRID_BOTTOM = 0.06;
const gridPx = Math.min(mountSize.width * (1 - GRID_LR * 2), mountSize.height * (1 - GRID_TOP - GRID_BOTTOM));
const pxPerUnit = gridPx / (2 * domain);

const DIVISION_FONT_MAX = 22;
const DIVISION_FONT_MIN = 16;
const LEAF_FONT_MAX = 17;
const LEAF_FONT_MIN = 10;
const LINE_HEIGHT = 1.2;
const LABEL_GAP_PX = 22;

const measureCtx = document.createElement("canvas").getContext("2d");
const textWidth = (text, fontSize, weight) => {
  measureCtx.font = `${weight} ${fontSize}px sans-serif`;
  return measureCtx.measureText(text).width;
};
// Every way of breaking the words into n lines.
const splits = (words, n) =>
  n === 1
    ? [[words.join(" ")]]
    : words
        .slice(0, words.length - n + 1)
        .flatMap((_, i) => splits(words.slice(i + 1), n - 1).map((rest) => [words.slice(0, i + 1).join(" "), ...rest]));
// The most even break into n lines, with its size in px.
const wrapInto = (text, n, fontSize, weight) => {
  const words = text.split(" ");
  if (n > words.length) return null;
  const options = splits(words, n).map((lines) => ({ lines, w: Math.max(...lines.map((l) => textWidth(l, fontSize, weight))) }));
  const best = options.reduce((a, b) => (b.w < a.w ? b : a));
  return { lines: best.lines, w: best.w, h: n * fontSize * LINE_HEIGHT };
};

// True when a rectangle touches a circle (closest rectangle point inside it).
const rectHitsCircle = (rect, c, margin) => {
  const nx = Math.max(rect.x1, Math.min(c.x, rect.x2));
  const ny = Math.max(rect.y1, Math.min(c.y, rect.y2));
  return Math.hypot(nx - c.x, ny - c.y) < c.r + margin;
};
const rectsOverlap = (a, b, margin) => !(a.x2 + margin < b.x1 || a.x1 - margin > b.x2 || a.y2 + margin < b.y1 || a.y1 - margin > b.y2);
const rectAround = (cx, cy, wPx, hPx) => ({
  x1: cx - wPx / 2 / pxPerUnit,
  x2: cx + wPx / 2 / pxPerUnit,
  y1: cy - hPx / 2 / pxPerUnit,
  y2: cy + hPx / 2 / pxPerUnit,
});
const rectCorners = (rect) => [
  [rect.x1, rect.y1],
  [rect.x2, rect.y1],
  [rect.x1, rect.y2],
  [rect.x2, rect.y2],
];

// Leaves: largest font (then fewest lines) whose box lies inside the circle.
flatData.forEach((d) => {
  if (d.depth !== 2) return;
  const rPx = d.r * pxPerUnit;
  // Fixed literals (not theme tokens), like the fill, so the text reads the same in both themes.
  const leafFill = mixColor(d.color, LEAF_SHADE, 0.82);
  d.textColor = contrast(DIVISION_TINT, leafFill) >= contrast(LEAF_SHADE, leafFill) ? DIVISION_TINT : LEAF_SHADE;
  for (let fontSize = LEAF_FONT_MAX; fontSize >= LEAF_FONT_MIN && !d.showLabel; fontSize -= 1) {
    for (let n = 1; n <= 3 && !d.showLabel; n += 1) {
      const wrapped = wrapInto(d.label, n, fontSize, 500);
      if (wrapped && Math.hypot(wrapped.w / 2, wrapped.h / 2) <= rPx * 0.9) {
        Object.assign(d, { showLabel: true, labelText: wrapped.lines.join("\n"), labelFontSize: fontSize, labelBold: false, labelDx: 0, labelDy: 0 });
      }
    }
  }
});

// Divisions: candidate spots inside the circle (top first), then around its
// outside, the side facing away from the root center first.
const divisionSpots = (div) => {
  const spots = [];
  const r = div.r;
  for (let dy = -r * 0.95; dy <= r * 0.95; dy += r * 0.05) {
    for (let dx = -r * 0.9; dx <= r * 0.9; dx += r * 0.05) spots.push({ dx, dy, outside: false });
  }
  spots.sort((a, b) => a.dy - b.dy || Math.abs(a.dx) - Math.abs(b.dx));
  const away = Math.atan2(div.y, div.x);
  const outer = [];
  for (let k = 0; k < 72; k += 1) {
    const angle = away + Math.PI * 2 * (k / 72);
    const turn = Math.abs(Math.atan2(Math.sin(angle - away), Math.cos(angle - away)));
    for (let f = 0.9; f <= 1.5; f += 0.05) outer.push({ dx: Math.cos(angle) * r * f, dy: Math.sin(angle) * r * f, outside: true, turn, f });
  }
  outer.sort((a, b) => a.turn - b.turn || a.f - b.f);
  return spots.concat(outer);
};

const divisions = flatData.filter((d) => d.depth === 1).sort((a, b) => b.r - a.r);
const leaves = flatData.filter((d) => d.depth === 2);
const placedRects = [];
divisions.forEach((div) => {
  if (!(div.r > 0)) return; // a row without a value has no circle to name
  const spots = divisionSpots(div);
  const gapUnits = LABEL_GAP_PX / pxPerUnit;
  const others = divisions.filter((o) => o !== div);
  for (let fontSize = DIVISION_FONT_MAX; fontSize >= DIVISION_FONT_MIN && !div.showLabel; fontSize -= 1) {
    for (let n = 1; n <= 2 && !div.showLabel; n += 1) {
      const wrapped = wrapInto(div.label, n, fontSize, 600);
      if (!wrapped) continue;
      for (const spot of spots) {
        const cx = div.x + spot.dx;
        const cy = div.y + spot.dy;
        const rect = rectAround(cx, cy, wrapped.w + 8, wrapped.h + 4);
        const corners = rectCorners(rect);
        const bound = spot.outside ? { x: 0, y: 0, r: root.r * 0.99 } : { x: div.x, y: div.y, r: div.r * 0.97 };
        if (!corners.every(([px, py]) => Math.hypot(px - bound.x, py - bound.y) <= bound.r)) continue;
        if (leaves.some((l) => rectHitsCircle(rect, l, 0.08))) continue;
        if (spot.outside) {
          // Belongs to this division alone: touching its rim, off every other division.
          if (others.some((o) => rectHitsCircle(rect, o, 0.08))) continue;
          if (!rectHitsCircle(rect, div, 0.3)) continue;
        }
        if (placedRects.some((r) => rectsOverlap(rect, r, gapUnits))) continue;
        placedRects.push(rect);
        Object.assign(div, { showLabel: true, labelText: wrapped.lines.join("\n"), labelFontSize: fontSize, labelBold: true, labelDx: spot.dx, labelDy: spot.dy });
        break;
      }
    }
  }
});

const seriesData = flatData.map((d) => {
  if (d.depth === 0) {
    return {
      value: [d.x, d.y, d.r],
      itemStyle: { color: "transparent", borderColor: t.inkSoft, borderWidth: 1.5, opacity: 0.4 },
      label: d.label,
      amount: d.amount,
    };
  }
  if (d.depth === 1) {
    return {
      value: [d.x, d.y, d.r],
      itemStyle: { color: mixColor(d.color, DIVISION_TINT, 0.85), opacity: 1, borderColor: t.pageBg, borderWidth: 2.5 },
      label: d.label,
      amount: d.amount,
    };
  }
  // Solid literal-mixed fill (not canvas alpha over the theme background) so
  // the composited leaf color is pixel-identical between light and dark.
  return {
    value: [d.x, d.y, d.r],
    itemStyle: { color: mixColor(d.color, LEAF_SHADE, 0.82), opacity: 1, borderColor: t.pageBg, borderWidth: 1.2 },
    label: d.label,
    amount: d.amount,
  };
});

// --- Custom-series renderers -----------------------------------------------
// Circles and labels are two separate series (circles drawn first, labels
// second) so every label paints on top of ALL circles.
const renderCircle = (params, api) => {
  const center = api.coord([api.value(0), api.value(1)]);
  const rPixel = api.size([api.value(2), 0])[0];
  return { type: "circle", shape: { cx: center[0], cy: center[1], r: rPixel }, style: api.style() };
};

const labeledNodes = flatData.filter((d) => d.showLabel);
const labelSeriesData = labeledNodes.map((d) => ({ value: [d.x, d.y] }));

const renderLabel = (params, api) => {
  const raw = labeledNodes[params.dataIndex];
  const center = api.coord([api.value(0) + raw.labelDx, api.value(1) + raw.labelDy]);
  const onLeaf = raw.depth === 2;
  return {
    type: "text",
    style: {
      text: raw.labelText,
      x: center[0],
      y: center[1],
      fill: onLeaf ? raw.textColor : t.ink,
      // A page-colored halo keeps a division name legible where it straddles a rim.
      stroke: onLeaf ? "transparent" : t.pageBg,
      lineWidth: onLeaf ? 0 : 4,
      fontSize: raw.labelFontSize,
      fontWeight: raw.labelBold ? 600 : 500,
      lineHeight: raw.labelFontSize * LINE_HEIGHT,
      textAlign: "center",
      textVerticalAlign: "middle",
    },
  };
};

// --- Chart -------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "circlepacking-basic · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  // Any circle (labeled or not) shows its name + budget on hover.
  tooltip: {
    trigger: "item",
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    textStyle: { color: t.ink, fontSize: 14 },
    formatter: (params) => (params.data && params.data.amount != null ? `<strong>${params.data.label}</strong><br/>$${params.data.amount}M` : ""),
  },
  grid: { left: "9%", right: "9%", top: "12%", bottom: "6%" },
  xAxis: { type: "value", min: -domain, max: domain, show: false, splitLine: { show: false } },
  yAxis: { type: "value", min: -domain, max: domain, show: false, splitLine: { show: false } },
  series: [
    {
      type: "custom",
      coordinateSystem: "cartesian2d",
      renderItem: renderCircle,
      data: seriesData,
      clip: false,
    },
    {
      type: "custom",
      coordinateSystem: "cartesian2d",
      renderItem: renderLabel,
      data: labelSeriesData,
      silent: true,
      tooltip: { show: false },
      clip: false,
    },
  ],
});
