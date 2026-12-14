// anyplot.ai
// bump-basic: Basic Bump Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-24

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TEAM = "Team"; // role: entity
const MATCHWEEK = "Matchweek"; // role: period
const RANK = "League Position (1 = top)"; // role: rank

// Data: a regional football league table, rank per team across matchweeks
const rankTable = {
  Falcons: [3, 2, 1, 1, 2, 1, 1, 1],
  Comets: [1, 1, 2, 2, 1, 2, 3, 2],
  Vipers: [2, 3, 3, 4, 4, 3, 2, 3],
  Titans: [5, 4, 4, 3, 3, 4, 4, 4],
  Wolves: [4, 5, 6, 5, 6, 6, 5, 5],
  Sharks: [6, 6, 5, 6, 5, 5, 6, 6],
};
const data = Object.entries(rankTable).flatMap(([team, ranks]) =>
  ranks.map((rank, i) => ({ [TEAM]: team, [MATCHWEEK]: `MW${i + 1}`, [RANK]: rank }))
);

// Plot: reads only data and the constants above
const teams = [...new Set(data.map((d) => d[TEAM]))];
const matchweeks = [...new Set(data.map((d) => d[MATCHWEEK]))];
const symbols = ["circle", "diamond", "square", "triangle", "triangle-down", "circle"];

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    marginRight: 130,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "bump-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories: matchweeks,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: MATCHWEEK, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    title: { text: RANK, style: { color: t.inkSoft, fontSize: "16px" } },
    min: 1,
    max: teams.length,
    tickInterval: 1,
    allowDecimals: false,
    reversed: true,
    gridLineColor: t.grid,
    lineColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: { enabled: false },
  tooltip: { headerFormat: "<b>{point.key}</b><br/>", pointFormat: "{series.name}: rank {point.y}" },
  plotOptions: {
    series: {
      animation: false,
      lineWidth: 2.5,
      marker: { radius: 5 },
      dataLabels: { enabled: false, crop: false, overflow: "allow" },
    },
  },
  series: teams.map((team, s) => ({
    name: team,
    marker: { symbol: symbols[s % symbols.length] },
    data: matchweeks.map((mw, i) => {
      const rank = data.find((d) => d[TEAM] === team && d[MATCHWEEK] === mw)?.[RANK] ?? null;
      return i === matchweeks.length - 1
        ? {
            y: rank,
            dataLabels: {
              enabled: true,
              align: "left",
              x: 10,
              format: team,
              style: { color: t.ink, fontSize: "14px", fontWeight: "600", textOutline: "none" },
            },
          }
        : { y: rank };
    }),
  })),
});
