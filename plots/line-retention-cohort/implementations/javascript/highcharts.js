// anyplot.ai
// line-retention-cohort: User Retention Curve by Cohort
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-06-20
//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;

// Constants
const TARGET = 20; // key retention threshold (percent) drawn as a dashed reference line

// Columns: set these to your data's column names
const WEEK = "Weeks Since Signup"; // role: time_period
const RETENTION = "Retention Rate (%)"; // role: retention_rate
const COHORT = "Cohort"; // role: cohort
const COHORT_SIZE = "Cohort size"; // role: cohort_size

// Data: monthly signup cohorts tracked weekly, one row per cohort and week
// Shows improving retention as product onboarding was refined over Q1 2025
const cohortCurves = [
  { label: "Jan 2025", n: 1245, curve: [100, 62, 43, 32, 26, 22, 19, 17, 16, 15, 14, 14, 13] },
  { label: "Feb 2025", n: 1387, curve: [100, 65, 47, 36, 30, 25, 22, 20, 18, 17, 16, 16, 15] },
  { label: "Mar 2025", n: 1523, curve: [100, 70, 53, 42, 35, 31, 28, 26, 24, 23, 22, 22, 21] },
  { label: "Apr 2025", n: 1641, curve: [100, 74, 58, 48, 41, 37, 34, 32, 30, 29, 28, 28, 27] },
];
const data = cohortCurves.flatMap((c) =>
  c.curve.map((value, week) => ({
    [WEEK]: week,
    [RETENTION]: value,
    [COHORT]: c.label,
    [COHORT_SIZE]: c.n,
  })),
);

// Plot: reads only data and the constants above
const cohorts = [...new Set(data.map((d) => d[COHORT]))];
const weeks = data.map((d) => d[WEEK]);

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "spline",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginRight: 60,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "line-retention-cohort · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: {
      text: WEEK,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    tickInterval: 1,
    min: Math.min(...weeks),
    max: Math.max(...weeks),
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    gridLineColor: "transparent",
  },
  yAxis: {
    title: {
      text: RETENTION,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    min: 0,
    max: 100,
    tickInterval: 20,
    gridLineColor: t.grid,
    labels: {
      style: { color: t.inkSoft, fontSize: "14px" },
      format: "{value}%",
    },
    plotLines: [
      {
        value: TARGET,
        color: t.inkSoft,
        dashStyle: "Dash",
        width: 1.5,
        label: {
          text: `${TARGET}% target`,
          style: { color: t.inkSoft, fontSize: "14px" },
          align: "left",
          x: 8,
        },
        zIndex: 3,
      },
    ],
  },
  legend: {
    enabled: true,
    layout: "horizontal",
    align: "center",
    verticalAlign: "bottom",
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  responsive: {
    rules: [
      {
        condition: { maxWidth: 900 },
        chartOptions: {
          legend: {
            layout: "vertical",
            align: "right",
            verticalAlign: "middle",
          },
        },
      },
    ],
  },
  plotOptions: {
    series: { animation: false },
    spline: {
      marker: {
        enabled: true,
        symbol: "circle",
      },
      dataLabels: {
        enabled: true,
        crop: false,
        overflow: "none",
        formatter: function () {
          if (this.point.index === this.series.data.length - 1) {
            return `${this.y}%`;
          }
          return null;
        },
        align: "left",
        x: 8,
        style: {
          color: t.inkSoft,
          fontSize: "12px",
          fontWeight: "600",
          textOutline: "none",
        },
      },
    },
  },
  series: cohorts.map((cohort, i) => {
    const rows = data.filter((d) => d[COHORT] === cohort);
    // Older cohorts fainter and thinner: recency runs from 0 (oldest) to 1 (newest)
    const recency = cohorts.length > 1 ? i / (cohorts.length - 1) : 1;
    const lineWidth = 1.5 + 1.5 * recency;
    return {
      name: `${cohort} (n=${rows[0][COHORT_SIZE].toLocaleString("en-US")})`,
      data: rows.map((d) => [d[WEEK], d[RETENTION]]),
      color: t.palette[i],
      opacity: 0.55 + 0.45 * recency,
      lineWidth,
      marker: {
        fillColor: t.palette[i],
        radius: recency === 1 ? 6 : 5,
      },
    };
  }),
});
