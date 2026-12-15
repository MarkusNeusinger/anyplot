// anyplot.ai
// phase-diagram: Phase Diagram (State Space Plot)
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-09-05

const t = window.ANYPLOT_TOKENS;

// Constants
const EQUILIBRIUM = [0, 0]; // the stable fixed point of a damped oscillator
const SEGMENTS = 10; // opacity steps of the time-fading trail

// Columns: set these to your data's column names
const RUN = "Initial condition"; // role: extra
const THETA = "Angular Displacement θ (rad)"; // role: x
const THETA_DOT = "Angular Velocity dθ/dt (rad/s)"; // role: dx_dt

// Data: replace this block with your own records, one object per row, in time order
// Damped pendulum θ'' + 2·ζ·ω·θ' + ω²·θ = 0, integrated with RK4 from four
// initial conditions so every trajectory spirals deterministically to the origin.
const data = (() => {
  const OMEGA = 1.6; // natural frequency (rad/s)
  const ZETA = 0.18; // damping ratio (underdamped -> spiral)
  const DT = 0.02;
  const STEPS = 700;
  const derivative = (theta, velocity) => [velocity, -2 * ZETA * OMEGA * velocity - OMEGA * OMEGA * theta];
  const runs = [
    { theta0: 1.2, velocity0: 0.0, label: "Released from 1.2 rad" },
    { theta0: -1.0, velocity0: 1.4, label: "Pushed at −1.0 rad" },
    { theta0: 0.3, velocity0: 2.2, label: "Flicked at 0.3 rad" },
    { theta0: -1.5, velocity0: -1.1, label: "Pushed at −1.5 rad" },
  ];
  const rows = [];
  for (const run of runs) {
    let theta = run.theta0;
    let velocity = run.velocity0;
    for (let i = 0; i <= STEPS; i++) {
      rows.push({ [RUN]: run.label, [THETA]: theta, [THETA_DOT]: velocity });
      const [k1t, k1o] = derivative(theta, velocity);
      const [k2t, k2o] = derivative(theta + (DT / 2) * k1t, velocity + (DT / 2) * k1o);
      const [k3t, k3o] = derivative(theta + (DT / 2) * k2t, velocity + (DT / 2) * k2o);
      const [k4t, k4o] = derivative(theta + DT * k3t, velocity + DT * k3o);
      theta += (DT / 6) * (k1t + 2 * k2t + 2 * k3t + k4t);
      velocity += (DT / 6) * (k1o + 2 * k2o + 2 * k3o + k4o);
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const runNames = [...new Set(data.map((d) => d[RUN]))];
const trajectories = runNames.map((name) => ({
  name,
  points: data.filter((d) => d[RUN] === name && d[THETA] != null && d[THETA_DOT] != null).map((d) => [d[THETA], d[THETA_DOT]]),
}));

function hexToRgba(hex, alpha) {
  const h = hex.replace("#", "");
  const r = parseInt(h.substring(0, 2), 16);
  const g = parseInt(h.substring(2, 4), 16);
  const b = parseInt(h.substring(4, 6), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// Each trajectory is drawn as a run of short line segments whose opacity rises
// from faint (t=0, far from equilibrium) to solid (final points, at rest) —
// a time-evolution cue that follows the actual path order, unlike a bounding-box
// SVG gradient which would fade by spatial position instead of by time.
function fadedTrailSegments(traj, baseColor) {
  const pts = traj.points;
  const segLen = Math.ceil(pts.length / SEGMENTS);
  const segments = [];
  for (let s = 0; s < SEGMENTS; s++) {
    const start = s * segLen;
    if (start >= pts.length - 1) break;
    const end = Math.min(pts.length - 1, start + segLen);
    const alpha = 0.22 + (0.78 * s) / (SEGMENTS - 1);
    segments.push({
      name: traj.name,
      type: "line",
      data: pts.slice(start, end + 1),
      color: hexToRgba(baseColor, alpha),
      lineWidth: 2.5,
      marker: { enabled: false },
      showInLegend: s === SEGMENTS - 1,
    });
  }
  return segments;
}

// --- Chart -------------------------------------------------------------------
Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "phase-diagram · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Damped pendulum: four initial conditions spiraling into the same equilibrium",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    title: { text: THETA, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [{ value: 0, color: t.inkSoft, width: 1, zIndex: 2 }],
  },
  yAxis: {
    title: { text: THETA_DOT, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    gridLineWidth: 1,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotLines: [{ value: 0, color: t.inkSoft, width: 1, zIndex: 2 }],
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    headerFormat: "<b>{series.name}</b><br/>",
    pointFormat: "θ = {point.x:.2f} rad, dθ/dt = {point.y:.2f} rad/s",
  },
  plotOptions: {
    series: { animation: false },
  },
  series: [
    {
      name: "Equilibrium halo",
      type: "scatter",
      data: [EQUILIBRIUM],
      color: hexToRgba(t.ink, 0.08),
      marker: { symbol: "circle", radius: 34, lineWidth: 0 },
      enableMouseTracking: false,
      showInLegend: false,
      zIndex: 0,
    },
    ...trajectories.flatMap((traj, i) => fadedTrailSegments(traj, t.palette[i % t.palette.length])),
    ...trajectories.map((traj, i) => ({
      name: `${traj.name} start`,
      type: "scatter",
      data: [traj.points[0]],
      color: t.palette[i % t.palette.length],
      marker: { symbol: "circle", radius: 6, lineWidth: 1.5, lineColor: t.pageBg },
      enableMouseTracking: false,
      showInLegend: false,
      zIndex: 4,
    })),
    {
      name: "Equilibrium",
      type: "scatter",
      data: [EQUILIBRIUM],
      color: t.ink,
      marker: { symbol: "diamond", radius: 8, lineWidth: 1.5, lineColor: t.pageBg },
      zIndex: 5,
    },
  ],
});
