// anyplot.ai
// count-basic: Basic Count Plot
// Library: highcharts 12.6.0 | JavaScript 22.23.1
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-11

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const GENRE = "Genre"; // role: category
const COUNT_TITLE = "Checkouts"; // y-axis title for the counted rows

// Data: replace this block with your own records, one object per row (one checkout each)
const data = (() => {
  let state = 42;
  const random = () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
  const genres = ["Fiction", "Fantasy", "Mystery", "Sci-Fi", "Biography", "Romance", "History", "Poetry"];
  const weights = [0.22, 0.18, 0.15, 0.13, 0.1, 0.09, 0.07, 0.06];
  const cumulative = weights.map((_, i) => weights.slice(0, i + 1).reduce((a, b) => a + b, 0));
  return Array.from({ length: 1200 }, () => {
    const r = random();
    return { [GENRE]: genres[cumulative.findIndex((c) => r <= c)] };
  });
})();

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[GENRE] != null);
const tally = new Map();
rows.forEach((d) => tally.set(d[GENRE], (tally.get(d[GENRE]) ?? 0) + 1));
const sorted = [...tally.entries()].sort((a, b) => b[1] - a[1]);
const total = rows.length;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "column",
    backgroundColor: "transparent",
    animation: false,
    spacingRight: 25,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "count-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories: sorted.map(([genre]) => genre),
    title: { text: GENRE, style: { color: t.inkSoft, fontSize: "16px" } },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  yAxis: {
    title: { text: COUNT_TITLE, style: { color: t.inkSoft, fontSize: "16px" } },
    min: 0,
    allowDecimals: false,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { enabled: false },
  plotOptions: {
    series: { animation: false },
    column: {
      borderWidth: 0,
      borderRadius: 4,
      color: t.palette[0],
      dataLabels: {
        enabled: true,
        crop: false,
        overflow: "allow",
        color: t.ink,
        style: { fontSize: "14px", fontWeight: "500", textOutline: "none" },
        formatter: function () {
          return `${this.y} (${((this.y / total) * 100).toFixed(0)}%)`;
        },
      },
    },
  },
  series: [{ name: COUNT_TITLE, data: sorted.map(([, count]) => count) }],
});
