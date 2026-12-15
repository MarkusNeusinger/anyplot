// anyplot.ai
// radar-innovation-timeline: Innovation Radar with Time-Horizon Rings
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const FONT = "system-ui, -apple-system, 'Segoe UI', sans-serif";

// Constants
const SECTOR_SHAPES = ["circle", "triangle", "rectRot", "rect"]; // cycled per sector

// Columns: set these to your data's column names
const NAME = "name"; // role: name
const RING = "ring"; // role: ring
const SECTOR = "sector"; // role: sector

// Data: replace this block with your own records, one object per row
const data = [
  { [NAME]: "LLM Assistants", [SECTOR]: "AI & ML", [RING]: "Now" },
  { [NAME]: "Multimodal Models", [SECTOR]: "AI & ML", [RING]: "Near-Term" },
  { [NAME]: "AI Agents", [SECTOR]: "AI & ML", [RING]: "Mid-Term" },
  { [NAME]: "Neuromorphic Chips", [SECTOR]: "AI & ML", [RING]: "Future" },

  { [NAME]: "Kubernetes Ops", [SECTOR]: "Cloud & Infrastructure", [RING]: "Now" },
  { [NAME]: "Edge Computing", [SECTOR]: "Cloud & Infrastructure", [RING]: "Near-Term" },
  { [NAME]: "5G Network Slicing", [SECTOR]: "Cloud & Infrastructure", [RING]: "Near-Term" },
  { [NAME]: "WebAssembly Runtimes", [SECTOR]: "Cloud & Infrastructure", [RING]: "Mid-Term" },
  { [NAME]: "Quantum Cloud APIs", [SECTOR]: "Cloud & Infrastructure", [RING]: "Future" },

  { [NAME]: "Zero Trust Networks", [SECTOR]: "Cybersecurity", [RING]: "Now" },
  { [NAME]: "AI Threat Detection", [SECTOR]: "Cybersecurity", [RING]: "Near-Term" },
  { [NAME]: "Post-Quantum Crypto", [SECTOR]: "Cybersecurity", [RING]: "Mid-Term" },
  { [NAME]: "Confidential Computing", [SECTOR]: "Cybersecurity", [RING]: "Mid-Term" },
  { [NAME]: "Homomorphic Encryption", [SECTOR]: "Cybersecurity", [RING]: "Future" },

  { [NAME]: "Carbon Accounting Tools", [SECTOR]: "Sustainability Tech", [RING]: "Now" },
  { [NAME]: "Green Cloud Regions", [SECTOR]: "Sustainability Tech", [RING]: "Near-Term" },
  { [NAME]: "Solid-State Batteries", [SECTOR]: "Sustainability Tech", [RING]: "Mid-Term" },
  { [NAME]: "Direct Air Capture", [SECTOR]: "Sustainability Tech", [RING]: "Future" },
  { [NAME]: "Fusion Energy Pilots", [SECTOR]: "Sustainability Tech", [RING]: "Future" },
  { [NAME]: "Circular Electronics Recycling", [SECTOR]: "Sustainability Tech", [RING]: "Future" },
];

// Plot: reads only data and the constants above
// Rings = time-to-impact horizon (inner = nearer term), sectors = theme; both
// in order of appearance in the records.
const RINGS = [...new Set(data.map((d) => d[RING]))];
const SECTORS = [...new Set(data.map((d) => d[SECTOR]))];
// Radius fractions, inner -> outer; inner rings are slightly wider.
const RING_RAW = RINGS.map((_, i) => RINGS.length + 10 - i);
const RING_RAW_SUM = RING_RAW.reduce((a, b) => a + b, 0);
const RING_BOUNDS = [0];
RING_RAW.forEach((w) => RING_BOUNDS.push(RING_BOUNDS[RING_BOUNDS.length - 1] + w / RING_RAW_SUM));

// --- Angular layout: three-quarter circle, 90deg gap at top for ring labels -
const SECTOR_START_DEG = -45; // sector band runs from here clockwise (screen y-down)
const SECTOR_SWEEP_DEG = 270;
const SECTOR_WIDTH_DEG = SECTOR_SWEEP_DEG / SECTORS.length;
const SECTOR_MARGIN_DEG = 7; // inset from each sector's angular edges
const RING_PAD_DEG = 1.3; // inset within each ring's angular lane

// Each sector is further split into one angular lane per ring, so items from
// different rings never fall on the same ray (which would stack their labels
// radially). Lane width is weighted by 1/sqrt(ring radius): the inner rings
// have far less circumference to work with, so they get a proportionally
// wider angular share of the sector than the spacious outer rings.
const RING_MID = RINGS.map((_, i) => (RING_BOUNDS[i] + RING_BOUNDS[i + 1]) / 2);
const RING_WEIGHT = RING_MID.map((m) => 1 / Math.sqrt(m));
const RING_WEIGHT_SUM = RING_WEIGHT.reduce((a, b) => a + b, 0);
const RING_CUM = [0];
RING_WEIGHT.forEach((w) => RING_CUM.push(RING_CUM[RING_CUM.length - 1] + w / RING_WEIGHT_SUM));

