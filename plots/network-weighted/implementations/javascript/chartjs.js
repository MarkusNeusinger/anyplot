// anyplot.ai
// network-weighted: Weighted Network Graph with Edge Thickness
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-31

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SOURCE = "Character A";  // role: source
const TARGET = "Character B";  // role: target
const WEIGHT = "Shared scenes";  // role: weight
const SOURCE_GROUP = "Side A";  // role: source_group
const TARGET_GROUP = "Side B";  // role: target_group

// Data: replace this block with your own edges, one object per row
// (an invented novel: scenes shared by pairs of characters from two families and a harbour crew)
const FAMILY_1 = "Aldermere family";
const FAMILY_2 = "Quillon family";
const CREW = "Harbour crew";
const pair = (a, sa, b, sb, w) => ({ [SOURCE]: a, [SOURCE_GROUP]: sa, [TARGET]: b, [TARGET_GROUP]: sb, [WEIGHT]: w });
const data = [
  pair("Edda", FAMILY_1, "Corin", FAMILY_1, 34),
  pair("Edda", FAMILY_1, "Maren", FAMILY_1, 14),
  pair("Edda", FAMILY_1, "Tobias", FAMILY_1, 9),
  pair("Corin", FAMILY_1, "Ilse", FAMILY_1, 7),
  pair("Maren", FAMILY_1, "Tobias", FAMILY_1, 12),
  pair("Tobias", FAMILY_1, "Ilse", FAMILY_1, 5),
  pair("Rowan", FAMILY_2, "Sabine", FAMILY_2, 31),
  pair("Rowan", FAMILY_2, "Hugo", FAMILY_2, 11),
  pair("Sabine", FAMILY_2, "Lenka", FAMILY_2, 8),
  pair("Hugo", FAMILY_2, "Bram", FAMILY_2, 6),
  pair("Lenka", FAMILY_2, "Bram", FAMILY_2, 10),
  pair("Rowan", FAMILY_2, "Bram", FAMILY_2, 4),
  pair("Odo", CREW, "Pell", CREW, 28),
  pair("Odo", CREW, "Wren", CREW, 13),
  pair("Pell", CREW, "Jory", CREW, 9),
  pair("Wren", CREW, "Nessa", CREW, 6),
  pair("Jory", CREW, "Nessa", CREW, 15),
  pair("Odo", CREW, "Nessa", CREW, 3),
  pair("Edda", FAMILY_1, "Rowan", FAMILY_2, 18),
  pair("Corin", FAMILY_1, "Odo", CREW, 7),
  pair("Maren", FAMILY_1, "Hugo", FAMILY_2, 2),
  pair("Tobias", FAMILY_1, "Pell", CREW, 5),
  pair("Sabine", FAMILY_2, "Wren", CREW, 10),
  pair("Lenka", FAMILY_2, "Jory", CREW, 4),
  pair("Ilse", FAMILY_1, "Nessa", CREW, 6),
  pair("Bram", FAMILY_2, "Odo", CREW, 8),
];

// Plot: reads only data and the constants above
// --- Nodes, their side, weighted degree and index lookup -------------------
const nodeSide = new Map();
data.forEach((d) => {
  nodeSide.set(d[SOURCE], d[SOURCE_GROUP]);
  nodeSide.set(d[TARGET], d[TARGET_GROUP]);
});
const nodes = [...nodeSide.keys()].map((id) => ({ id }));
const sides = [...new Set(nodeSide.values())];
const idIndex = new Map(nodes.map((nd, i) => [nd.id, i]));
// one link per unordered node pair, with the summed weight of all its rows
const pairWeight = new Map();
data.forEach((d) => {
  const a = idIndex.get(d[SOURCE]);
  const b = idIndex.get(d[TARGET]);
  const key = a < b ? `${a}|${b}` : `${b}|${a}`;
  const entry = pairWeight.get(key) ?? { s: Math.min(a, b), d: Math.max(a, b), w: 0 };
  entry.w += d[WEIGHT];
  pairWeight.set(key, entry);
});
const links = [...pairWeight.values()];

const degree = new Array(nodes.length).fill(0);
const adjacency = nodes.map(() => []);
links.forEach(({ s, d, w }) => {
  degree[s] += w;
  degree[d] += w;
  adjacency[s].push(d);
  adjacency[d].push(s);
});

// --- Force-directed layout (deterministic: circular seed, no RNG) ----------
// Fruchterman-Reingold style simulation. The attraction of an edge grows with
// its weight, so heavy pairs end up closest. A node-to-edge repulsion keeps
// every edge clear of the nodes it does not join.
const n = nodes.length;
const pos = nodes.map((_, i) => {
  const angle = (2 * Math.PI * i) / n;
  return { x: Math.cos(angle), y: Math.sin(angle) };
});

