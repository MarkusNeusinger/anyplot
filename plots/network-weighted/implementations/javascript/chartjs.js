// anyplot.ai
// network-weighted: Weighted Network Graph with Edge Thickness
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const CHAR_A = "Character A";  // role: source
const CHAR_B = "Character B";  // role: target
const SIDE_A = "Side A";  // role: source_group
const SIDE_B = "Side B";  // role: target_group
const SCENES = "Shared scenes";  // role: weight

// Data: replace this block with your own pairs, one object per row
// (an invented novel: two families and a harbour crew, scenes two characters share)
const H = "Harrow family";
const V = "Valence family";
const C = "Harbour crew";
const data = [
  { [CHAR_A]: "Agnes", [CHAR_B]: "Bram", [SIDE_A]: H, [SIDE_B]: H, [SCENES]: 34 },
  { [CHAR_A]: "Agnes", [CHAR_B]: "Cora", [SIDE_A]: H, [SIDE_B]: H, [SCENES]: 17 },
  { [CHAR_A]: "Bram", [CHAR_B]: "Cora", [SIDE_A]: H, [SIDE_B]: H, [SCENES]: 12 },
  { [CHAR_A]: "Bram", [CHAR_B]: "Dell", [SIDE_A]: H, [SIDE_B]: H, [SCENES]: 9 },
  { [CHAR_A]: "Cora", [CHAR_B]: "Edda", [SIDE_A]: H, [SIDE_B]: H, [SCENES]: 14 },
  { [CHAR_A]: "Dell", [CHAR_B]: "Edda", [SIDE_A]: H, [SIDE_B]: H, [SCENES]: 6 },
  { [CHAR_A]: "Fenn", [CHAR_B]: "Greta", [SIDE_A]: V, [SIDE_B]: V, [SCENES]: 30 },
  { [CHAR_A]: "Fenn", [CHAR_B]: "Hale", [SIDE_A]: V, [SIDE_B]: V, [SCENES]: 16 },
  { [CHAR_A]: "Greta", [CHAR_B]: "Hale", [SIDE_A]: V, [SIDE_B]: V, [SCENES]: 11 },
  { [CHAR_A]: "Greta", [CHAR_B]: "Iris", [SIDE_A]: V, [SIDE_B]: V, [SCENES]: 8 },
  { [CHAR_A]: "Hale", [CHAR_B]: "Joss", [SIDE_A]: V, [SIDE_B]: V, [SCENES]: 13 },
  { [CHAR_A]: "Iris", [CHAR_B]: "Joss", [SIDE_A]: V, [SIDE_B]: V, [SCENES]: 5 },
  { [CHAR_A]: "Kit", [CHAR_B]: "Lars", [SIDE_A]: C, [SIDE_B]: C, [SCENES]: 27 },
  { [CHAR_A]: "Kit", [CHAR_B]: "Mara", [SIDE_A]: C, [SIDE_B]: C, [SCENES]: 15 },
  { [CHAR_A]: "Lars", [CHAR_B]: "Mara", [SIDE_A]: C, [SIDE_B]: C, [SCENES]: 10 },
  { [CHAR_A]: "Lars", [CHAR_B]: "Nils", [SIDE_A]: C, [SIDE_B]: C, [SCENES]: 7 },
  { [CHAR_A]: "Mara", [CHAR_B]: "Orla", [SIDE_A]: C, [SIDE_B]: C, [SCENES]: 12 },
  { [CHAR_A]: "Nils", [CHAR_B]: "Orla", [SIDE_A]: C, [SIDE_B]: C, [SCENES]: 4 },
  { [CHAR_A]: "Cora", [CHAR_B]: "Hale", [SIDE_A]: H, [SIDE_B]: V, [SCENES]: 6 },
  { [CHAR_A]: "Edda", [CHAR_B]: "Fenn", [SIDE_A]: H, [SIDE_B]: V, [SCENES]: 2 },
  { [CHAR_A]: "Dell", [CHAR_B]: "Kit", [SIDE_A]: H, [SIDE_B]: C, [SCENES]: 5 },
  { [CHAR_A]: "Edda", [CHAR_B]: "Nils", [SIDE_A]: H, [SIDE_B]: C, [SCENES]: 3 },
  { [CHAR_A]: "Iris", [CHAR_B]: "Lars", [SIDE_A]: V, [SIDE_B]: C, [SCENES]: 4 },
  { [CHAR_A]: "Joss", [CHAR_B]: "Orla", [SIDE_A]: V, [SIDE_B]: C, [SCENES]: 8 },
  { [CHAR_A]: "Bram", [CHAR_B]: "Mara", [SIDE_A]: H, [SIDE_B]: C, [SCENES]: 7 },
  { [CHAR_A]: "Fenn", [CHAR_B]: "Kit", [SIDE_A]: V, [SIDE_B]: C, [SCENES]: 3 },
];

