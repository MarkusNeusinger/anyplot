// anyplot.ai
// line-retention-cohort: User Retention Curve by Cohort
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const WEEK = "Weeks since signup";  // role: time_period
const RETENTION = "Retention rate (%)";  // role: retention_rate
const COHORT = "Cohort";  // role: cohort
const COHORT_SIZE = "Cohort size";  // role: cohort_size

// Constants
const BENCHMARK = 20;  // retention threshold drawn as a dashed reference line

// Data: replace this block with your own records, one object per row
const cohortRows = [
  { [COHORT]: "Jan 2025", [COHORT_SIZE]: 1245, retention: [100, 72, 58, 50, 45, 41, 37, 34, 31, 29, 27, 24, 21] },
  { [COHORT]: "Feb 2025", [COHORT_SIZE]: 1387, retention: [100, 74, 61, 53, 48, 44, 40, 37, 34, 32, 30, 27, 24] },
  { [COHORT]: "Mar 2025", [COHORT_SIZE]: 1521, retention: [100, 77, 64, 56, 51, 47, 43, 40, 37, 35, 33, 30, 27] },
  { [COHORT]: "Apr 2025", [COHORT_SIZE]: 1683, retention: [100, 80, 68, 60, 55, 51, 47, 44, 41, 38, 36, 33, 30] },
  { [COHORT]: "May 2025", [COHORT_SIZE]: 1892, retention: [100, 83, 72, 64, 59, 55, 51, 48, 45, 42, 40, 37, 34] },
];
const data = cohortRows.flatMap((c) =>
  c.retention.map((r, week) => ({
    [WEEK]: week,
    [RETENTION]: r,
    [COHORT]: c[COHORT],
    [COHORT_SIZE]: c[COHORT_SIZE],
  })),
);

// Plot: reads only data and the constants above
const weeks = [...new Set(data.map((d) => d[WEEK]))].sort((a, b) => a - b);
const cohorts = [...new Set(data.map((d) => d[COHORT]))];

const datasets = [
  ...cohorts.map((cohort, i) => {
    const rows = data.filter((d) => d[COHORT] === cohort);
    return {
      label: `${cohort} (n=${rows[0][COHORT_SIZE].toLocaleString("en-US")})`,
      data: weeks.map((w) => rows.find((d) => d[WEEK] === w)?.[RETENTION] ?? null),
      borderColor: t.palette[i],
      // thicker lines for newer cohorts to emphasize recent improvements
      borderWidth: 2 + 0.5 * i,
      pointRadius: 3,
      pointBackgroundColor: t.palette[i],
      fill: false,
      tension: 0.3,
    };
  }),
  // retention benchmark: drawn behind the curves (higher order paints first)
  {
    label: `${BENCHMARK}% Benchmark`,
    data: weeks.map(() => BENCHMARK),
    borderColor: t.inkSoft,
    borderWidth: 1.5,
    borderDash: [8, 4],
    pointRadius: 0,
    pointStyle: "line",
    fill: false,
    tension: 0,
    order: cohorts.length + 1,
  },
];

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "line",
  data: {
    labels: weeks,
    datasets,
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "line-retention-cohort · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "500" },
        padding: { bottom: 16 },
      },
      legend: {
        labels: {
          color: t.ink,
          font: { size: 16 },
          usePointStyle: true,
          padding: 16,
        },
      },
    },
    scales: {
      x: {
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: {
          display: true,
          text: WEEK,
          color: t.ink,
          font: { size: 15 },
          padding: { top: 8 },
        },
      },
      y: {
        min: 0,
        max: 100,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          callback: (v) => v + "%",
          stepSize: 20,
        },
        grid: { color: t.grid },
        title: {
          display: true,
          text: RETENTION,
          color: t.ink,
          font: { size: 15 },
          padding: { bottom: 8 },
        },
      },
    },
  },
});
