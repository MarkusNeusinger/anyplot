// anyplot.ai
// heatmap-cohort-retention: Cohort Retention Heatmap
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const COHORT = "Signup cohort"; // role: cohort
const PERIOD = "Months since signup"; // role: period
const RETENTION = "Retention (%)"; // role: retention_rate
const COHORT_SIZE = "Cohort size (users)"; // role: cohort_size

// Data: replace this block with your own records, one object per row
const names = ["Jan 2024", "Feb 2024", "Mar 2024", "Apr 2024", "May 2024", "Jun 2024", "Jul 2024", "Aug 2024", "Sep 2024", "Oct 2024"];
const sizes = [4821, 5234, 4987, 5612, 6103, 5847, 5290, 5671, 6234, 5988];
// Retention decay by month; each later cohort keeps 2 points more (product improvement)
const decay = [100, 62, 45, 38, 32, 28, 24, 21, 19, 17];
// Triangular shape: the first cohort has all periods, each later one fewer
const data = names.flatMap((name, c) =>
  Array.from({ length: names.length - c }, (_, p) => ({
    [COHORT]: name,
    [PERIOD]: p,
    [RETENTION]: p === 0 ? 100 : Math.min(99, decay[p] + c * 2),
    [COHORT_SIZE]: sizes[c],
  }))
);

// Plot: reads only data and the constants above
const cohorts = [...new Set(data.map((d) => d[COHORT]))];
const periods = [...new Set(data.map((d) => d[PERIOD]))].sort((a, b) => a - b);
const sizeOf = Object.fromEntries(data.map((d) => [d[COHORT], d[COHORT_SIZE]]));
const rowLabels = cohorts.map((c) => `${c} (n=${sizeOf[c].toLocaleString("en-US")})`);
const lo = 0;
const hi = 100; // retention is a percentage

// the color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  if (!Number.isFinite(v)) return "transparent";
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};

// light or dark text, whichever reads on the cell color
const luminance = (hex) => {
  const lin = (k) => {
    const v = parseInt(hex.slice(1 + 2 * k, 3 + 2 * k), 16) / 255;
    return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * lin(0) + 0.7152 * lin(1) + 0.0722 * lin(2);
};
const textOn = (fill) => (luminance(fill) > 0.18 ? "#1A1A17" : "#F0EFE8");

// One floating-bar dataset per period: each cohort row holds a cell spanning [period - 0.5, period + 0.5]
const datasets = periods.map((p) => {
  const cell = cohorts.map((c) => data.find((d) => d[COHORT] === c && d[PERIOD] === p));
  return {
    label: `${PERIOD} ${p}`,
    data: cell.map((d) => (d ? [p - 0.5, p + 0.5] : null)),
    backgroundColor: cell.map((d) => (d ? rampAt(t.seqFields, (d[RETENTION] - lo) / (hi - lo)) : "transparent")),
    borderColor: t.pageBg,
    borderWidth: 2,
    borderSkipped: false,
    grouped: false,
    barPercentage: 1,
    categoryPercentage: 1,
    retention: cell.map((d) => (d ? d[RETENTION] : null)),
  };
});

// Percentage text inside every cell
const cellText = {
  id: "cellText",
  afterDatasetsDraw(chart) {
    const ctx = chart.ctx;
    ctx.save();
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    chart.data.datasets.forEach((ds, i) => {
      chart.getDatasetMeta(i).data.forEach((bar, j) => {
        const v = ds.retention[j];
        if (v == null) return;
        const { x, y, width, height } = bar.getProps(["x", "y", "width", "height"], true);
        ctx.font = `bold ${Math.round(Math.min(Math.abs(width) * 0.24, Math.abs(height) * 0.34))}px sans-serif`;
        ctx.fillStyle = textOn(ds.backgroundColor[j]);
        ctx.fillText(`${v}%`, x - width / 2, y);
      });
    });
    ctx.restore();
  },
};

// Color bar: the same ramp, high retention at the top
const colorBar = {
  id: "colorBar",
  afterDraw(chart) {
    const ctx = chart.ctx;
    const { top, bottom, right } = chart.chartArea;
    const x = right + 28;
    const w = 18;
    const grad = ctx.createLinearGradient(0, bottom, 0, top);
    t.seqFields.forEach(([p, c]) => grad.addColorStop(p, c));
    ctx.save();
    ctx.fillStyle = grad;
    ctx.fillRect(x, top, w, bottom - top);
    ctx.strokeStyle = t.inkSoft;
    ctx.lineWidth = 1;
    ctx.strokeRect(x, top, w, bottom - top);
    ctx.fillStyle = t.inkSoft;
    ctx.font = "14px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "middle";
    [hi, (lo + hi) / 2, lo].forEach((v, i) => ctx.fillText(`${v}%`, x + w + 8, top + ((bottom - top) * i) / 2));
    ctx.fillStyle = t.ink;
    ctx.font = "16px sans-serif";
    ctx.textAlign = "left";
    ctx.textBaseline = "bottom";
    ctx.fillText("Retention", x - 4, top - 10);
    ctx.restore();
  },
};

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "bar",
  data: { labels: rowLabels, datasets },
  options: {
    indexAxis: "y",
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: { top: 8, right: 120, bottom: 8, left: 8 } },
    plugins: {
      title: {
        display: true,
        text: "heatmap-cohort-retention · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "bold" },
        padding: { bottom: 4 },
      },
      subtitle: {
        display: true,
        text: "Monthly SaaS cohorts · later cohorts retain more users",
        color: t.inkSoft,
        font: { size: 15 },
        padding: { bottom: 18 },
      },
      legend: { display: false },
      tooltip: {
        callbacks: { label: (c) => `${c.dataset.retention[c.dataIndex]}%` },
      },
    },
    scales: {
      x: {
        type: "linear",
        min: periods[0] - 0.5,
        max: periods[periods.length - 1] + 0.5,
        afterBuildTicks: (axis) => {
          axis.ticks = periods.map((value) => ({ value }));
        },
        ticks: { color: t.inkSoft, font: { size: 14 }, callback: (v) => `Month ${v}` },
        grid: { display: false },
        border: { display: false },
        title: { display: true, text: PERIOD, color: t.ink, font: { size: 16 }, padding: { top: 10 } },
      },
      y: {
        type: "category",
        offset: true,
        ticks: { color: t.inkSoft, font: { size: 14 }, padding: 8 },
        grid: { display: false },
        border: { display: false },
        title: { display: true, text: COHORT, color: t.ink, font: { size: 16 } },
      },
    },
  },
  plugins: [cellText, colorBar],
});
