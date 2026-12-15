// anyplot.ai
// area-elevation-profile: Terrain Elevation Profile Along Transect
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-10

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DISTANCE = "Distance (km)";  // role: distance
const ELEVATION = "Elevation (m)";  // role: elevation
const START_NAME = "Start";  // role: start_name
const END_NAME = "End";  // role: end_name
const LANDMARK = "Landmark";  // role: landmark_name

// Data: replace this block with your own records, one object per row
const data = (() => {
  // Alpine trail: control points (distance km, elevation m), smoothed by a cubic Hermite spline
  const ctrl = [
    [0, 940], [6, 1120], [14, 1620], [20, 2100], [27, 1820], [33, 2450], [40, 2200],
    [47, 1700], [56, 2300], [63, 1880], [70, 1280], [76, 1050], [80, 880],
  ];
  const landmarkAt = { 20: "First Pass", 33: "Summit Peak", 47: "Mountain Hut", 56: "Second Pass" };
  const hermite = (x) => {
    const n = ctrl.length;
    if (x <= ctrl[0][0]) return ctrl[0][1];
    if (x >= ctrl[n - 1][0]) return ctrl[n - 1][1];
    let i = 1;
    while (i < n - 1 && ctrl[i][0] < x) i++;
    i--;
    const [d0, e0] = ctrl[Math.max(0, i - 1)];
    const [d1, e1] = ctrl[i];
    const [d2, e2] = ctrl[i + 1];
    const [d3, e3] = ctrl[Math.min(n - 1, i + 2)];
    const s = (x - d1) / (d2 - d1);
    const dt = d2 - d1;
    const m1 = (e2 - e0) / (d2 - d0);
    const m2 = (e3 - e1) / (d3 - d1);
    return (2 * s ** 3 - 3 * s ** 2 + 1) * e1 + (s ** 3 - 2 * s ** 2 + s) * dt * m1
      + (-2 * s ** 3 + 3 * s ** 2) * e2 + (s ** 3 - s ** 2) * dt * m2;
  };
  // 200 evenly spaced samples plus the landmark distances
  const grid = Array.from({ length: 200 }, (_, i) => +((i / 199) * 80).toFixed(3));
  const distances = [...new Set([...grid, ...Object.keys(landmarkAt).map(Number)])].sort((a, b) => a - b);
  return distances.map((d) => ({
    [DISTANCE]: d,
    [ELEVATION]: Math.round(hermite(d)),
    [START_NAME]: "Trailhead",
    [END_NAME]: "Trail End",
    [LANDMARK]: landmarkAt[d] ?? null,
  }));
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[DISTANCE] != null && d[ELEVATION] != null).sort((a, b) => a[DISTANCE] - b[DISTANCE]);
const first = rows[0];
const last = rows[rows.length - 1];
const elevations = rows.map((d) => d[ELEVATION]);
const xMax = last[DISTANCE];
const yMin = Math.floor((Math.min(...elevations) - 300) / 400) * 400;
const yMax = Math.ceil((Math.max(...elevations) + 300) / 400) * 400;

// Start and end of the transect, then every interior row that carries a landmark name
const landmarks = [
  { row: first, name: first[START_NAME] },
  ...rows.slice(1, -1).filter((d) => d[LANDMARK] != null).map((d) => ({ row: d, name: d[LANDMARK] })),
  { row: last, name: last[END_NAME] },
].filter((lm) => lm.name != null).map((lm) => ({ d: lm.row[DISTANCE], e: lm.row[ELEVATION], name: lm.name, elev: lm.row[ELEVATION] + " m" }));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Custom plugin: draws vertical dashed guide lines + label boxes at each landmark
const landmarkPlugin = {
  id: "landmarks",
  // Vertical exaggeration = vertical pixels per metre over horizontal pixels per metre (km converted to m)
  afterLayout(chart) {
    const { chartArea, scales } = chart;
    const vertical = chartArea.height / (scales.y.max - scales.y.min);
    const horizontal = chartArea.width / ((scales.x.max - scales.x.min) * 1000);
    const note = "Vertical exaggeration ≈ " + Math.round(vertical / horizontal) + "×";
    chart.options.plugins.subtitle.text = note;
    chart.boxes.filter((b) => String(b.options?.text).startsWith("Vertical")).forEach((b) => { b.options.text = note; });
  },
  afterDraw(chart) {
    const { ctx: c, chartArea, scales } = chart;
    const xSc = scales.x;
    const ySc = scales.y;
    c.save();

    landmarks.forEach(lm => {
      const xPx = xSc.getPixelForValue(lm.d);
      const yPx = ySc.getPixelForValue(lm.e);
      const lineH = 17;
      const pad = 5;
      const gap = 9;

      // Dashed vertical guide from terrain dot down to x-axis baseline
      c.beginPath();
      c.setLineDash([5, 4]);
      c.strokeStyle = t.inkSoft + "90";
      c.lineWidth = 1.5;
      c.moveTo(xPx, yPx + 6);
      c.lineTo(xPx, chartArea.bottom);
      c.stroke();
      c.setLineDash([]);

      // Hollow dot at terrain elevation
      c.beginPath();
      c.arc(xPx, yPx, 5, 0, 2 * Math.PI);
      c.fillStyle = t.pageBg;
      c.fill();
      c.beginPath();
      c.arc(xPx, yPx, 5, 0, 2 * Math.PI);
      c.strokeStyle = t.ink;
      c.lineWidth = 2;
      c.stroke();

      // Measure label box dimensions
      c.font = "bold 15px sans-serif";
      const nameW = c.measureText(lm.name).width;
      c.font = "14px sans-serif";
      const elevW = c.measureText(lm.elev).width;
      const boxW = Math.max(nameW, elevW) + pad * 2;
      const boxH = lineH * 2 + pad;

      // Place label above dot; flip below if too close to chart top
      const flipBelow = (yPx - gap - boxH) < chartArea.top + 5;
      const boxTop = flipBelow ? yPx + gap : yPx - gap - boxH;

      // Clamp box horizontally to stay within chart area (handles edge landmarks)
      let boxLeft = xPx - boxW / 2;
      boxLeft = Math.max(chartArea.left, Math.min(chartArea.right - boxW, boxLeft));
      const boxCenterX = boxLeft + boxW / 2;

      // Background box for readability
      c.fillStyle = t.elevatedBg;
      c.beginPath();
      c.roundRect(boxLeft, boxTop, boxW, boxH, 3);
      c.fill();

      // Landmark name (bold)
      c.font = "bold 15px sans-serif";
      c.fillStyle = t.ink;
      c.textAlign = "center";
      c.textBaseline = "top";
      c.fillText(lm.name, boxCenterX, boxTop + pad);

      // Elevation value (regular, secondary)
      c.font = "14px sans-serif";
      c.fillStyle = t.inkSoft;
      c.fillText(lm.elev, boxCenterX, boxTop + pad + lineH);
    });

    c.restore();
  },
};

new Chart(canvas, {
  type: "line",
  data: {
    datasets: [{
      label: ELEVATION,
      data: rows.map((d) => ({ x: d[DISTANCE], y: d[ELEVATION] })),
      borderColor: t.palette[0],
      borderWidth: 2.5,
      fill: "start",
      backgroundColor(ctx) {
        const chart = ctx.chart;
        const { ctx: c, chartArea } = chart;
        if (!chartArea) return t.palette[0] + "60";
        const grad = c.createLinearGradient(0, chartArea.top, 0, chartArea.bottom);
        grad.addColorStop(0, t.palette[0] + "BB");
        grad.addColorStop(1, t.palette[0] + "18");
        return grad;
      },
      pointRadius: 0,
      tension: 0.3,
    }],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "area-elevation-profile · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { top: 16, bottom: 4 },
      },
      subtitle: {
        display: true,
        text: "Vertical exaggeration ≈ 10×",
        color: t.inkSoft,
        font: { size: 13 },
        padding: { bottom: 10 },
      },
      legend: { display: false },
    },
    scales: {
      x: {
        type: "linear",
        min: first[DISTANCE],
        max: xMax,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: 10,
          callback: (v) => v + " km",
        },
        grid: { display: false },
        title: {
          display: true,
          text: DISTANCE,
          color: t.ink,
          font: { size: 16 },
        },
        border: { color: t.inkSoft },
      },
      y: {
        min: yMin,
        max: yMax,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: 400,
          callback: (v) => v + " m",
        },
        grid: { color: t.grid },
        title: {
          display: true,
          text: ELEVATION,
          color: t.ink,
          font: { size: 16 },
        },
        border: { color: t.inkSoft },
      },
    },
  },
  plugins: [landmarkPlugin],
});
