// anyplot.ai
// psychrometric-basic: Psychrometric Chart for HVAC
// Library: chartjs 4.6.1 | JavaScript 22.24.0
// Quality: pending | Updated: 2027-01-02
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Imprint palette roles (data colors identical across themes; only chrome flips)
const C_COMFORT = t.palette[0]; // #009E73 brand green — comfort / good (first series)
const C_RH = t.palette[2]; //      #4467A3 blue   — water / humidity
const C_WETBULB = t.palette[1]; // #C475FD lavender — wet-bulb temperature
const C_ENTHALPY = t.palette[3]; // #BD8233 ochre  — energy / enthalpy
const C_VOLUME = t.palette[5]; //  #2ABCCD cyan   — specific volume
const C_PROCESS = t.palette[4]; // #AE3030 red    — highlighted process path

// Constants: physics of the chart, true for any data
const P = 101.325; // standard sea-level pressure, kPa

// Saturation vapor pressure over water (kPa) — Magnus form
const pws = (tdb) => 0.61094 * Math.exp((17.625 * tdb) / (tdb + 243.04));

// Humidity ratio (g/kg) from dry-bulb (°C) and relative humidity (fraction)
const humRatio = (tdb, rh) => {
  const pw = rh * pws(tdb);
  return (((0.62198 * pw) / (P - pw)) * 1000);
};

// Data: the chart is generated from ASHRAE formulas; these are its parameters
const data = {
  tMin: -10, // dry-bulb range, °C
  tMax: 50,
  wMax: 30, // humidity ratio cap, g water / kg dry air
  rhPct: [10, 20, 30, 40, 50, 60, 70, 80, 90],
  wetBulb: [0, 5, 10, 15, 20, 25, 30], // °C
  enthalpy: [20, 40, 60, 80, 100], // kJ/kg dry air
  volume: [0.78, 0.82, 0.86, 0.9, 0.94], // m³/kg dry air
  comfort: { tLo: 20, tHi: 26, rhLo: 0.3, rhHi: 0.6 },
  process: { from: { t: 30, rh: 0.5 }, to: { t: 13, rh: 0.95 } },
};

// Plot: everything below derives from data
const X_MIN = data.tMin;
const X_MAX = data.tMax;
const Y_MAX = data.wMax;

// --- Build the property-line families ---------------------------------------
const labels = []; // {text, x, y, color, dx, dy, align, size, weight}
const datasets = [];

const lineDataset = (data, color, width, dash, label) => ({
  label,
  data,
  borderColor: color,
  borderWidth: width,
  borderDash: dash || [],
  pointRadius: 0,
  fill: false,
  tension: 0,
  order: 5,
});

// Relative-humidity curves: 10% … 100% (saturation). 100% is the prominent boundary.
const rhCurve = (rh) => {
  const pts = [];
  for (let tdb = X_MIN; tdb <= X_MAX + 0.001; tdb += 0.5) {
    const w = humRatio(tdb, rh);
    pts.push({ x: tdb, y: w });
    if (w > Y_MAX + 2) break; // let the line reach the top edge, then stop
  }
  return pts;
};

for (const rhPct of data.rhPct) {
  const pts = rhCurve(rhPct / 100);
  const ds = lineDataset(pts, C_RH, 2, [], `Relative humidity ${rhPct} %`);
  ds.tension = 0.3;
  datasets.push(ds);
  const anchor = pts[pts.length - 1];
  labels.push({
    text: `${rhPct}%`,
    x: anchor.x,
    y: Math.min(anchor.y, Y_MAX),
    color: C_RH,
    dx: -4,
    dy: 10,
    align: "right",
    size: 13,
  });
}

// Saturation curve (100% RH) — visually prominent upper boundary
const satPts = rhCurve(1.0);
const satDs = lineDataset(satPts, C_RH, 4, [], "Saturation curve (100 % RH)");
satDs.tension = 0.3;
satDs.order = 3;
datasets.push(satDs);
labels.push({
  text: "100% (saturation)",
  x: 18,
  y: humRatio(18, 1.0),
  color: C_RH,
  dx: -6,
  dy: -6,
  align: "right",
  size: 14,
  weight: "600",
});

// Wet-bulb temperature lines (diagonal, anchored on the saturation curve)
for (const twb of data.wetBulb) {
  const wsWb = humRatio(twb, 1.0) / 1000; // kg/kg at saturation
  const pts = [];
  for (let tdb = twb; tdb <= X_MAX + 0.001; tdb += 0.5) {
    const w =
      ((2501 - 2.326 * twb) * wsWb - 1.006 * (tdb - twb)) /
      (2501 + 1.86 * tdb - 4.186 * twb);
    const wg = w * 1000;
    if (wg < 0) break;
    if (wg <= Y_MAX + 2) pts.push({ x: tdb, y: wg });
  }
  if (pts.length < 2) continue;
  datasets.push(lineDataset(pts, C_WETBULB, 1.5, [10, 6], `Wet-bulb ${twb} °C`));
  labels.push({
    text: `${twb}°`,
    x: pts[0].x,
    y: Math.min(pts[0].y, Y_MAX),
    color: C_WETBULB,
    dx: -2,
    dy: -8,
    align: "center",
    size: 12,
  });
}