// Plot: reads only data and the constants above
// --- Nodes (in order of appearance), sides, weighted degree, adjacency -------
const nodes = [...new Set(data.flatMap((d) => [d[CHAR_A], d[CHAR_B]]))].map((id) => ({ id }));
const idIndex = new Map(nodes.map((nd, i) => [nd.id, i]));
const links = data.map((d) => ({ s: idIndex.get(d[CHAR_A]), d: idIndex.get(d[CHAR_B]), w: d[SCENES] }));

const sides = [...new Set(data.flatMap((d) => [d[SIDE_A], d[SIDE_B]]))];
const sideOf = new Array(nodes.length).fill(0);
data.forEach((d) => {
  sideOf[idIndex.get(d[CHAR_A])] = sides.indexOf(d[SIDE_A]);
  sideOf[idIndex.get(d[CHAR_B])] = sides.indexOf(d[SIDE_B]);
});

const degree = new Array(nodes.length).fill(0);
const adjacency = nodes.map(() => []);
links.forEach(({ s, d, w }) => {
  degree[s] += w;
  degree[d] += w;
  adjacency[s].push(d);
  adjacency[d].push(s);
});

// --- Force-directed layout (deterministic: circular seed, no RNG) ----------
// Fruchterman-Reingold style: the attractive force grows with the weight, so
// heavily shared pairs end up as the shortest edges.
const n = nodes.length;
const pos = nodes.map((_, i) => {
  const angle = (2 * Math.PI * i) / n;
  return { x: Math.cos(angle), y: Math.sin(angle) };
});

const k = Math.sqrt(12 / n);
const maxW = Math.max(...links.map((l) => l.w));
const minW = Math.min(...links.map((l) => l.w));
let temperature = 0.12;

for (let iter = 0; iter < 400; iter++) {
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
    const strength = 0.4 + 2.6 * ((w - minW) / (maxW - minW || 1));
    const force = ((dist * dist) / k) * strength;
    const ux = dx / dist;
    const uy = dy / dist;
    disp[s].x -= ux * force;
    disp[s].y -= uy * force;
    disp[d].x += ux * force;
    disp[d].y += uy * force;
  });

  for (let i = 0; i < n; i++) {
    const len = Math.sqrt(disp[i].x ** 2 + disp[i].y ** 2) || 1e-4;
    pos[i].x += (disp[i].x / len) * Math.min(len, temperature);
    pos[i].y += (disp[i].y / len) * Math.min(len, temperature);
  }
  temperature *= 0.985;
}

// --- Fit the layout to the plot area with equal scale on both axes ----------
// (a network encodes topology, but equal scale keeps edge lengths comparable)
const KEY_H = 96; // the key row below the network
const AREA_W = window.ANYPLOT_SIZE.width - 16;
const AREA_H = window.ANYPLOT_SIZE.height - 16 - 70 - KEY_H;
const xs = pos.map((p) => p.x);
const ys = pos.map((p) => p.y);
const cx = (Math.min(...xs) + Math.max(...xs)) / 2;
const cy = (Math.min(...ys) + Math.max(...ys)) / 2;
const spanX = Math.max(...xs) - Math.min(...xs) || 1;
const spanY = Math.max(...ys) - Math.min(...ys) || 1;
const MARGIN = 110; // px kept free around the network for node radii and names
const unitPx = Math.min((AREA_W - 2 * MARGIN) / spanX, (AREA_H - 2 * MARGIN) / spanY);
const halfX = AREA_W / 2 / unitPx;
const halfY = AREA_H / 2 / unitPx;

// --- Visual scales: node radius from weighted degree, edge width from weight
const minDeg = Math.min(...degree);
const maxDeg = Math.max(...degree);
const nodeRadius = degree.map((deg) => {
  const norm = (deg - minDeg) / (maxDeg - minDeg || 1);
  return 13 + Math.sqrt(norm) * 15; // 13 .. 28 CSS px
});

const edgeWidth = (w) => 2 + ((w - minW) / (maxW - minW || 1)) * 12; // 2 .. 14 CSS px
const edgeAlpha = (w) => 0.3 + ((w - minW) / (maxW - minW || 1)) * 0.6;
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

