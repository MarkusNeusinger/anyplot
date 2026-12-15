// anyplot.ai
// radar-innovation-timeline: Innovation Radar with Time-Horizon Rings
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;
const FONT = "system-ui, -apple-system, 'Segoe UI', sans-serif";

// Constants
const SECTOR_SHAPES = ["circle", "triangle", "rectRot", "rect"]; // cycled per sector
const MARKER_RADIUS = 10;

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
// slightly within the ring band, so same-cell markers and labels stay apart.
const CELL_COUNTS = new Map();
data.forEach((d) => {
  const key = `${d[SECTOR]}|${d[RING]}`;
  CELL_COUNTS.set(key, (CELL_COUNTS.get(key) || 0) + 1);
});
const CELL_SEEN = new Map();
const RADIAL_STAGGER = 0.05; // fraction of R, per step away from the cell's mean radius

// Polar position of each item, converted to the scatter's x/y (radar radius = 1,
// screen angles run clockwise, so y is negated for the upward-positive axis).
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
  const rad = (angleDeg * Math.PI) / 180;

  return {
    name: d[NAME],
    sectorIdx,
    angleDeg,
    cellIdx,
    cellCount,
    order: i,
    x: radiusFrac * Math.cos(rad),
    y: -radiusFrac * Math.sin(rad),
  };
});

// Break a long name over two lines at the space nearest its middle.
const wrapAt = (text, maxLen) => {
  if (text.length <= maxLen) return [text];
  const spaces = [...text].map((c, i) => (c === " " ? i : -1)).filter((i) => i >= 0);
  if (!spaces.length) return [text];
  const cut = spaces.reduce((a, b) => (Math.abs(b - text.length / 2) < Math.abs(a - text.length / 2) ? b : a));
  return [text.slice(0, cut), text.slice(cut + 1)];
};

// Visible plot window in radar-radius units: room for sector headers at the
// sides and bottom, and for the ring names above the centre.
const HALF_WIDTH = 1.3;
const Y_TOP = 1.0;
const Y_BOTTOM = -1.1;

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chrome plugin ------------------------------------------------------------
// Chart.js has no built-in "rings x sectors" chart type. The scatter datasets
// carry every item (position, shape, colour); this plugin adds the radar face
// around them through the core Plugin API: ring bands, spokes, ring names,
// sector headers and the item names beside each dataset point.
const innovationRadar = {
  id: "innovationRadar",
  beforeDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const cx = scales.x.getPixelForValue(0);
    const cy = scales.y.getPixelForValue(0);
    const R = scales.x.getPixelForValue(1) - cx;
    const toRad = (deg) => (deg * Math.PI) / 180;
    const a0 = toRad(SECTOR_START_DEG);
    const a1 = toRad(SECTOR_START_DEG + SECTOR_SWEEP_DEG);
    const at = (deg, r) => ({ x: cx + r * Math.cos(toRad(deg)), y: cy + r * Math.sin(toRad(deg)) });

    // Ring fills: subtle alternating bands over the 270-degree sweep
    ctx.save();
    ctx.fillStyle = t.grid;
    ctx.globalAlpha = 0.6;
    for (let i = RING_BOUNDS.length - 1; i > 0; i--) {
      if (i % 2 !== 0) continue;
      ctx.beginPath();
      ctx.arc(cx, cy, R * RING_BOUNDS[i], a0, a1);
      ctx.arc(cx, cy, R * RING_BOUNDS[i - 1], a1, a0, true);
      ctx.closePath();
      ctx.fill();
    }
    ctx.restore();

    // Ring boundary arcs
    ctx.save();
    ctx.strokeStyle = t.grid;
    ctx.lineWidth = 1.5;
    for (let i = 1; i < RING_BOUNDS.length; i++) {
      ctx.beginPath();
      ctx.arc(cx, cy, R * RING_BOUNDS[i], a0, a1);
      ctx.stroke();
    }
    // Sector divider spokes (the two outer ones close the open quarter)
    for (let k = 0; k <= SECTORS.length; k++) {
      const outer = at(SECTOR_START_DEG + k * SECTOR_WIDTH_DEG, R);
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(outer.x, outer.y);
      ctx.stroke();
    }
    ctx.restore();

    // Ring names, stacked in the open quarter above the centre
    ctx.save();
    ctx.font = `500 14px ${FONT}`;
    ctx.fillStyle = t.inkSoft;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    RINGS.forEach((name, idx) => {
      const pos = at(-90, R * RING_MID[idx]);
      ctx.fillText(name, pos.x, pos.y);
    });
    ctx.restore();
  },
  afterDatasetsDraw(chart) {
    const { ctx, scales } = chart;
    const cx = scales.x.getPixelForValue(0);
    const cy = scales.y.getPixelForValue(0);
    const R = scales.x.getPixelForValue(1) - cx;
    const toRad = (deg) => (deg * Math.PI) / 180;

    // Sector headers along the outer edge, in the sector colour
    ctx.save();
    ctx.font = `700 16px ${FONT}`;
    SECTORS.forEach((name, idx) => {
      const mid = SECTOR_START_DEG + (idx + 0.5) * SECTOR_WIDTH_DEG;
      const dx = Math.cos(toRad(mid));
      const dy = Math.sin(toRad(mid));
      const lines = wrapAt(name, 12);
      const x = cx + R * 1.06 * dx;
      const y0 = cy + R * 1.06 * dy;
      ctx.textAlign = dx > 0.3 ? "left" : dx < -0.3 ? "right" : "center";
      ctx.textBaseline = "middle";
      ctx.fillStyle = t.palette[idx];
      const lineH = 20;
      const top = dy > 0.3 ? y0 + lineH / 2 : dy < -0.3 ? y0 - (lines.length - 0.5) * lineH : y0 - ((lines.length - 1) * lineH) / 2;
      lines.forEach((line, li) => ctx.fillText(line, x, top + li * lineH));
    });
    ctx.restore();

    // Item names beside each dataset point
    ctx.save();
    ctx.font = `14px ${FONT}`;
    ctx.fillStyle = t.ink;
    ctx.textBaseline = "middle";
    PLACED.forEach((d) => {
      const el = chart.getDatasetMeta(d.sectorIdx).data[d.pointIdx];
      const dx = Math.cos(toRad(d.angleDeg));
      const labelGap = MARKER_RADIUS + 8;
      // Labels sit on the outward side; every other item of a shared cell
      // flips to the inward side so neighbouring labels never share a row.
      const side = (dx >= 0 ? 1 : -1) * (d.cellCount > 1 && d.cellIdx % 2 === 0 ? -1 : 1);
      const lx = el.x + side * labelGap;
      let ly = el.y + (d.order % 2 === 0 ? -12 : 12);
      if (d.cellCount > 1) {
        const stackRank = d.cellIdx - (d.cellCount - 1) / 2;
        ly = el.y + Math.cos(toRad(d.angleDeg)) * stackRank * 24;
      }
      const lines = wrapAt(d.name, 20);
      ctx.textAlign = side > 0 ? "left" : "right";
      lines.forEach((line, li) => ctx.fillText(line, lx, ly + (li - (lines.length - 1) / 2) * 17));
    });
    ctx.restore();
  },
};

