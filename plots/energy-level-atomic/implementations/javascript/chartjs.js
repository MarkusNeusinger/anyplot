// anyplot.ai
// energy-level-atomic: Atomic Energy Level Diagram
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Updated: 2026-08-25

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const LEVEL = "Level"; // role: level
const ENERGY = "Energy (eV)"; // role: energy
const TRANSITION_TO = "Transition to"; // role: transition_to
const WAVELENGTH = "Wavelength (nm)"; // role: wavelength

// Data: hydrogen atom, one row per transition (a level with none has null)
const data = [
  { [LEVEL]: "n = 2", [ENERGY]: -3.4, [TRANSITION_TO]: "n = 1 (1s)", [WAVELENGTH]: 121.6 },
  { [LEVEL]: "n = 3", [ENERGY]: -1.51, [TRANSITION_TO]: "n = 1 (1s)", [WAVELENGTH]: 102.6 },
  { [LEVEL]: "n = 4", [ENERGY]: -0.85, [TRANSITION_TO]: "n = 1 (1s)", [WAVELENGTH]: 97.3 },
  { [LEVEL]: "n = 3", [ENERGY]: -1.51, [TRANSITION_TO]: "n = 2", [WAVELENGTH]: 656.3 },
  { [LEVEL]: "n = 4", [ENERGY]: -0.85, [TRANSITION_TO]: "n = 2", [WAVELENGTH]: 486.1 },
  { [LEVEL]: "n = 5", [ENERGY]: -0.54, [TRANSITION_TO]: "n = 2", [WAVELENGTH]: 434.0 },
  { [LEVEL]: "n = 1 (1s)", [ENERGY]: -13.6, [TRANSITION_TO]: "n = 3", [WAVELENGTH]: 102.6 },
  { [LEVEL]: "n = 6", [ENERGY]: -0.38, [TRANSITION_TO]: null, [WAVELENGTH]: null },
];

// Plot: levels (one per distinct label, lowest first) and transitions from data
const ionizationEnergy = 0;
const levels = [...new Map(data.filter((d) => d[ENERGY] != null).map((d) => [d[LEVEL], d[ENERGY]]))]
  .map(([label, energy]) => ({ label, energy }))
  .sort((a, b) => a.energy - b.energy);
const energyOf = new Map(levels.map((lvl) => [lvl.label, lvl.energy]));
const transitions = data
  .filter((d) => d[TRANSITION_TO] != null && energyOf.has(d[LEVEL]) && energyOf.has(d[TRANSITION_TO]))
  .map((d) => ({ from: d[LEVEL], to: d[TRANSITION_TO], wavelengthNm: d[WAVELENGTH] }));

// Levels converge toward the ionization limit as n grows, so a linear energy
// axis crowds the upper levels into an unreadable sliver. Compress |E| with a
// power law (exponent < 1 spreads them apart, preserves ordering) and show
// the real eV values as ticks and as labels on each line.
const COMPRESSION = 0.35;
const toPlotY = (energyEv) => (energyEv === 0 ? 0 : -Math.pow(Math.abs(energyEv), COMPRESSION));
const TICK_EV = [0, -0.5, -1, -2, -5, -10];

const deltaEs = transitions.map((tr) => Math.abs(energyOf.get(tr.from) - energyOf.get(tr.to)));
const minDelta = Math.min(...deltaEs);
const maxDelta = Math.max(...deltaEs);

// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// Layout (x is a 0-1 layout axis, not a data quantity)
const LEVEL_X0 = 0.05;
const LEVEL_X1 = 0.36;
const ARROW_X0 = 0.56;
const ARROW_X1 = 0.95;

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Each energy level is a short horizontal line segment
const levelDatasets = levels.map((lvl) => ({
  label: lvl.label,
  data: [
    { x: LEVEL_X0, y: toPlotY(lvl.energy) },
    { x: LEVEL_X1, y: toPlotY(lvl.energy) },
  ],
  borderColor: t.inkSoft,
  borderWidth: 4,
  pointRadius: 0,
  showLine: true,
}));

// drawArrow points from (x, yStartPx) to (x, yEndPx); the arrowhead lands at
// the end, so one helper draws both downward (emission) and upward
// (absorption) arrows depending on which pixel coordinate is larger.
const drawArrow = (ctx, x, yStartPx, yEndPx, color) => {
  const headLen = 16;
  const headWidth = 12;
  const dir = yEndPx >= yStartPx ? 1 : -1;
  const shaftEndPx = yEndPx - dir * headLen;
  ctx.strokeStyle = color;
  ctx.fillStyle = color;
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(x, yStartPx);
  ctx.lineTo(x, shaftEndPx);
  ctx.stroke();
  ctx.beginPath();
  ctx.moveTo(x - headWidth / 2, shaftEndPx);
  ctx.lineTo(x + headWidth / 2, shaftEndPx);
  ctx.lineTo(x, yEndPx);
  ctx.closePath();
  ctx.fill();
};