// Constant-enthalpy lines (oblique, kJ/kg of dry air)
for (const h of data.enthalpy) {
  const pts = [];
  for (let tdb = X_MIN; tdb <= X_MAX + 0.001; tdb += 0.1) {
    const w = (h - 1.006 * tdb) / (2501 + 1.86 * tdb); // kg/kg
    const wg = w * 1000;
    if (wg >= 0 && wg <= humRatio(tdb, 1.0)) pts.push({ x: tdb, y: wg });
  }
  if (pts.length < 2) continue;
  datasets.push(lineDataset(pts, C_ENTHALPY, 1.5, [3, 4], `Enthalpy ${h} kJ/kg`));
  const top = pts[0]; // upper-left end
  labels.push({
    text: `${h}`,
    x: top.x,
    y: Math.min(top.y, Y_MAX),
    color: C_ENTHALPY,
    dx: 6,
    dy: -9,
    align: "left",
    size: 12,
  });
}

// Constant-specific-volume lines (steep diagonal, m³/kg of dry air)
for (const v of data.volume) {
  const pts = [];
  for (let tdb = X_MIN; tdb <= X_MAX + 0.001; tdb += 0.1) {
    const w = ((v * P) / (0.287042 * (tdb + 273.15)) - 1) / 1.6078; // kg/kg
    const wg = w * 1000;
    if (wg >= 0 && wg <= humRatio(tdb, 1.0)) pts.push({ x: tdb, y: wg });
  }
  if (pts.length < 2) continue;
  datasets.push(lineDataset(pts, C_VOLUME, 1.5, [12, 4, 3, 4], `Specific volume ${v.toFixed(2)} m³/kg`));
  const bottom = pts[pts.length - 1]; // near the x-axis
  labels.push({
    text: `${v.toFixed(2)}`,
    x: bottom.x,
    y: bottom.y,
    color: C_VOLUME,
    dx: 4,
    dy: -10,
    align: "left",
    size: 12,
  });
}

// --- Comfort zone (≈20–26 °C, 30–60% RH), traced along the RH curves --------
const { tLo, tHi, rhLo, rhHi } = data.comfort;
const comfortLo = [];
const comfortHi = [];
for (let tdb = tLo; tdb <= tHi + 0.001; tdb += 0.5) {
  comfortLo.push({ x: tdb, y: humRatio(tdb, rhLo) });
  comfortHi.push({ x: tdb, y: humRatio(tdb, rhHi) });
}
// the upper edge fills down to the lower edge ("-1"), so the zone is a real shaded polygon
const comfortBase = { borderColor: "rgba(0,158,115,0.8)", borderWidth: 2, pointRadius: 0, tension: 0, order: 6 };
datasets.unshift(
  { ...comfortBase, label: `Comfort zone, lower edge (${rhLo * 100} % RH)`, data: comfortLo, fill: false },
  {
    ...comfortBase,
    label: `Comfort zone, upper edge (${rhHi * 100} % RH)`,
    data: comfortHi,
    fill: "-1",
    backgroundColor: "rgba(0,158,115,0.35)",
  },
);

// --- Example HVAC process: cooling + dehumidification -----------------------
const { from: pA, to: pB } = data.process;
const stateA = { x: pA.t, y: humRatio(pA.t, pA.rh) }; // warm humid supply air
const stateB = { x: pB.t, y: humRatio(pB.t, pB.rh) }; // cooled, near-saturated air
datasets.push({
  label: "Process path",
  data: [stateA, stateB],
  borderColor: C_PROCESS,
  backgroundColor: C_PROCESS,
  borderWidth: 4.5,
  pointRadius: [7, 7],
  pointHoverRadius: 7,
  pointBackgroundColor: C_PROCESS,
  pointBorderColor: t.pageBg,
  pointBorderWidth: 2,
  fill: false,
  tension: 0,
  order: 1,
});

