// anyplot.ai
// phase-diagram: Phase Diagram (State Space Plot)
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Physics constants of the damped pendulum
const omega0 = 1.5;
const dt = 0.02;

// d(theta)/dt = omega
// d(omega)/dt = -2*zeta*omega0*omega - omega0^2*sin(theta)
function derivatives(theta, omega, zeta) {
  return [omega, -2 * zeta * omega0 * omega - omega0 * omega0 * Math.sin(theta)];
}

// Run each trajectory for ~5 damping time-constants so lightly-damped
// (slow-converging) and heavily-damped (fast-converging) cases both settle
// near the equilibrium visually. Clamped to the spec's 200-2000 point guidance.
function stepsFor(zeta) {
  const timeConstant = 1 / (zeta * omega0);
  return Math.min(2000, Math.max(200, Math.round((5 * timeConstant) / dt)));
}

// Columns: set these to your data's column names
const TRAJECTORY = "Initial condition"; // one trajectory per initial condition
const POSITION = "Position θ (rad)"; // role: x
const VELOCITY = "Angular velocity dθ/dt (rad/s)"; // role: dx_dt

// Data: damped pendulum, RK4 integration with fixed dt (fully deterministic),
// one block of rows (trajectory, theta, omega) in time order.
const initialConditions = [
  { theta0: 2.6, omegaStart: 0.0, zeta: 0.15, label: "θ₀ = 2.6 rad, ω₀ = 0, ζ = 0.15" },
  { theta0: -2.4, omegaStart: 1.6, zeta: 0.05, label: "θ₀ = -2.4 rad, ω₀ = 1.6, ζ = 0.05" },
  { theta0: 1.0, omegaStart: -2.0, zeta: 0.4, label: "θ₀ = 1.0 rad, ω₀ = -2.0, ζ = 0.4" },
];
const data = initialConditions.flatMap((ic) => {
  let theta = ic.theta0;
  let omega = ic.omegaStart;
  const rows = [{ [TRAJECTORY]: ic.label, [POSITION]: theta, [VELOCITY]: omega }];
  const steps = stepsFor(ic.zeta);
  for (let i = 0; i < steps; i++) {
    const [k1t, k1o] = derivatives(theta, omega, ic.zeta);
    const [k2t, k2o] = derivatives(theta + (dt / 2) * k1t, omega + (dt / 2) * k1o, ic.zeta);
    const [k3t, k3o] = derivatives(theta + (dt / 2) * k2t, omega + (dt / 2) * k2o, ic.zeta);
    const [k4t, k4o] = derivatives(theta + dt * k3t, omega + dt * k3o, ic.zeta);
    theta += (dt / 6) * (k1t + 2 * k2t + 2 * k3t + k4t);
    omega += (dt / 6) * (k1o + 2 * k2o + 2 * k3o + k4o);
    rows.push({ [TRAJECTORY]: ic.label, [POSITION]: theta, [VELOCITY]: omega });
  }
  return rows;
});

// Plot: reads only data and the constants above
const groups = [...new Set(data.map((d) => d[TRAJECTORY]))];
const trajectories = groups.map((label, i) => ({
  color: t.palette[Math.min(i, t.palette.length - 1)],
  label,
  points: data.filter((d) => d[TRAJECTORY] === label).map((d) => ({ x: d[POSITION], y: d[VELOCITY] })),
}));

// Square, symmetric axes sized to the data with a little headroom
const extent = Math.max(...data.map((d) => Math.max(Math.abs(d[POSITION]), Math.abs(d[VELOCITY]))));
const limit = Math.ceil(extent * 1.08 * 5) / 5;

// Convert a hex color to rgba() with a given alpha, so each trajectory's
// segments can fade in from faint (start) to fully opaque (equilibrium) as a
// time-direction cue, without changing hue between light/dark themes.
function withAlpha(hex, alpha) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

// --- Mount -------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Datasets ------------------------------------------------------------
const trajectoryDatasets = trajectories.map((traj) => ({
  label: traj.label,
  data: traj.points,
  showLine: true,
  borderColor: traj.color,
  pointStyle: "line",
  borderWidth: 3,
  pointRadius: 0,
  tension: 0,
  segment: {
    // Fade each segment in from 50% to 100% opacity along the trajectory so
    // the flow direction toward the equilibrium is visible at a glance.
    borderColor: (ctx) => {
      const progress = ctx.p0DataIndex / (traj.points.length - 1);
      return withAlpha(traj.color, 0.5 + 0.5 * progress);
    },
  },
}));

const startDatasets = trajectories.map((traj) => ({
  label: "",
  data: [traj.points[0]],
  showLine: false,
  pointStyle: "circle",
  pointRadius: 8,
  backgroundColor: traj.color,
  borderColor: t.pageBg,
  borderWidth: 2,
}));

const equilibriumDataset = {
  label: "Equilibrium (θ=0, ω=0)",
  data: [{ x: 0, y: 0 }],
  showLine: false,
  pointStyle: "crossRot",
  pointRadius: 12,
  borderWidth: 3,
  order: -1, // lower order is drawn on top, so the marker stays visible where the spirals converge
  backgroundColor: t.ink,
  borderColor: t.ink,
};

// --- Chart -----------------------------------------------------------------
new Chart(canvas, {
  type: "scatter",
  data: {
    datasets: [...trajectoryDatasets, ...startDatasets, equilibriumDataset],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "phase-diagram · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
      },
      subtitle: {
        display: true,
        text: "Line fades from faint (start) to solid (later in time)",
        color: t.inkSoft,
        font: { size: 16 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          filter: (item) => item.text !== "",
        },
      },
    },
    scales: {
      x: {
        min: -limit,
        max: limit,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: POSITION, color: t.ink, font: { size: 16 } },
      },
      y: {
        min: -limit,
        max: limit,
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: VELOCITY, color: t.ink, font: { size: 16 } },
      },
    },
  },
});