// --- Custom plugin: names just outside the nodes, and the key row ----------
const networkLayer = {
  id: "networkLayer",
  afterDatasetsDraw(chart) {
    const { ctx, scales, chartArea } = chart;
    ctx.save();

    const px = pos.map((p) => scales.x.getPixelForValue(p.x));
    const py = pos.map((p) => scales.y.getPixelForValue(p.y));

    // Each name takes the direction, out of 48 around its node, whose box
    // (hugging the node) touches the fewest edges, nodes and earlier names;
    // ties go to the direction farthest from the node's own edges.
    ctx.font = "600 17px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.lineJoin = "round";
    const placed = [];
    const hitsBox = (b, x, y, pad) => x > b.x0 - pad && x < b.x1 + pad && y > b.y0 - pad && y < b.y1 + pad;
    const order = nodes.map((_, i) => i).sort((a, b) => adjacency[a].length - adjacency[b].length);
    const labelAt = new Array(nodes.length);
    order.forEach((i) => {
      const text = nodes[i].id;
      const bw = ctx.measureText(text).width + 6;
      const bh = 22;
      const own = adjacency[i].map((j) => Math.atan2(py[j] - py[i], px[j] - px[i]));
      let best = null;
      for (let a = 0; a < 48; a++) {
        const ang = (2 * Math.PI * a) / 48;
        const ux = Math.cos(ang);
        const uy = Math.sin(ang);
        const reach = nodeRadius[i] + 5 + Math.abs(ux) * bw / 2 + Math.abs(uy) * bh / 2;
        const cxl = px[i] + ux * reach;
        const cyl = py[i] + uy * reach;
        const box = { x0: cxl - bw / 2, x1: cxl + bw / 2, y0: cyl - bh / 2, y1: cyl + bh / 2 };
        let penalty = 0;
        links.forEach(({ s, d, w }) => {
          const len = Math.hypot(px[d] - px[s], py[d] - py[s]);
          const steps = Math.max(2, Math.ceil(len / 3));
          const half = edgeWidth(w) / 2;
          for (let q = 0; q <= steps; q++) {
            const f = q / steps;
            if (hitsBox(box, px[s] + (px[d] - px[s]) * f, py[s] + (py[d] - py[s]) * f, half)) {
              penalty += 1;
              break;
            }
          }
        });
        nodes.forEach((_, j) => {
          if (j === i) return;
          const nx = Math.max(box.x0, Math.min(px[j], box.x1));
          const ny = Math.max(box.y0, Math.min(py[j], box.y1));
          if (Math.hypot(nx - px[j], ny - py[j]) < nodeRadius[j] + 2) penalty += 1;
        });
        placed.forEach((b) => {
          if (box.x0 < b.x1 + 3 && box.x1 > b.x0 - 3 && box.y0 < b.y1 + 3 && box.y1 > b.y0 - 3) penalty += 1;
        });
        if (box.x0 < chartArea.left || box.x1 > chartArea.right || box.y0 < chartArea.top || box.y1 > chartArea.bottom) {
          penalty += 1;
        }
        const clear = own.length
          ? Math.min(...own.map((o) => Math.abs(Math.atan2(Math.sin(ang - o), Math.cos(ang - o)))))
          : Math.PI;
        if (!best || penalty < best.penalty || (penalty === best.penalty && clear > best.clear)) {
          best = { penalty, clear, box, cxl, cyl };
        }
      }
      placed.push(best.box);
      labelAt[i] = best;
    });
    nodes.forEach((node, i) => {
      ctx.lineWidth = 4;
      ctx.strokeStyle = t.pageBg;
      ctx.strokeText(node.id, labelAt[i].cxl, labelAt[i].cyl);
      ctx.fillStyle = t.ink;
      ctx.fillText(node.id, labelAt[i].cxl, labelAt[i].cyl);
    });

    // key row: side colours, then edge samples for the lightest, middle and heaviest pair
    const rowY = chartArea.bottom + KEY_H / 2 + 4;
    ctx.textAlign = "left";
    ctx.font = "16px sans-serif";
    const sideItems = sides.map((s) => ({ label: s, width: 28 + ctx.measureText(s).width }));
    const samples = [minW, Math.round((minW + maxW) / 2), maxW];
    const sampleItems = samples.map((w) => ({ w, label: String(w), width: 64 + ctx.measureText(String(w)).width }));
    const gap = 36;
    const caption = SCENES + ":";
    ctx.font = "600 16px sans-serif";
    const capW = ctx.measureText(caption).width + 14;
    const total =
      sideItems.reduce((a, b) => a + b.width + gap, 0) + capW + sampleItems.reduce((a, b) => a + b.width + gap, 0) - gap;
    let x = (chart.width - total) / 2;

    ctx.font = "16px sans-serif";
    sideItems.forEach((it, i) => {
      ctx.fillStyle = t.palette[i];
      ctx.beginPath();
      ctx.arc(x + 9, rowY, 9, 0, 2 * Math.PI);
      ctx.fill();
      ctx.fillStyle = t.ink;
      ctx.fillText(it.label, x + 28, rowY + 1);
      x += it.width + gap;
    });
    ctx.font = "600 16px sans-serif";
    ctx.fillStyle = t.ink;
    ctx.fillText(caption, x, rowY + 1);
    x += capW;
    ctx.font = "16px sans-serif";
    sampleItems.forEach((it) => {
      ctx.strokeStyle = withAlpha(t.ink, edgeAlpha(it.w));
      ctx.lineWidth = edgeWidth(it.w);
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(x + 7, rowY);
      ctx.lineTo(x + 47, rowY);
      ctx.stroke();
      ctx.fillStyle = t.ink;
      ctx.fillText(it.label, x + 58, rowY + 1);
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
        backgroundColor: sideOf.map((s) => t.palette[s]),
        borderColor: t.pageBg,
        borderWidth: 2,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, left: 8, right: 8, bottom: KEY_H + 8 } },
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
