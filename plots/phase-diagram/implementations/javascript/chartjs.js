// anyplot.ai
// phase-diagram: Phase Diagram (State Space Plot)
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Physics constants of the damped pendulum
const omega0 = 1.5;

// d(theta)/dt = omega
// d(omega)/dt = -2*zeta*omega0*omega - omega0^2*sin(theta)
function derivatives(theta, omega, zeta) {
  return [omega, -2 * zeta * omega0 * omega - omega0 * omega0 * Math.sin(theta)];
}

// Columns: set these to your data's column names
const TRAJECTORY = "Initial condition"; // one trajectory per initial condition
const POSITION = "Position θ (rad)"; // role: x
const VELOCITY = "Angular velocity dθ/dt (rad/s)"; // role: dx_dt

// Data: damped pendulum, RK4 integration with a fixed step per trajectory (fully
// deterministic), one block of rows (trajectory, theta, omega) in time order.
// Each run lasts long enough to end at the equilibrium: the lightly damped
// ζ = 0.05 run lasts 60 s (about 1 % of its amplitude is left), the others
// about 5 damping time-constants.
const initialConditions = [
  { theta0: 2.6, omegaStart: 0.0, zeta: 0.15, dt: 0.02, duration: 22.2, label: "θ₀ = 2.6 rad, ω₀ = 0, ζ = 0.15" },
  { theta0: -2.4, omegaStart: 1.6, zeta: 0.05, dt: 0.03, duration: 60, label: "θ₀ = -2.4 rad, ω₀ = 1.6, ζ = 0.05" },
  { theta0: 1.0, omegaStart: -2.0, zeta: 0.4, dt: 0.02, duration: 8.34, label: "θ₀ = 1.0 rad, ω₀ = -2.0, ζ = 0.4" },
];
const data = initialConditions.flatMap((ic) => {
  let theta = ic.theta0;
  let omega = ic.omegaStart;
  const rows = [{ [TRAJECTORY]: ic.label, [POSITION]: theta, [VELOCITY]: omega }];
  const dt = ic.dt;
  const steps = Math.round(ic.duration / dt);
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
// Each trajectory is cut into LEVELS consecutive runs that share their end
// points; every run is one unbroken, smooth stroke of one opacity, rising from
// faint (start) to solid (end) so the flow toward the equilibrium reads at a glance.
const LEVELS = 40;
const MIN_ALPHA = 0.45;
const trajectoryDatasets = trajectories.flatMap((traj) =>
  Array.from({ length: LEVELS }, (_, k) => {
    const n = traj.points.length - 1;
    const from = Math.floor((k * n) / LEVELS);
    const to = Math.floor(((k + 1) * n) / LEVELS);
    return {
      label: traj.label,
      legendEntry: k === LEVELS - 1, // the solid run stands for the trajectory in the legend
      data: traj.points.slice(from, to + 1),
      showLine: true,
      borderColor: withAlpha(traj.color, MIN_ALPHA + ((1 - MIN_ALPHA) * k) / (LEVELS - 1)),
      pointStyle: "line",
      borderWidth: 3,
      borderJoinStyle: "round",
      pointRadius: 0,
      pointHoverRadius: 6,
      tension: 0.01,
    };
  }),
);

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
          filter: (item, chartData) => {
            const ds = chartData.datasets[item.datasetIndex];
            return item.text !== "" && (ds.legendEntry === undefined || ds.legendEntry);
          },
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