const k = Math.sqrt(8 / n);
const maxW = Math.max(...links.map((l) => l.w));
const minW = Math.min(...links.map((l) => l.w));
const CLEARANCE = 0.2;
let temperature = 0.12;

for (let iter = 0; iter < 600; iter++) {
  const disp = pos.map(() => ({ x: 0, y: 0 }));

  for (let i = 0; i < n; i++) {
    for (let j = i + 1; j < n; j++) {
      const dx = pos[i].x - pos[j].x;
      const dy = pos[i].y - pos[j].y;
      const dist = Math.sqrt(dx * dx + dy * dy) || 1e-4;
      const force = (k * k) / dist;
      const ux = dx / dist;
      const uy = dy / dist;
      disp[i].x += ux * force;
      disp[i].y += uy * force;
      disp[j].x -= ux * force;
      disp[j].y -= uy * force;
    }
  }

  links.forEach(({ s, d, w }) => {
    const dx = pos[s].x - pos[d].x;
    const dy = pos[s].y - pos[d].y;
    const dist = Math.sqrt(dx * dx + dy * dy) || 1e-4;
    const strength = 0.25 + 3.5 * (w / maxW) ** 1.5;
    const force = ((dist * dist) / k) * strength;
    const ux = dx / dist;
    const uy = dy / dist;
    disp[s].x -= ux * force;
    disp[s].y -= uy * force;
    disp[d].x += ux * force;
    disp[d].y += uy * force;

    // push every other node off this edge's segment
    for (let m = 0; m < n; m++) {
      if (m === s || m === d) continue;
      const ex = pos[d].x - pos[s].x;
      const ey = pos[d].y - pos[s].y;
      const len2 = ex * ex + ey * ey || 1e-8;
      const u = Math.max(0, Math.min(1, ((pos[m].x - pos[s].x) * ex + (pos[m].y - pos[s].y) * ey) / len2));
      const qx = pos[m].x - (pos[s].x + u * ex);
      const qy = pos[m].y - (pos[s].y + u * ey);
      const qd = Math.sqrt(qx * qx + qy * qy) || 1e-4;
      if (qd < CLEARANCE) {
        const push = (CLEARANCE - qd) * 1.5;
        disp[m].x += (qx / qd) * push;
        disp[m].y += (qy / qd) * push;
        disp[s].x -= (qx / qd) * push * (1 - u) * 0.5;
        disp[s].y -= (qy / qd) * push * (1 - u) * 0.5;
        disp[d].x -= (qx / qd) * push * u * 0.5;
        disp[d].y -= (qy / qd) * push * u * 0.5;
      }
    }
  });

  for (let i = 0; i < n; i++) {
    const len = Math.sqrt(disp[i].x ** 2 + disp[i].y ** 2) || 1e-4;
    pos[i].x += (disp[i].x / len) * Math.min(len, temperature);
    pos[i].y += (disp[i].y / len) * Math.min(len, temperature);
  }
  temperature = Math.max(temperature * 0.99, 0.002);
}

// --- Fit layout to the canvas: each axis scaled to its own extent, since a
// network diagram encodes topology, not metric distance, so the network fills
// the square between the subtitle and the key row in height and width.
const xs = pos.map((p) => p.x);
const ys = pos.map((p) => p.y);
const cx = (Math.min(...xs) + Math.max(...xs)) / 2;
const cy = (Math.min(...ys) + Math.max(...ys)) / 2;
const halfX = ((Math.max(...xs) - Math.min(...xs)) / 2) * 1.12 + 0.05;
const halfY = ((Math.max(...ys) - Math.min(...ys)) / 2) * 1.12 + 0.05;

// --- Visual scales: node radius from weighted degree, edge width from weight
const minDeg = Math.min(...degree);
const maxDeg = Math.max(...degree);
const nodeRadius = degree.map((deg) => {
  const norm = (deg - minDeg) / (maxDeg - minDeg || 1);
  return 13 + Math.sqrt(norm) * 15; // 13 .. 28 CSS px
});

function edgeWidth(w) {
  const norm = (w - minW) / (maxW - minW || 1);
  return 2 + norm * 12; // 2 .. 14 CSS px
}

const edgeAlpha = (w) => 0.25 + ((w - minW) / (maxW - minW || 1)) * 0.6;
const withAlpha = (hex, a) => hex + Math.round(a * 255).toString(16).padStart(2, "0");

// --- One line dataset per edge, drawn beneath the node dataset (higher order)
const edgeDatasets = links.map(({ s, d, w }) => ({
  type: "line",
  label: `${nodes[s].id}-${nodes[d].id}`,
  data: [pos[s], pos[d]],
  borderColor: withAlpha(t.ink, edgeAlpha(w)),
  borderWidth: edgeWidth(w),
  borderCapStyle: "round",
  pointRadius: 0,
  pointHoverRadius: 0,
  order: 1,
}));

