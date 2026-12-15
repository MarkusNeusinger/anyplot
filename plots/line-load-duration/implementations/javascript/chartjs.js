// anyplot.ai
// line-load-duration: Load Duration Curve for Energy Systems
// Library: chartjs 4.4.7 | JavaScript 22.22.3
// Quality: pending | Created: 2026-06-10

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const HOUR = "Duration (hours)"; // role: hour
const LOAD = "Electrical Load (MW)"; // role: load_mw

// Data
const POINTS = 876; // deterministic synthetic annual load profile: 876 × 10 h = 8,760 h/year
const data = Array.from({ length: POINTS }, (_, i) => {
  const r = i / (POINTS - 1); // normalized 0–1
  let mw;
  if (r < 0.1) {
    mw = 1200 - 300 * (r / 0.1); // Peak:         1200 → 900 MW
  } else if (r < 0.6) {
    mw = 900 - 380 * ((r - 0.1) / 0.5); // Intermediate:  900 → 520 MW
  } else {
    mw = 520 - 120 * ((r - 0.6) / 0.4); // Base:          520 → 400 MW
  }
  return { [HOUR]: i * 10, [LOAD]: Math.round(mw) };
});

// Plot
const N = data.length;
const hours = data.map((d) => d[HOUR]);
const stepHours = N > 1 ? hours[1] - hours[0] : 10; // hours each point stands for
const loads = data.map((d) => d[LOAD]);
const peakLoad = Math.max(...loads);

// Region boundaries as shares of the ranked hours: peak = top 10 %, base = bottom 40 %
const PEAK_END = Math.round(N * 0.1);
const INTER_END = Math.round(N * 0.6);

// Total annual energy (area under curve, GWh)
const totalGWh = Math.round(loads.reduce((s, v) => s + v * stepHours, 0) / 1000);

// Region fill arrays — null outside each region so Chart.js creates clean fill gaps
const fillPeak  = loads.map((v, i) => (i < PEAK_END                    ? v : null));
const fillInter = loads.map((v, i) => (i >= PEAK_END && i < INTER_END  ? v : null));
const fillBase  = loads.map((v, i) => (i >= INTER_END                  ? v : null));

// Horizontal dashed capacity-tier lines at the region boundaries' loads
const capBase = loads[INTER_END];
const capInter = loads[PEAK_END];
const cap520 = Array(N).fill(capBase);  // base / intermediate boundary
const cap900 = Array(N).fill(capInter); // intermediate / peak boundary

