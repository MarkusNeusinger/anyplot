// anyplot.ai
// curve-hype-maturity: Technology Hype Curve with Maturity Phases
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Created: 2026-12-25
//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;
const MUTED = t.theme === "light" ? "#6B6A63" : "#A8A79F";

// Constants: the curve, its phases and the ordered year classes hold for any data
const PHASES = ["Trigger", "Peak", "Trough", "Recovery", "Plateau"];
const PHASE_LIMITS = [0.11, 0.27, 0.44, 0.72]; // limits between the five phases on the 0..1 time axis
const YEAR_CLASSES = ["Under 2 years", "2 to 5 years", "5 to 10 years", "Over 10 years"];
const CLASS_SHAPES = ["circle", "triangle", "rect", "rectRot", "star", "crossRot", "rectRounded", "cross"];
// a narrow bell for the peak on top of a slow logistic rise to the plateau
const hype = (x) => 0.04 + 0.82 * Math.exp(-(((x - 0.19) / 0.07) ** 2)) + 0.52 / (1 + Math.exp(-(x - 0.56) / 0.09));

// Columns: set these to your data's column names
const TECHNOLOGY = "Technology"; // role: technology
const POSITION = "Position along the curve"; // role: position
const YEARS = "Years to plateau"; // role: years_to_plateau

// Data: replace this block with your own records, one object per row
const data = [
  { [TECHNOLOGY]: "Nanorobot drug delivery", [POSITION]: 0.035, [YEARS]: "Over 10 years" },
  { [TECHNOLOGY]: "Brain-computer implants", [POSITION]: 0.08, [YEARS]: "Over 10 years" },
  { [TECHNOLOGY]: "Generative AI clinical notes", [POSITION]: 0.15, [YEARS]: "2 to 5 years" },
  { [TECHNOLOGY]: "mRNA cancer vaccines", [POSITION]: 0.19, [YEARS]: "5 to 10 years" },
  { [TECHNOLOGY]: "Digital twins of patients", [POSITION]: 0.225, [YEARS]: "Over 10 years" },
  { [TECHNOLOGY]: "Organ-on-a-chip testing", [POSITION]: 0.25, [YEARS]: "5 to 10 years" },
  { [TECHNOLOGY]: "Blockchain health records", [POSITION]: 0.295, [YEARS]: "5 to 10 years" },
  { [TECHNOLOGY]: "Prescription therapy apps", [POSITION]: 0.345, [YEARS]: "2 to 5 years" },
  { [TECHNOLOGY]: "Consumer DNA risk scores", [POSITION]: 0.405, [YEARS]: "5 to 10 years" },
  { [TECHNOLOGY]: "Remote patient monitoring", [POSITION]: 0.5, [YEARS]: "2 to 5 years" },
  { [TECHNOLOGY]: "AI radiology triage", [POSITION]: 0.58, [YEARS]: "Under 2 years" },
  { [TECHNOLOGY]: "Robot-assisted surgery", [POSITION]: 0.66, [YEARS]: "2 to 5 years" },
  { [TECHNOLOGY]: "Telehealth video visits", [POSITION]: 0.8, [YEARS]: "Under 2 years" },
  { [TECHNOLOGY]: "Home pulse oximetry", [POSITION]: 0.92, [YEARS]: "Under 2 years" },
];

// Plot: reads only data and the constants above
// rampAt: the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

const placed = data.filter((d) => Number.isFinite(d[POSITION]));
const extraClasses = [...new Set(placed.map((d) => d[YEARS]).filter((c) => c != null && !YEAR_CLASSES.includes(c)))];
const classes = [...YEAR_CLASSES, ...extraClasses];
const classColor = classes.map((_, i) => rampAt(t.seqMarks, i / Math.max(1, classes.length - 1)));

const xMax = Math.max(1, ...placed.map((d) => d[POSITION]));
const curve = Array.from({ length: 401 }, (_, i) => ({ x: (i / 400) * xMax, y: hype((i / 400) * xMax) }));
const yMax = Math.max(...curve.map((p) => p.y)) * 1.12;
const yMin = -yMax * 0.07; // headroom below the curve's start so a name can sit under its marker
const bounds = [0, ...PHASE_LIMITS, xMax];
const phaseCenters = PHASES.map((_, i) => (bounds[i] + bounds[i + 1]) / 2);
const MARKER_R = 11;