// --- Chart ---------------------------------------------------------------
// One scatter dataset per sector: colour and marker shape encode the sector,
// the page-coloured outline separates each marker from the ring bands.
const sectorPoints = SECTORS.map(() => []);
PLACED.forEach((d) => {
  d.pointIdx = sectorPoints[d.sectorIdx].length;
  sectorPoints[d.sectorIdx].push({ x: d.x, y: d.y });
});

const chart = new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: SECTORS.map((name, idx) => ({
      label: name,
      data: sectorPoints[idx],
      backgroundColor: t.palette[idx],
      borderColor: t.pageBg,
      borderWidth: 1.5,
      pointStyle: SECTOR_SHAPES[idx % SECTOR_SHAPES.length],
      pointRadius: MARKER_RADIUS,
      pointHoverRadius: MARKER_RADIUS + 2,
    })),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 10, right: 20, bottom: 10, left: 20 } },
    scales: {
      x: { min: -HALF_WIDTH, max: HALF_WIDTH, display: false, grid: { display: false } },
      y: { min: Y_BOTTOM, max: Y_TOP, display: false, grid: { display: false } },
    },
    plugins: {
      title: {
        display: true,
        text: "radar-innovation-timeline · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 8 },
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

// Once the layout is known, give both axes the same pixels per data unit so
// the rings are circles, then re-fit the window around the radar.
const { chartArea } = chart;
const unit = Math.min(chartArea.width / (2 * HALF_WIDTH), chartArea.height / (Y_TOP - Y_BOTTOM));
const halfX = chartArea.width / (2 * unit);
const halfY = chartArea.height / (2 * unit);
const midY = (Y_TOP + Y_BOTTOM) / 2;
Object.assign(chart.options.scales.x, { min: -halfX, max: halfX });
Object.assign(chart.options.scales.y, { min: midY - halfY, max: midY + halfY });
chart.update("none");