// Cells that hold more than one item split their angular lane into equal
// sub-slots (one per item) and additionally stagger those items' radii
// slightly within the ring band. The combined diagonal jitter keeps
// same-cell markers, and their labels, from colliding.
const CELL_COUNTS = new Map();
data.forEach((d) => {
  const key = `${d[SECTOR]}|${d[RING]}`;
  CELL_COUNTS.set(key, (CELL_COUNTS.get(key) || 0) + 1);
});
const CELL_SEEN = new Map();
const RADIAL_STAGGER = 0.035; // fraction of R, per step away from the cell's mean radius

const PLACED = data.map((d, i) => {
  const sectorIdx = SECTORS.indexOf(d[SECTOR]);
  const ringIdx = RINGS.indexOf(d[RING]);
  const sectorFrom = SECTOR_START_DEG + sectorIdx * SECTOR_WIDTH_DEG + SECTOR_MARGIN_DEG;
  const sectorTo = SECTOR_START_DEG + (sectorIdx + 1) * SECTOR_WIDTH_DEG - SECTOR_MARGIN_DEG;
  const sectorSpan = sectorTo - sectorFrom;
  const laneFrom = sectorFrom + RING_CUM[ringIdx] * sectorSpan + RING_PAD_DEG;
  const laneTo = sectorFrom + RING_CUM[ringIdx + 1] * sectorSpan - RING_PAD_DEG;

  const cellKey = `${d[SECTOR]}|${d[RING]}`;
  const cellCount = CELL_COUNTS.get(cellKey);
  const cellIdx = CELL_SEEN.get(cellKey) || 0;
  CELL_SEEN.set(cellKey, cellIdx + 1);

  const slotWidth = (laneTo - laneFrom) / cellCount;
  const angleDeg = laneFrom + slotWidth * (cellIdx + 0.5);
  const radialJitter = cellCount > 1 ? (cellIdx - (cellCount - 1) / 2) * RADIAL_STAGGER : 0;
  const radiusFrac = (RING_BOUNDS[ringIdx] + RING_BOUNDS[ringIdx + 1]) / 2 + radialJitter;

  return { name: d[NAME], sectorIdx, ringIdx, angleDeg, radiusFrac, cellIdx, cellCount, order: i };
});

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Custom chrome + marks plugin --------------------------------------------
// Chart.js has no built-in "rings x sectors" chart type; this plugin draws the
// radar face natively on the chart's own canvas via the core Plugin API (no
// external plugin package, no other charting library). The chart's real
// datasets below only exist to drive the legend swatches.
const innovationRadar = {
  id: "innovationRadar",
  afterDraw(chart) {
    const { ctx, chartArea } = chart;
    const side = Math.min(chartArea.width, chartArea.height);
    const cx = chartArea.left + chartArea.width / 2;
    const cy = chartArea.top + chartArea.height / 2;
    const R = side * 0.36;

    const toRad = (deg) => (deg * Math.PI) / 180;
    const at = (deg, r) => ({ x: cx + r * Math.cos(toRad(deg)), y: cy + r * Math.sin(toRad(deg)) });

    // Ring fills (subtle alternating bands)
    ctx.save();
    for (let i = RING_BOUNDS.length - 1; i > 0; i--) {
      if (i % 2 !== 0) continue;
      const rOuter = R * RING_BOUNDS[i];
      const rInner = R * RING_BOUNDS[i - 1];
      ctx.beginPath();
      ctx.arc(cx, cy, rOuter, 0, Math.PI * 2);
      ctx.arc(cx, cy, rInner, 0, Math.PI * 2, true);
      ctx.fillStyle = t.grid;
      ctx.globalAlpha = 0.6;
      ctx.fill("evenodd");
    }
    ctx.restore();

    // Ring boundary circles
    ctx.save();
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1.5;
    for (let i = 0; i < RING_BOUNDS.length; i++) {
      ctx.beginPath();
      ctx.arc(cx, cy, R * RING_BOUNDS[i] || 0.001, 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.restore();

    // Sector divider spokes
    ctx.save();
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1.5;
    for (let k = 0; k <= SECTORS.length; k++) {
      const deg = SECTOR_START_DEG + k * SECTOR_WIDTH_DEG;
      const outer = at(deg, R);
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(outer.x, outer.y);
      ctx.stroke();
    }
    ctx.restore();

    // Sector header labels along the outer edge
    ctx.save();
    ctx.font = `600 15px ${FONT}`;
    ctx.textBaseline = "middle";
    SECTORS.forEach((name, idx) => {
      const mid = SECTOR_START_DEG + (idx + 0.5) * SECTOR_WIDTH_DEG;
      const pos = at(mid, R * 1.1);
      const dx = Math.cos(toRad(mid));
      const dy = Math.sin(toRad(mid));
      ctx.textAlign = dx > 0.3 ? "left" : dx < -0.3 ? "right" : "center";
      ctx.textBaseline = dy > 0.3 ? "top" : dy < -0.3 ? "bottom" : "middle";
      ctx.fillStyle = t.palette[idx];
      ctx.fillText(name, pos.x, pos.y);
    });
    ctx.restore();

    // Ring labels, stacked in the top gap
    ctx.save();
    ctx.font = `500 13px ${FONT}`;
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    RINGS.forEach((name, idx) => {
      const r = (R * (RING_BOUNDS[idx] + RING_BOUNDS[idx + 1])) / 2;
      const pos = at(-90, r);
      ctx.fillText(name, pos.x, pos.y);
    });
    ctx.restore();

    // Item markers + labels
    PLACED.forEach((d) => {
      const p = at(d.angleDeg, R * d.radiusFrac);
      const color = t.palette[d.sectorIdx];
      const mr = 9;

      ctx.save();
      ctx.fillStyle = color;
      ctx.strokeStyle = t.pageBg;
      ctx.lineWidth = 1.5;
      ctx.beginPath();
      const shape = SECTOR_SHAPES[d.sectorIdx % SECTOR_SHAPES.length];
      if (shape === "circle") {
        ctx.arc(p.x, p.y, mr, 0, Math.PI * 2);
      } else if (shape === "triangle") {
        [-90, 150, 30].forEach((a, i) => {
          const rad = toRad(a);
          const vx = p.x + mr * 1.2 * Math.cos(rad);
          const vy = p.y + mr * 1.2 * Math.sin(rad);
          if (i === 0) ctx.moveTo(vx, vy);
          else ctx.lineTo(vx, vy);
        });
        ctx.closePath();
      } else if (shape === "rectRot") {
        [0, 90, 180, 270].forEach((a, i) => {
          const rad = toRad(a);
          const vx = p.x + mr * 1.15 * Math.cos(rad);
          const vy = p.y + mr * 1.15 * Math.sin(rad);
          if (i === 0) ctx.moveTo(vx, vy);
          else ctx.lineTo(vx, vy);
        });
        ctx.closePath();
      } else {
        const s = mr * 1.6;
        ctx.rect(p.x - s / 2, p.y - s / 2, s, s);
      }
      ctx.fill();
      ctx.stroke();
      ctx.restore();

      // Label: short diagonal offset, decoupled from the radial direction so
      // labels from neighbouring rings on near-horizontal sectors don't stack.
      // The horizontal gap clears the marker itself so the glyph never sits
      // on top of its own label. Same-cell neighbours (cellCount > 1) already
      // sit spread along the ring's tangent (the lane-subdivision direction);
      // pushing each label further along that *same* signed tangent vector
      // (rather than a fixed screen-axis guess) always reinforces that spread
      // instead of risking cancelling it out on sectors where the tangent
      // points the "wrong" way on screen.
      const dx = Math.cos(toRad(d.angleDeg));
      const labelGap = mr + 9;
      let lx = p.x + (dx >= 0 ? labelGap : -labelGap);
      let ly = p.y + (d.order % 2 === 0 ? -11 : 11);
      if (d.cellCount > 1) {
        const stackRank = d.cellIdx - (d.cellCount - 1) / 2;
        const rad = toRad(d.angleDeg);
        const tangentX = -Math.sin(rad);
        const tangentY = Math.cos(rad);
        const push = stackRank * 20;
        lx = p.x + (dx >= 0 ? labelGap : -labelGap) + tangentX * push;
        ly = p.y + tangentY * push;
      }
      ctx.save();
      ctx.font = `12px ${FONT}`;
      ctx.fillStyle = t.ink;
      ctx.textAlign = dx >= 0 ? "left" : "right";
      ctx.textBaseline = "middle";
      ctx.fillText(d.name, lx, ly);
      ctx.restore();
    });
  },
};

// --- Chart ---------------------------------------------------------------
// Real datasets carry no visible marks (pointRadius 0) — they exist only to
// drive the legend swatches; the radar face itself is drawn by the plugin.
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: SECTORS.map((name, idx) => ({
      label: name,
      data: [{ x: 0, y: 0 }],
      backgroundColor: t.palette[idx],
      borderColor: t.palette[idx],
      pointStyle: SECTOR_SHAPES[idx % SECTOR_SHAPES.length],
      pointRadius: 0,
      showLine: false,
    })),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 20, bottom: 10, left: 20 } },
    scales: {
      x: { min: -1.4, max: 1.4, display: false, grid: { display: false } },
      y: { min: -1.4, max: 1.4, display: false, grid: { display: false } },
    },
    plugins: {
      title: {
        display: true,
        text: "radar-innovation-timeline · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 16 },
      },
      legend: {
        position: "bottom",
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true, pointStyleWidth: 14 },
      },
      tooltip: { enabled: false },
    },
  },
  plugins: [innovationRadar],
});
