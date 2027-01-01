// anyplot.ai
// line-win-probability: Win Probability Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const MINUTE = "Game Time (minutes)"; // role: game_time
const WIN_PROB = "Home Team Win Probability (%)"; // role: win_probability

// Constants: annotation content for the sample game
const HOME_TEAM = "Harbor Hawks";
const AWAY_TEAM = "Summit Bears";
const FINAL_SCORE = [112, 101];
const BASELINE = 50; // even odds
const EVENTS = [
  { minute: 13, team: AWAY_TEAM, label: `${AWAY_TEAM} run`, dir: 1, align: "right" },
  { minute: 21, team: AWAY_TEAM, label: `${AWAY_TEAM} +6`, dir: 1, align: "center" },
  { minute: 27, team: HOME_TEAM, label: "Hawks 3-PTR", dir: 1, align: "left" },
  { minute: 39, team: HOME_TEAM, label: "Hawks putback", dir: -1, align: "right" },
];

// Data: replace this block with your own records, one object per row
const data = (() => {
  // Fixed-seed LCG for reproducible noise
  let seed = 42;
  const lcg = () => {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    return seed / 4294967295;
  };
  // Narrative: home team trails in Q2, stages a comeback, seals the win in Q4
  const trendAt = (m) => {
    if (m < 4) return 0.5 + m * 0.01;
    if (m < 12) return 0.54 + (m - 4) * 0.004;
    if (m < 18) return 0.572 - (m - 12) * 0.042;
    if (m < 24) return 0.32 - (m - 18) * 0.005;
    if (m < 30) return 0.29 + (m - 24) * 0.038;
    if (m < 36) return 0.518 + (m - 30) * 0.008;
    if (m < 42) return 0.566 + (m - 36) * 0.038;
    // Closing run: ~93 % at minute 45, ~98 % at minute 47, 100 % at the final buzzer
    if (m < 45) return 0.794 + (m - 42) * 0.0453;
    if (m < 47) return 0.93 + (m - 45) * 0.025;
    return 0.98 + (m - 47) * 0.02;
  };
  const n = 97; // one point per 30 seconds of a 48-minute game
  return Array.from({ length: n }, (_, i) => {
    const m = (i / (n - 1)) * 48;
    // Noise fades out after minute 42 so the line converges on the 100 % finish
    const noise = (lcg() - 0.5) * 0.055 * (m <= 42 ? 1 : Math.max(0, (48 - m) / 6) ** 2);
    const prob = Math.min(1, Math.max(0.02, trendAt(m) + noise));
    return { [MINUTE]: +m.toFixed(2), [WIN_PROB]: +(prob * 100).toFixed(1) };
  });
})();

// Plot: reads only data and the constants above
const minutes = data.map((d) => d[MINUTE]);
const xMin = Math.min(...minutes);
const xMax = Math.max(...minutes);
const quarterLen = (xMax - xMin) / 4;
const points = data.map((d) => ({ x: d[MINUTE], y: d[WIN_PROB] }));
const refLine = points.map((p) => ({ x: p.x, y: BASELINE }));

// Imprint palette: home team = brand green, away team = matte red (semantic: win/loss)
const homeColor = t.palette[0]; // #009E73
const awayColor = t.palette[4]; // #AE3030
const HOME_FILL = "rgba(0, 158, 115, 0.22)";
const AWAY_FILL = "rgba(174, 48, 48, 0.22)";

