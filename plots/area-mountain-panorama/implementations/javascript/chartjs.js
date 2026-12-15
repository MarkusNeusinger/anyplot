// anyplot.ai
// area-mountain-panorama: Mountain Panorama Profile with Labeled Peaks
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const theme = window.ANYPLOT_THEME;

// Imprint palette position 1 (brand green) marks the summits
const dotColor = t.palette[0];

// Constants
const COMPASS = ["W", "WSW", "SW", "S", "SSE", "SE", "E"]; // one label per x tick, west to east
const BG_SCALE = 0.8; // the distant ridge is this share as high as the foreground one
const BG_SHIFT = 40; // samples the distant ridge is shifted along the bearing
const LABEL_LIFTS = [60, 100, 76, 116, 88]; // label heights above the summit in px, cycled to stagger neighbours
const FOCAL_PEAK = "Matterhorn"; // the anchor summit that reads as the focal point

// Columns: set these to your data's column names
const ANGLE = "Bearing (°)"; // role: angle_deg
const ELEVATION = "Elevation (m)"; // role: elevation_m
const PEAK = "Peak"; // role: peak

// Data: replace this block with your own records, one object per skyline sample
// Valais Alps panorama from Gornergrat, sweeping W to E: a piecewise-linear ridgeline
// through explicit saddle points, with deterministic sine-hash notches on top
const data = (() => {
  const ctrlPts = [
    [0, 3100], [5, 3300], [8, 3550],
    [12, 4506], [15, 3800], [17, 3350], [19, 3150],
    [20, 4221], [22, 3700], [25, 3050], [27, 3150],
    [30, 4063], [33, 3600], [36, 3200],
    [40, 4358], [44, 3500], [47, 3100], [52, 2950], [56, 3200],
    [58, 3650],
    [60, 4478], [62, 3800], [65, 3100], [68, 2900], [72, 3050],
    [75, 3600], [78, 3850],
    [80, 4164], [84, 3800], [87, 3650],
    [90, 4092], [93, 3900],
    [95, 4223], [98, 3900], [102, 3700],
    [105, 4527], [109, 4100], [113, 3800],
    [120, 4634], [126, 4000], [129, 3700],
    [135, 4190], [138, 3700], [140, 3500],
    [142, 4199], [145, 3650], [148, 3400],
    [150, 4027], [153, 3700],
    [158, 4206], [161, 3800], [164, 3700],
    [168, 4545], [171, 4350],
    [175, 4491], [177, 4000], [180, 3100],
  ];
  const named = {
    12: "Weisshorn", 20: "Zinalrothorn", 30: "Ober Gabelhorn", 40: "Dent Blanche",
    60: "Matterhorn", 80: "Breithorn", 105: "Liskamm", 120: "Monte Rosa",
    142: "Rimpfischhorn", 158: "Alphubel", 168: "Dom", 175: "Täschhorn",
  };
  const ridgeAt = (angle) => {
    for (let i = 0; i < ctrlPts.length - 1; i++) {
      const [a0, e0] = ctrlPts[i];
      const [a1, e1] = ctrlPts[i + 1];
      if (angle >= a0 && angle <= a1) return e0 + ((angle - a0) / (a1 - a0)) * (e1 - e0);
    }
    return ctrlPts[0][1];
  };
  const sinNoise = (i) => {
    const v = Math.sin(i * 127.1 + 311.7) * 43758.5453;
    return v - Math.floor(v);
  };
  const n = 720;
  const rows = [];
  for (let i = 0; i < n; i++) {
    rows.push({
      [ANGLE]: (i / (n - 1)) * 180,
      [ELEVATION]: Math.round(ridgeAt((i / (n - 1)) * 180) + (sinNoise(i) - 0.5) * 50),
      [PEAK]: null,
    });
  }
  // each summit is stamped on the sample nearest its bearing, at its exact elevation
  for (const [angle, name] of Object.entries(named)) {
    const row = rows.reduce((a, b) => (Math.abs(b[ANGLE] - angle) < Math.abs(a[ANGLE] - angle) ? b : a));
    row[PEAK] = name;
    row[ELEVATION] = ctrlPts.find(([a]) => a === Number(angle))[1];
  }
  return rows;
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[ANGLE] != null && d[ELEVATION] != null).sort((a, b) => a[ANGLE] - b[ANGLE]);
const xMin = rows[0][ANGLE];
const xMax = rows[rows.length - 1][ANGLE];
const elevations = rows.map((d) => d[ELEVATION]);
const yMin = Math.floor(Math.min(...elevations) / 500) * 500;
const yMax = Math.ceil((Math.max(...elevations) * 1.05) / 500) * 500;
const xStep = (xMax - xMin) / (COMPASS.length - 1);

const mainPts = rows.map((d) => ({ x: d[ANGLE], y: d[ELEVATION] }));
// distant ridge: same skyline, lower and flatter, for atmospheric depth
// (shifted along the bearing so its peaks rise behind the foreground saddles)
const bgPts = rows.map((d, i) => ({
  x: d[ANGLE],
  y: yMin + (rows[(i + BG_SHIFT) % rows.length][ELEVATION] - yMin) * BG_SCALE + 60,
}));
const summits = rows
  .filter((d) => d[PEAK] != null)
  .map((d, i) => ({ name: d[PEAK], angle: d[ANGLE], elev: d[ELEVATION], lift: LABEL_LIFTS[i % LABEL_LIFTS.length] }));

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Theme colors
const skyHigh = theme === "light" ? "#2e6fa8" : "#080d1f";
const skyMid = theme === "light" ? "#7fb3d8" : "#0f1a36";
const skyLow = theme === "light" ? "#d6eaf8" : "#1A1A17";
const mtFill = theme === "light" ? "rgba(26,24,20,0.94)" : "rgba(10,9,7,0.96)";
const bgFill = theme === "light" ? "rgba(95,115,135,0.28)" : "rgba(30,45,65,0.36)";

const skyPlugin = {
  id: "skyGradient",
  // beforeDraw keeps the gradient under the gridlines and the dataset fills
  beforeDraw(chart) {
    const { ctx, chartArea: { left, top, right, bottom } } = chart;
    const g = ctx.createLinearGradient(0, top, 0, bottom);
    g.addColorStop(0, skyHigh);
    g.addColorStop(0.42, skyMid);
    g.addColorStop(1, skyLow);
    ctx.save();
    ctx.fillStyle = g;
    ctx.fillRect(left, top, right - left, bottom - top);
    ctx.restore();
  },
};

const annotPlugin = {
  id: "peakAnnotations",
  afterDraw(chart) {
    const { ctx, chartArea, scales: { x: xSc, y: ySc } } = chart;
    ctx.save();
    ctx.textAlign = "center";
    ctx.shadowColor = "rgba(0,0,0,0.5)";

    summits.forEach((s) => {
      const focal = s.name === FOCAL_PEAK;
      const px = xSc.getPixelForValue(s.angle);
      const py = ySc.getPixelForValue(s.elev);
      const ly = py - s.lift; // baseline of the name line

      // dashed leader from the summit dot up to the elevation line
      ctx.shadowBlur = 0;
      ctx.strokeStyle = "rgba(250,248,241,0.55)";
      ctx.lineWidth = 1;
      ctx.setLineDash([3, 4]);
      ctx.beginPath();
      ctx.moveTo(px, py - (focal ? 9 : 6));
      ctx.lineTo(px, ly + 20);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.shadowBlur = 3;

      if (focal) {
        ctx.fillStyle = "rgba(250,248,241,0.35)";
        ctx.beginPath();
        ctx.arc(px, py, 12, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.fillStyle = dotColor;
      ctx.beginPath();
      ctx.arc(px, py, focal ? 7 : 4, 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = "#FAF8F1";
      ctx.font = `bold ${focal ? 17 : 15}px system-ui, sans-serif`;
      // keep the label inside the plot area at the right edge
      const tx = Math.min(px, chartArea.right - ctx.measureText(s.name).width / 2 - 4);
      ctx.fillText(s.name, tx, ly);

      ctx.font = `${focal ? 14 : 13}px system-ui, sans-serif`;
      ctx.fillStyle = "rgba(250,248,241,0.88)";
      ctx.fillText(`${s.elev} m`, tx, ly + 17);
    });

    ctx.restore();
  },
};

new Chart(canvas, {
  type: "line",
  data: {
    datasets: [
      {
        label: "Background ridge",
        order: 1, // drawn before the main ridge, so it sits behind it
        data: bgPts,
        parsing: false,
        fill: "start",
        backgroundColor: bgFill,
        borderColor: "transparent",
        borderWidth: 0,
        pointRadius: 0,
        tension: 0,
      },
      {
        label: "Main ridgeline",
        order: 0,
        data: mainPts,
        parsing: false,
        fill: "start",
        backgroundColor: mtFill,
        borderColor: theme === "light" ? "rgba(195,208,220,0.40)" : "rgba(70,85,105,0.40)",
        borderWidth: 1,
        pointRadius: 0,
        tension: 0,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "area-mountain-panorama · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { top: 10, bottom: 6 },
      },
      legend: { display: false },
      tooltip: { enabled: false },
    },
    scales: {
      x: {
        type: "linear",
        min: xMin,
        max: xMax,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: xStep,
          callback: (v) => COMPASS[Math.round((v - xMin) / xStep)] ?? "",
        },
        grid: { display: false },
        border: { color: t.inkSoft },
        title: { display: true, text: "Bearing — Panorama from Gornergrat", color: t.ink, font: { size: 16 } },
      },
      y: {
        min: yMin,
        max: yMax,
        ticks: { color: t.inkSoft, font: { size: 14 }, stepSize: 500, callback: (v) => `${v} m` },
        grid: { color: t.grid },
        border: { color: t.inkSoft },
        title: { display: true, text: ELEVATION, color: t.ink, font: { size: 16 } },
      },
    },
  },
  plugins: [skyPlugin, annotPlugin],
});