const classDatasets = classes.map((cls, i) => ({
  label: cls,
  isClass: true,
  type: "scatter",
  data: placed.filter((d) => d[YEARS] === cls).map((d) => ({ x: d[POSITION], y: hype(d[POSITION]), name: d[TECHNOLOGY] ?? "" })),
  pointStyle: CLASS_SHAPES[i],
  backgroundColor: classColor[i],
  borderColor: t.pageBg,
  borderWidth: 2,
  // circles fill their radius; the angular shapes need a larger one to look the same size
  pointRadius: CLASS_SHAPES[i] === "circle" ? MARKER_R : MARKER_R * 1.25,
  pointHoverRadius: MARKER_R * 1.4,
  order: 1,
}));
const phaseLineDatasets = PHASE_LIMITS.map((lim) => ({
  label: "phase limit",
  type: "line",
  data: [{ x: lim, y: yMin }, { x: lim, y: yMax }],
  borderColor: MUTED,
  borderWidth: 1.2,
  pointRadius: 0,
  pointHoverRadius: 0,
  order: 3,
}));

// Labels: each name is placed at the first free spot around its marker, tried on the side with room first
const ruleText = "Positions are illustrative assessments";
const segmentsCross = (a, b, c, d) => {
  const cross = (p, q, r) => (q.x - p.x) * (r.y - p.y) - (q.y - p.y) * (r.x - p.x);
  return cross(a, b, c) * cross(a, b, d) < 0 && cross(c, d, a) * cross(c, d, b) < 0;
};
const labelPlugin = {
  id: "hypeLabels",
  afterDatasetsDraw(chart) {
    const { ctx, chartArea: area, scales } = chart;
    const font = "15px sans-serif";
    ctx.save();
    ctx.font = "italic 14px sans-serif";
    const ruleBox = { x0: area.right - ctx.measureText(ruleText).width - 16, x1: area.right - 8, y0: area.bottom - 30, y1: area.bottom - 8 };
    ctx.fillStyle = MUTED;
    ctx.textAlign = "right";
    ctx.textBaseline = "bottom";
    ctx.fillText(ruleText, ruleBox.x1, ruleBox.y1);

    ctx.font = font;
    const marks = chart.data.datasets.flatMap((ds, i) => (ds.isClass && chart.isDatasetVisible(i) ? chart.getDatasetMeta(i).data.map((el, j) => ({ x: el.x, y: el.y, name: ds.data[j].name, pos: ds.data[j].x })) : []));
    const curvePx = curve.map((p) => ({ x: scales.x.getPixelForValue(p.x), y: scales.y.getPixelForValue(p.y) }));
    const limitsPx = PHASE_LIMITS.map((lim) => scales.x.getPixelForValue(lim));
    const boxes = [ruleBox];
    const distToBox = (b, p) => Math.hypot(Math.min(Math.max(p.x, b.x0), b.x1) - p.x, Math.min(Math.max(p.y, b.y0), b.y1) - p.y);
    const leaders = [];
    const hits = (b, pad) =>
      boxes.some((o) => b.x0 < o.x1 + pad && b.x1 > o.x0 - pad && b.y0 < o.y1 + pad && b.y1 > o.y0 - pad) ||
      marks.some((m) => m.x > b.x0 - MARKER_R - pad && m.x < b.x1 + MARKER_R + pad && m.y > b.y0 - MARKER_R - pad && m.y < b.y1 + MARKER_R + pad) ||
      curvePx.some((p) => p.x > b.x0 - pad && p.x < b.x1 + pad && p.y > b.y0 - pad && p.y < b.y1 + pad);

    marks.forEach((m) => {
      const words = String(m.name).split(" ");
      const oneLine = ctx.measureText(m.name).width;
      const cut = Math.ceil(words.length / 2);
      const lines = oneLine > 210 && words.length > 1 ? [words.slice(0, cut).join(" "), words.slice(cut).join(" ")] : [String(m.name)];
      const w = Math.max(...lines.map((l) => ctx.measureText(l).width));
      const h = lines.length * 18;
      const slope = hype(m.pos + 0.005) - hype(m.pos - 0.005);
      const side = slope > 0.01 ? -1 : slope < -0.01 ? 1 : 0;
      const dirs = side === 0 ? [[0, -1], [0, 1], [1, -1], [-1, -1], [1, 1], [-1, 1], [1, 0], [-1, 0]] : [[side, 0], [side, -1], [side, 1], [0, -1], [0, 1], [-side, -1], [-side, 1], [-side, 0]];
      let best = null;
      // pass 0: a name has every other marker at least twice as far from it as its own marker; pass 1 drops that rule
      for (const pass of [0, 1]) {
       for (const dist of [MARKER_R + 8, 34, 58, 86, 120, 160, 210]) {
        for (const [dx, dy] of dirs) {
          const cx = m.x + dx * (dist + (dx === 0 ? 0 : w / 2));
          const cy = m.y + dy * (dist + h / 2);
          const b = { x0: cx - w / 2, x1: cx + w / 2, y0: cy - h / 2, y1: cy + h / 2 };
          if (b.x0 < area.left + 4 || b.x1 > area.right - 4 || b.y0 < area.top + 4 || b.y1 > area.bottom - 4 || hits(b, 4)) continue;
          const edge = { x: Math.min(Math.max(m.x, b.x0), b.x1), y: Math.min(Math.max(m.y, b.y0), b.y1) };
          const gap = Math.hypot(edge.x - m.x, edge.y - m.y);
          const end = { x: edge.x - ((edge.x - m.x) / (gap || 1)) * 4, y: edge.y - ((edge.y - m.y) / (gap || 1)) * 4 };
          const tip = { x: m.x + ((end.x - m.x) / (gap || 1)) * (MARKER_R + 2), y: m.y + ((end.y - m.y) / (gap || 1)) * (MARKER_R + 2) };
          const leader = gap > MARKER_R + 14 ? [end, tip] : null;
          if (pass === 0 && marks.some((o) => o !== m && distToBox(b, o) < 2 * gap)) continue;
          if (leader && leaders.some(([a, c]) => segmentsCross(a, c, leader[0], leader[1]))) continue;
          if (leader && marks.some((o) => o !== m && Math.abs((leader[1].x - leader[0].x) * (o.y - leader[0].y) - (leader[1].y - leader[0].y) * (o.x - leader[0].x)) / Math.max(1, Math.hypot(leader[1].x - leader[0].x, leader[1].y - leader[0].y)) < MARKER_R + 2 && o.x > Math.min(leader[0].x, leader[1].x) - MARKER_R && o.x < Math.max(leader[0].x, leader[1].x) + MARKER_R && o.y > Math.min(leader[0].y, leader[1].y) - MARKER_R && o.y < Math.max(leader[0].y, leader[1].y) + MARKER_R)) continue;
          best = { b, leader };
          break;
        }
        if (best) break;
       }
       if (best) break;
      }
      if (!best) {
        const cx = m.x + (side || 1) * (MARKER_R + 8 + w / 2);
        best = { b: { x0: cx - w / 2, x1: cx + w / 2, y0: m.y - h / 2, y1: m.y + h / 2 }, leader: null };
      }
      boxes.push(best.b);
      // a small gap in every phase line that crosses the name
      ctx.fillStyle = t.pageBg;
      limitsPx.filter((lx) => lx > best.b.x0 - 4 && lx < best.b.x1 + 4).forEach((lx) => ctx.fillRect(lx - 5, best.b.y0 - 3, 10, best.b.y1 - best.b.y0 + 6));
      if (best.leader) {
        leaders.push(best.leader);
        ctx.strokeStyle = MUTED;
        ctx.lineWidth = 1.2;
        ctx.beginPath();
        ctx.moveTo(best.leader[0].x, best.leader[0].y);
        ctx.lineTo(best.leader[1].x, best.leader[1].y);
        ctx.stroke();
      }
      ctx.fillStyle = t.ink;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      lines.forEach((l, k) => ctx.fillText(l, (best.b.x0 + best.b.x1) / 2, best.b.y0 + 9 + k * 18));
    });
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const title = "Medical Technology Hype Curve · curve-hype-maturity · javascript · chartjs · anyplot.ai";
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [
      ...classDatasets,
      {
        label: "hype curve",
        type: "line",
        data: curve,
        borderColor: t.ink,
        borderWidth: 3.5,
        pointRadius: 0,
        pointHoverRadius: 0,
        tension: 0,
        order: 2,
      },
      ...phaseLineDatasets,
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { left: 16, right: 28, top: 8, bottom: 12 } },
    interaction: { mode: "nearest", intersect: true },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: Math.round((22 * 67) / title.length), weight: "600" }, padding: { top: 6, bottom: 10 } },
      legend: {
        position: "top",
        align: "end",
        title: { display: true, text: YEARS, color: t.ink, font: { size: 16, weight: "600" } },
        labels: {
          color: t.inkSoft,
          font: { size: 15 },
          usePointStyle: true,
          boxHeight: 12,
          padding: 18,
          filter: (item, chartData) => chartData.datasets[item.datasetIndex].isClass === true,
        },
      },
      tooltip: {
        filter: (item) => item.dataset.isClass === true,
        callbacks: { label: (item) => `${item.raw.name} (${item.dataset.label})` },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: 0,
        max: xMax,
        afterBuildTicks: (scale) => {
          scale.ticks = phaseCenters.map((value) => ({ value }));
        },
        ticks: { color: t.inkSoft, font: { size: 16 }, padding: 8, callback: (value, index) => PHASES[index] },
        grid: { display: false, drawTicks: false },
        border: { color: t.inkSoft, width: 1.5 },
        title: { display: true, text: "Time", color: t.ink, font: { size: 17 } },
      },
      y: {
        min: yMin,
        max: yMax,
        ticks: { display: false },
        grid: { display: false, drawTicks: false },
        border: { color: t.inkSoft, width: 1.5 },
        title: { display: true, text: "Expectations", color: t.ink, font: { size: 17 } },
      },
    },
  },
  plugins: [labelPlugin],
});