// Dashed line whose dash+gap period is rescaled to divide evenly into the
// segment length, so the pattern ends on a full dash instead of a stray stub.
const drawEvenDashedLine = (ctx, x0Px, x1Px, yPx, color, dashLen, gapLen, lineWidth) => {
  const totalPx = x1Px - x0Px;
  const period = dashLen + gapLen;
  const periods = Math.max(1, Math.round(totalPx / period));
  const scale = totalPx / (period * periods);
  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = lineWidth;
  ctx.setLineDash([dashLen * scale, gapLen * scale]);
  ctx.beginPath();
  ctx.moveTo(x0Px, yPx);
  ctx.lineTo(x1Px, yPx);
  ctx.stroke();
  ctx.restore();
};

// Custom plugin: ionization line, level labels, transition arrows colored by
// transition energy (wavelength-ordered) on the Imprint marks ramp
const energyDiagramPlugin = {
  id: "energyDiagram",
  afterDraw(chart) {
    const { ctx, scales } = chart;
    const xScale = scales.x;
    const yScale = scales.y;
    ctx.save();

    drawEvenDashedLine(
      ctx,
      xScale.getPixelForValue(LEVEL_X0),
      xScale.getPixelForValue(LEVEL_X1),
      yScale.getPixelForValue(toPlotY(ionizationEnergy)),
      t.ink,
      10,
      6,
      2,
    );

    ctx.font = "16px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    const labelX = xScale.getPixelForValue(LEVEL_X1) + 16;
    levels.forEach((lvl) => {
      ctx.fillStyle = t.ink;
      ctx.fillText(
        `${lvl.label}   ${lvl.energy.toFixed(2)} eV`,
        labelX,
        yScale.getPixelForValue(toPlotY(lvl.energy)),
      );
    });
    ctx.font = "14px sans-serif";
    ctx.fillStyle = t.inkSoft;
    ctx.textBaseline = "bottom";
    ctx.fillText(
      "Ionization limit   0.00 eV",
      labelX,
      yScale.getPixelForValue(toPlotY(ionizationEnergy)) - 6,
    );

    // Arrow direction follows from -> to: downward for emission, upward for absorption
    const step = transitions.length > 1 ? (ARROW_X1 - ARROW_X0) / (transitions.length - 1) : 0;
    transitions.forEach((tr, i) => {
      const xPx = xScale.getPixelForValue(ARROW_X0 + i * step);
      const fromEnergy = energyOf.get(tr.from);
      const toEnergy = energyOf.get(tr.to);
      const yStartPx = yScale.getPixelForValue(toPlotY(fromEnergy));
      const yEndPx = yScale.getPixelForValue(toPlotY(toEnergy));
      const frac = maxDelta > minDelta ? (Math.abs(fromEnergy - toEnergy) - minDelta) / (maxDelta - minDelta) : 0;
      drawArrow(ctx, xPx, yStartPx, yEndPx, rampAt(t.seqMarks, frac));

      ctx.save();
      ctx.translate(xPx + 16, (yStartPx + yEndPx) / 2);
      ctx.rotate(-Math.PI / 2);
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.font = "16px sans-serif";
      ctx.fillStyle = t.inkSoft;
      ctx.fillText(tr.wavelengthNm == null ? `${tr.from} → ${tr.to}` : `${tr.from} → ${tr.to} · ${tr.wavelengthNm} nm`, 0, 0);
      ctx.restore();
    });

    ctx.restore();
  },
};

const title = "energy-level-atomic · javascript · chartjs · anyplot.ai";

new Chart(canvas, {
  type: "line",
  data: { datasets: levelDatasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 20, right: 210, bottom: 10, left: 10 } },
    plugins: {
      title: { display: true, text: title, color: t.ink, font: { size: 22 } },
      legend: { display: false },
    },
    scales: {
      x: { type: "linear", min: 0, max: 1, display: false },
      y: {
        type: "linear",
        min: toPlotY(Math.min(...levels.map((lvl) => lvl.energy)) * 1.14),
        max: toPlotY(ionizationEnergy) + 0.35,
        title: { display: true, text: "Energy (eV, nonlinear scale)", color: t.ink, font: { size: 18 } },
        afterBuildTicks: (scale) => {
          scale.ticks = TICK_EV.map((ev) => ({ value: toPlotY(ev), label: ev.toFixed(1) }));
        },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v, i, ticks) => ticks[i].label },
        grid: { display: false },
        border: { display: true, color: t.inkSoft },
      },
    },
  },
  plugins: [energyDiagramPlugin],
});
