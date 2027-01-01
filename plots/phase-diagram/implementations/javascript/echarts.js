// anyplot.ai
// phase-diagram: Phase Diagram (State Space Plot)
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-13
//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Constants
const OMEGA = 2.2; // natural frequency (rad/s)
const ZETA = 0.12; // damping ratio (underdamped -> spiral)
const DT = 0.02;
const STEPS = 800; // 16 s
const LABEL_FRAC = 0.7; // the callout sits at this share of each axis bound, upper right


// Columns: set these to your data's column names
const RUN = "Initial condition"; // series label (one trajectory per value)
const THETA = "Angular displacement θ (rad)"; // role: x
const OMEGA_DT = "Angular velocity dθ/dt (rad/s)"; // role: dx_dt

// Data: replace this block with your own records, one object per row in time order
// Linear damped oscillator: theta'' + 2*zeta*omega*theta' + omega^2*theta = 0.
// Three initial conditions all spiral into the same fixed point (0, 0),
// revealing the shared basin of attraction of the damped system.
const data = [
  ["θ₀ = 2.5 rad, ω₀ = 0", 2.5, 0],
  ["θ₀ = -2.0 rad, ω₀ = 0.5 rad/s", -2.0, 0.5],
  ["θ₀ = 0.3 rad, ω₀ = -3.0 rad/s", 0.3, -3.0],
].flatMap(([name, theta0, omega0]) => {
  const f = (th, om) => [om, -2 * ZETA * OMEGA * om - OMEGA * OMEGA * th];
  const rows = [{ [RUN]: name, [THETA]: theta0, [OMEGA_DT]: omega0 }];
  let th = theta0;
  let om = omega0;
  for (let i = 0; i < STEPS; i++) {
    const k1 = f(th, om);
    const k2 = f(th + (DT / 2) * k1[0], om + (DT / 2) * k1[1]);
    const k3 = f(th + (DT / 2) * k2[0], om + (DT / 2) * k2[1]);
    const k4 = f(th + DT * k3[0], om + DT * k3[1]);
    th += (DT / 6) * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0]);
    om += (DT / 6) * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1]);
    rows.push({ [RUN]: name, [THETA]: th, [OMEGA_DT]: om });
  }
  return rows;
});

// Plot: reads only data and the constants above
const runs = [...new Set(data.map((d) => d[RUN]))];
const trajectories = runs.map((name) => ({
  name,
  points: data.filter((d) => d[RUN] === name).map((d) => [d[THETA], d[OMEGA_DT]]),
}));
const allPoints = trajectories.flatMap((traj) => traj.points);
const thetaBound = Math.ceil(Math.max(...allPoints.map((p) => Math.abs(p[0]))) * 1.15 * 10) / 10;
const omegaBound = Math.ceil(Math.max(...allPoints.map((p) => Math.abs(p[1]))) * 1.15 * 10) / 10;

// Callout in the upper-right corner, clear of the spirals.
const labelX = LABEL_FRAC * thetaBound;
const labelY = LABEL_FRAC * omegaBound;

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: "phase-diagram · javascript · echarts · anyplot.ai",
    left: "center",
    textStyle: { color: t.ink, fontSize: 22 },
  },
  tooltip: {
    trigger: "axis",
    axisPointer: { type: "none" },
    formatter: (params) =>
      params
        .filter((p) => Array.isArray(p.value))
        .map((p) => `${p.seriesName ?? ""}<br/>θ = ${p.value[0].toFixed(2)} rad, dθ/dt = ${p.value[1].toFixed(2)} rad/s`)
        .join("<br/>"),
  },
  legend: {
    bottom: 10,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  grid: { left: 90, right: 60, top: 90, bottom: 110, containLabel: true },
  xAxis: {
    type: "value",
    name: THETA,
    nameLocation: "middle",
    nameGap: 45,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    scale: true,
    min: -thetaBound,
    max: thetaBound,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  yAxis: {
    type: "value",
    name: OMEGA_DT,
    nameLocation: "middle",
    nameGap: 60,
    nameTextStyle: { color: t.ink, fontSize: 16 },
    scale: true,
    min: -omegaBound,
    max: omegaBound,
    axisLabel: { color: t.inkSoft, fontSize: 14 },
    axisLine: { lineStyle: { color: t.inkSoft } },
    splitLine: { lineStyle: { color: t.grid } },
  },
  series: [
    ...trajectories.map((traj, i) => ({
      name: traj.name,
      type: "line",
      data: traj.points,
      showSymbol: false,
      smooth: false,
      lineStyle: { width: 3, color: t.palette[i] },
      markPoint: {
        symbol: "circle",
        symbolSize: 16,
        itemStyle: { color: t.palette[i], borderColor: t.pageBg, borderWidth: 2 },
        label: { show: false },
        data: [{ coord: traj.points[0], name: "start" }],
      },
      // nullclines theta=0 / dtheta/dt=0 -- attached once, to the first trajectory
      markLine:
        i === 0
          ? {
              symbol: "none",
              silent: true,
              lineStyle: { type: "dashed", width: 1.5, color: t.inkSoft, opacity: 0.4 },
              label: { show: false },
              data: [{ xAxis: 0 }, { yAxis: 0 }],
            }
          : undefined,
    })),
    {
      name: "Equilibrium (fixed point)",
      type: "scatter",
      data: [[0, 0]],
      symbol: "diamond",
      symbolSize: 18,
      itemStyle: { color: t.ink, borderColor: t.pageBg, borderWidth: 2 },
      label: { show: false },
      z: 10,
    },
    // Leader line from the true fixed point to the callout label.
    {
      type: "line",
      data: [
        [0, 0],
        [labelX, labelY],
      ],
      showSymbol: false,
      silent: true,
      lineStyle: { type: "dashed", width: 1.5, color: t.inkSoft, opacity: 0.6 },
      z: 9,
    },
    {
      type: "scatter",
      data: [[labelX, labelY]],
      symbol: "circle",
      symbolSize: 6,
      itemStyle: { color: t.ink },
      label: {
        show: true,
        formatter: "Equilibrium\n(θ=0, dθ/dt=0)",
        position: [-10, -10],
        align: "right",
        verticalAlign: "bottom",
        color: t.ink,
        fontSize: 14,
      },
      z: 10,
    },
  ],
});