// --- Direct-label + process-arrow plugin (canvas drawing, no extra deps) -----
const annotations = {
  id: "annotations",
  afterDatasetsDraw(chart) {
    const { ctx, scales, chartArea } = chart;
    const px = (x) => scales.x.getPixelForValue(x);
    const py = (y) => scales.y.getPixelForValue(y);

    ctx.save();
    ctx.textBaseline = "middle";
    // page-colored halo keeps every label legible where a property line passes behind it
    ctx.strokeStyle = t.pageBg;
    ctx.lineWidth = 5;
    ctx.lineJoin = "round";

    // property-line labels
    for (const l of labels) {
      const X = px(l.x) + (l.dx || 0);
      const Y = py(l.y) + (l.dy || 0);
      if (X < chartArea.left - 60 || X > chartArea.right + 60) continue;
      ctx.fillStyle = l.color;
      ctx.font = `${l.weight || "500"} ${l.size || 12}px sans-serif`;
      ctx.textAlign = l.align || "left";
      ctx.strokeText(l.text, X, Y);
      ctx.fillText(l.text, X, Y);
    }

    // comfort-zone label
    ctx.fillStyle = t.ink;
    ctx.textAlign = "center";
    ctx.font = "600 15px sans-serif";
    const cx = px((tLo + tHi) / 2);
    const cy = py(humRatio((tLo + tHi) / 2, (rhLo + rhHi) / 2));
    ctx.strokeText("Comfort zone", cx, cy);
    ctx.fillText("Comfort zone", cx, cy);
    ctx.font = "400 12px sans-serif";
    ctx.fillStyle = t.inkSoft;
    const comfortSub = `${tLo}–${tHi} °C · ${rhLo * 100}–${rhHi * 100}% RH`;
    ctx.strokeText(comfortSub, cx, cy + 16);
    ctx.fillText(comfortSub, cx, cy + 16);

    // process arrowhead at state B
    const ax = px(stateA.x),
      ay = py(stateA.y);
    const bx = px(stateB.x),
      by = py(stateB.y);
    const ang = Math.atan2(by - ay, bx - ax);
    const head = 16;
    ctx.fillStyle = C_PROCESS;
    ctx.beginPath();
    ctx.moveTo(bx, by);
    ctx.lineTo(bx - head * Math.cos(ang - 0.4), by - head * Math.sin(ang - 0.4));
    ctx.lineTo(bx - head * Math.cos(ang + 0.4), by - head * Math.sin(ang + 0.4));
    ctx.closePath();
    ctx.fill();

    // process endpoint labels
    ctx.fillStyle = t.ink;
    ctx.font = "600 13px sans-serif";
    ctx.textAlign = "left";
    const stateAText = `A · return air (${pA.t} °C, ${pA.rh * 100}% RH)`;
    ctx.strokeText(stateAText, ax + 12, ay - 4);
    ctx.fillText(stateAText, ax + 12, ay - 4);
    ctx.textAlign = "right";
    const stateBText = `B · supply air (${pB.t} °C, ${pB.rh * 100}% RH)`;
    ctx.strokeText(stateBText, bx - 16, by + 6);
    ctx.fillText(stateBText, bx - 16, by + 6);
    ctx.fillStyle = C_PROCESS;
    ctx.font = "italic 600 13px sans-serif";
    ctx.textAlign = "center";
    const capX = (ax + bx) / 2 - 20;
    const capY = (ay + by) / 2 - 30;
    ctx.strokeText("cooling + dehumidification", capX, capY);
    ctx.fillText("cooling + dehumidification", capX, capY);

    ctx.restore();
  },
};

// --- Mount ------------------------------------------------------------------
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// --- Chart ------------------------------------------------------------------
const legendFamilies = [
  { text: "Comfort zone", color: C_COMFORT, fill: "rgba(0,158,115,0.35)", dash: [] },
  { text: "Relative humidity", color: C_RH, dash: [] },
  { text: "Wet-bulb temp (°C)", color: C_WETBULB, dash: [10, 6] },
  { text: "Enthalpy (kJ/kg)", color: C_ENTHALPY, dash: [3, 4] },
  { text: "Specific volume (m³/kg)", color: C_VOLUME, dash: [12, 4, 3, 4] },
  { text: "Process path", color: C_PROCESS, dash: [] },
];

new Chart(canvas, {
  type: "scatter",
  data: { datasets },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 24, bottom: 4, left: 8 } },
    showLine: true,
    interaction: { mode: "nearest", intersect: false },
    plugins: {
      title: {
        display: true,
        text: "psychrometric-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { bottom: 14 },
      },
      tooltip: {
        enabled: true,
        callbacks: {
          title: () => "",
          label: (item) =>
            `${item.dataset.label}: ${item.parsed.x.toFixed(1)} °C, ${item.parsed.y.toFixed(1)} g/kg`,
        },
      },
      legend: {
        position: "top",
        onClick: null,
        labels: {
          color: t.ink,
          font: { size: 15 },
          boxWidth: 28,
          generateLabels: () =>
            legendFamilies.map((f) => ({
              text: f.text,
              fillStyle: f.fill || "rgba(0,0,0,0)",
              strokeStyle: f.color,
              lineDash: f.dash,
              lineWidth: 3,
              fontColor: t.ink,
              hidden: false,
            })),
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: X_MIN,
        max: X_MAX,
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 10 },
        grid: { color: t.grid },
        title: {
          display: true,
          text: "Dry-Bulb Temperature (°C)",
          color: t.ink,
          font: { size: 16 },
        },
      },
      y: {
        type: "linear",
        position: "right",
        min: 0,
        max: Y_MAX,
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 5 },
        grid: { color: t.grid },
        title: {
          display: true,
          text: "Humidity Ratio (g water / kg dry air)",
          color: t.ink,
          font: { size: 16 },
        },
      },
    },
  },
  plugins: [annotations],
});