// --- Custom plugin: node names just outside their nodes, and the key row ----
const KEY_HEIGHT = 84;
const networkLayer = {
  id: "networkLayer",
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    ctx.save();

    // names sit in the widest open angular gap between a node's edges, with a
    // page-colored halo so a name never merges with an edge stroke
    const px = pos.map((p) => scales.x.getPixelForValue(p.x));
    const py = pos.map((p) => scales.y.getPixelForValue(p.y));

    ctx.font = "600 17px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.lineJoin = "round";
    nodes.forEach((node, i) => {
      const angles = adjacency[i]
        .map((j) => Math.atan2(py[j] - py[i], px[j] - px[i]))
        .sort((a, b) => a - b);
      let labelAngle = Math.PI / 2;
      let bestGap = -Infinity;
      angles.forEach((a0, gi) => {
        const a1 = angles[(gi + 1) % angles.length];
        const gap = (a1 - a0 + 2 * Math.PI) % (2 * Math.PI) || 2 * Math.PI;
        if (gap > bestGap) {
          bestGap = gap;
          labelAngle = a0 + gap / 2;
        }
      });
      const reach = nodeRadius[i] + 4 + ctx.measureText(node.id).width / 2 * Math.abs(Math.cos(labelAngle)) + 9 * Math.abs(Math.sin(labelAngle));
      const lx = px[i] + Math.cos(labelAngle) * reach;
      const ly = py[i] + Math.sin(labelAngle) * reach;

      ctx.lineWidth = 5;
      ctx.strokeStyle = t.pageBg;
      ctx.strokeText(node.id, lx, ly);
      ctx.fillStyle = t.ink;
      ctx.fillText(node.id, lx, ly);
    });

    // key row below the network: side colors, then edge samples
    const midY = chart.height - KEY_HEIGHT / 2 - 4;
    ctx.font = "16px sans-serif";
    ctx.textAlign = "left";
    const sideItems = sides.map((name) => ({ text: name, width: 24 + ctx.measureText(name).width }));
    const sampleWeights = [minW, Math.round((minW + maxW) / 2), maxW];
    const sampleItems = sampleWeights.map((w) => ({ w, text: `${w}`, width: 54 + ctx.measureText(`${w}`).width }));
    const gap = 34;
    const titleText = `${WEIGHT}:`;
    ctx.font = "600 16px sans-serif";
    const titleW = ctx.measureText(titleText).width + 14;
    ctx.font = "16px sans-serif";
    const total =
      sideItems.reduce((a, it) => a + it.width + gap, 0) + titleW + sampleItems.reduce((a, it) => a + it.width + gap, 0) - gap;
    let x = (chart.width - total) / 2;

    sideItems.forEach((it, i) => {
      ctx.fillStyle = t.palette[i];
      ctx.beginPath();
      ctx.arc(x + 9, midY, 9, 0, 2 * Math.PI);
      ctx.fill();
      ctx.fillStyle = t.ink;
      ctx.fillText(it.text, x + 24, midY);
      x += it.width + gap;
    });

    ctx.font = "600 16px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.fillText(titleText, x, midY);
    x += titleW;
    ctx.font = "16px sans-serif";
    sampleItems.forEach((it) => {
      ctx.globalAlpha = edgeAlpha(it.w);
      ctx.strokeStyle = t.ink;
      ctx.lineWidth = edgeWidth(it.w);
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(x + 6, midY);
      ctx.lineTo(x + 42, midY);
      ctx.stroke();
      ctx.globalAlpha = 1;
      ctx.fillStyle = t.inkSoft;
      ctx.fillText(it.text, x + 54, midY);
      x += it.width + gap;
    });

    ctx.restore();
  },
};

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart -------------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      ...edgeDatasets,
      {
        label: "Characters",
        order: 0,
        data: pos,
        pointRadius: nodeRadius,
        pointHoverRadius: nodeRadius,
        backgroundColor: nodes.map((nd) => t.palette[sides.indexOf(nodeSide.get(nd.id))]),
        borderColor: t.pageBg,
        borderWidth: 2,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, left: 8, right: 8, bottom: KEY_HEIGHT } },
    plugins: {
      title: {
        display: true,
        text: "network-weighted · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 4 },
      },
      subtitle: {
        display: true,
        text: "Edge thickness = shared scenes · node size = sum of the scenes on a character's links",
        color: t.inkSoft,
        font: { size: 14, weight: "normal" },
        padding: { bottom: 12 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: { type: "linear", min: cx - halfX, max: cx + halfX, display: false },
      y: { type: "linear", min: cy - halfY, max: cy + halfY, display: false },
    },
  },
  plugins: [networkLayer],
});