// Quarter boundary + event annotation plugin
const quarterPlugin = {
  id: "quarters",
  afterDraw(chart) {
    const { ctx, chartArea: ca, scales } = chart;
    ctx.save();

    // Quarter dividers
    [1, 2, 3].forEach((q) => {
      const x = scales.x.getPixelForValue(xMin + q * quarterLen);
      ctx.beginPath();
      ctx.setLineDash([7, 5]);
      ctx.strokeStyle = t.inkSoft + "70";
      ctx.lineWidth = 1.5;
      ctx.moveTo(x, ca.top);
      ctx.lineTo(x, ca.bottom);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = t.inkSoft;
      ctx.font = "bold 14px sans-serif";
      ctx.textAlign = "left";
      ctx.fillText(`Q${q + 1}`, x + 5, ca.top + 20);
    });

    // Q1 label
    ctx.setLineDash([]);
    ctx.fillStyle = t.inkSoft;
    ctx.font = "bold 14px sans-serif";
    ctx.textAlign = "left";
    ctx.fillText("Q1", scales.x.getPixelForValue(xMin) + 5, ca.top + 20);

    // Scoring event annotations: dot + dashed connector + label
    EVENTS.forEach(ev => {
      const closest = points.reduce((best, p) =>
        Math.abs(p.x - ev.minute) < Math.abs(best.x - ev.minute) ? p : best
      );
      const ex = scales.x.getPixelForValue(closest.x);
      const ey = scales.y.getPixelForValue(closest.y);
      const color = ev.team === AWAY_TEAM ? awayColor : homeColor;
      const dir = ev.dir;
      const connLen = 24;

      // Dot on data line
      ctx.beginPath();
      ctx.arc(ex, ey, 4, 0, Math.PI * 2);
      ctx.fillStyle = color;
      ctx.fill();

      // Dashed connector
      ctx.beginPath();
      ctx.strokeStyle = color;
      ctx.lineWidth = 1;
      ctx.setLineDash([3, 3]);
      ctx.moveTo(ex, ey);
      ctx.lineTo(ex, ey + dir * connLen);
      ctx.stroke();
      ctx.setLineDash([]);

      // Event label
      ctx.fillStyle = t.ink;
      ctx.font = "14px sans-serif";
      ctx.textAlign = ev.align;
      const labelY = dir < 0 ? ey - connLen - 6 : ey + connLen + 12;
      const shift = ev.align === "right" ? 6 : ev.align === "left" ? -6 : 0;
      ctx.fillText(ev.label, ex + shift, labelY);
    });

    // HOME / AWAY directional labels
    // Right edge sits just left of the Q4 divider, clear of the closing run
    const cueRight = scales.x.getPixelForValue(xMin + 3 * quarterLen) - 10;
    ctx.font = "bold 14px sans-serif";
    ctx.textAlign = "right";
    ctx.fillStyle = homeColor;
    ctx.fillText("HOME WINS ↑", cueRight, ca.top + 22);
    ctx.fillStyle = awayColor;
    ctx.fillText("AWAY WINS ↓", cueRight, ca.bottom - 14);

    // Final score
    ctx.fillStyle = t.ink;
    ctx.font = "bold 15px sans-serif";
    ctx.textAlign = "right";
    ctx.fillText(`Final: ${HOME_TEAM} ${FINAL_SCORE[0]} – ${AWAY_TEAM} ${FINAL_SCORE[1]}`, cueRight, ca.top + 44);

    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: {
    datasets: [
      {
        label: `${HOME_TEAM} win probability`,
        data: points,
        borderColor: homeColor,
        backgroundColor: homeColor,
        borderWidth: 2.5,
        pointRadius: 0,
        fill: {
          target: { value: BASELINE },
          above: HOME_FILL,
          below: AWAY_FILL,
        },
        tension: 0.3,
      },
      {
        label: "_ref50",
        data: refLine,
        borderColor: t.inkSoft + "90",
        borderWidth: 1.5,
        borderDash: [8, 5],
        pointRadius: 0,
        fill: false,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 30, right: 32, bottom: 20, left: 10 } },
    interaction: { mode: "nearest", axis: "x", intersect: false },
    plugins: {
      tooltip: {
        filter: (item) => item.datasetIndex === 0,
        callbacks: {
          title: (items) => `Minute ${items[0].parsed.x.toFixed(1)}`,
          label: (item) => `${HOME_TEAM} win probability: ${item.parsed.y.toFixed(1)}%`,
        },
      },
      title: {
        display: true,
        text: "line-win-probability · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "600" },
        padding: { bottom: 20 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          filter: item => !item.text.startsWith("_"),
        },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: xMin,
        max: xMax,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: quarterLen / 2,
          callback: v => `${v}'`,
        },
        border: { display: false },
        grid: { color: t.grid },
        title: {
          display: true,
          text: MINUTE,
          color: t.ink,
          font: { size: 16 },
        },
      },
      y: {
        min: 0,
        max: 100,
        border: { display: false },
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          stepSize: 25,
          callback: v => `${v}%`,
        },
        grid: { color: t.grid },
        title: {
          display: true,
          text: WIN_PROB,
          color: t.ink,
          font: { size: 16 },
        },
      },
    },
  },
  plugins: [quarterPlugin],
});