// Rgba helper — avoids 8-char hex, safe in all Chromium builds
const rgba = (hex, a) => {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r},${g},${b},${a})`;
};

// Mount
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

const title = "line-load-duration · javascript · chartjs · anyplot.ai";

new Chart(canvas, {
  type: "line",
  data: {
    labels: hours,
    datasets: [
      // Region fills — base first so palette[0] = #009E73 is the first dataset
      {
        label: "Base Load",
        data: fillBase,
        backgroundColor: rgba(t.palette[0], 0.28),
        borderColor: "transparent",
        borderWidth: 0,
        fill: "origin",
        pointRadius: 0,
        spanGaps: false,
        tension: 0,
      },
      {
        label: "Intermediate Load",
        data: fillInter,
        backgroundColor: rgba(t.palette[2], 0.28),
        borderColor: "transparent",
        borderWidth: 0,
        fill: "origin",
        pointRadius: 0,
        spanGaps: false,
        tension: 0,
      },
      {
        label: "Peak Load",
        data: fillPeak,
        backgroundColor: rgba(t.palette[4], 0.28),  // matte red — semantic: peak/critical
        borderColor: "transparent",
        borderWidth: 0,
        fill: "origin",
        pointRadius: 0,
        spanGaps: false,
        tension: 0,
      },
      // Horizontal capacity-tier dashed lines
      {
        label: `Base Capacity (${capBase} MW)`,
        data: cap520,
        borderColor: t.palette[0],
        borderWidth: 1.5,
        borderDash: [10, 6],
        pointRadius: 0,
        fill: false,
        tension: 0,
      },
      {
        label: `Intermediate Capacity (${capInter} MW)`,
        data: cap900,
        borderColor: t.palette[4],
        borderWidth: 1.5,
        borderDash: [10, 6],
        pointRadius: 0,
        fill: false,
        tension: 0,
      },
      // Main load duration curve
      {
        label: "Hourly Load",
        data: loads,
        borderColor: t.ink,
        borderWidth: 2.5,
        pointRadius: 0,
        fill: false,
        tension: 0.25,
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
        text: title,
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { top: 4, bottom: 20 },
      },
      legend: {
        display: true,
        labels: {
          color: t.inkSoft,
          font: { size: 14 },
          // Show only capacity lines + main load curve; hide fill-only datasets
          filter: (item) => item.datasetIndex >= 3,
          usePointStyle: true,
          pointStyleWidth: 32,
          padding: 22,
        },
      },
    },
    scales: {
      x: {
        title: {
          display: true,
          text: HOUR,
          color: t.ink,
          font: { size: 16, weight: "500" },
          padding: { top: 10 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          maxTicksLimit: 10,
          callback: (val, idx) => `${(hours[idx] ?? val).toLocaleString("en-US")}h`,
        },
        grid: { color: t.grid },
        border: { display: false },
      },
      y: {
        title: {
          display: true,
          text: LOAD,
          color: t.ink,
          font: { size: 16, weight: "500" },
          padding: { bottom: 10 },
        },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (v) => `${v} MW`,
          maxTicksLimit: 8,
        },
        grid: { color: t.grid },
        min: 0,
        max: peakLoad * 1.125,
        border: { display: false },
      },
    },
    layout: {
      padding: { left: 10, right: 40, top: 10, bottom: 10 },
    },
  },
  plugins: [
    {
      id: "regionAnnotations",
      afterDraw(chart) {
        const ctx = chart.ctx;
        const { chartArea, scales } = chart;
        const xScale = scales.x;
        const yScale = scales.y;

        ctx.save();

        // Clip to chart area to keep annotations inside the plot
        ctx.beginPath();
        ctx.rect(
          chartArea.left,
          chartArea.top,
          chartArea.right - chartArea.left,
          chartArea.bottom - chartArea.top
        );
        ctx.clip();

        // Region label pills (centered in each time + load range)
        // Each pill sits at the middle of its region, inside the fill, below the curve
        const mid = (a, b) => Math.round((a + b) / 2);
        const regions = [
          { text: "PEAK",         idx: mid(0, PEAK_END),       color: t.palette[4] },
          { text: "INTERMEDIATE", idx: mid(PEAK_END, INTER_END), color: t.palette[2] },
          { text: "BASE LOAD",    idx: mid(INTER_END, N - 1),  color: t.palette[0] },
        ];

        ctx.font = "bold 15px system-ui, -apple-system, sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";

        regions.forEach(({ text, idx, color }) => {
          // Category scale uses indices (0–875), not raw hour values
          const px = xScale.getPixelForValue(idx);
          const py = yScale.getPixelForValue(loads[idx] - peakLoad * 0.09);
          const m = ctx.measureText(text);
          const padX = 10;
          const bw = m.width + padX * 2;
          const bh = 30;

          ctx.fillStyle = t.elevatedBg;
          ctx.beginPath();
          ctx.roundRect(px - bw / 2, py - bh / 2, bw, bh, 4);
          ctx.fill();

          ctx.fillStyle = color;
          ctx.fillText(text, px, py);
        });

        ctx.restore();

        // Energy annotation — upper-right, outside clip
        ctx.save();

        const annotText = `Total Annual Energy: ${totalGWh.toLocaleString()} GWh`;
        ctx.font = "500 14px system-ui, -apple-system, sans-serif";
        ctx.textAlign = "right";
        ctx.textBaseline = "middle";

        const am = ctx.measureText(annotText);
        const apX = 14;
        const apY = 8;
        const abw = am.width + apX * 2;
        const abh = 34;
        const ax = chartArea.right - 16;
        const ay = chartArea.top + 24;

        ctx.fillStyle = t.elevatedBg;
        ctx.strokeStyle = t.grid;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.roundRect(ax - abw, ay - abh / 2, abw, abh, 4);
        ctx.fill();
        ctx.stroke();

        ctx.fillStyle = t.ink;
        ctx.fillText(annotText, ax - apX, ay);

        ctx.restore();
      },
    },
  ],
});
