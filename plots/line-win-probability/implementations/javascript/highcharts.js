// anyplot.ai
// line-win-probability: Win Probability Chart
// Library: highcharts 12.6.0 | JavaScript 22.22.3
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-06-21

//# anyplot-orientation: landscape

const t = window.ANYPLOT_TOKENS;
const THEME = window.ANYPLOT_THEME;

// Deterministic LCG for reproducible play-by-play data
function lcg(seed) {
  let s = seed >>> 0;
  return () => {
    s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
    return s / 0x100000000;
  };
}

// Constants
const EVEN_ODDS = 50;  // win probability (%) at which neither team leads

// Columns: set these to your data's column names
const PLAY = "Play number";  // role: game_time
const WIN_PROB = "Home win probability (%)";  // role: win_probability
const EVENT = "Scoring event";  // role: event

// Data: replace this block with your own records, one row per play
const rand = lcg(42);
const keyPlays = [  // [play, win-probability swing, label]
  [18, 0.22, "Home TD"],
  [36, -0.20, "Away TD"],
  [55, -0.14, "Away FG"],
  [72, 0.21, "Home TD"],
  [89, -0.27, "Pick-six"],
  [113, 0.38, "Game-winning TD"],
];
const TOTAL_PLAYS = 120;
let wp = 0.5;
const winProb = [];
for (let i = 0; i <= TOTAL_PLAYS; i++) {
  winProb.push(i === TOTAL_PLAYS ? 99.2 : parseFloat((wp * 100).toFixed(1)));
  const swing = keyPlays.find((p) => p[0] === i);
  const noise = (rand() - 0.5) * 0.036;
  const meanRevert = (0.5 - wp) * 0.018;
  wp = Math.min(0.99, Math.max(0.01, wp + (swing ? swing[1] : 0) + noise + meanRevert));
}
const data = winProb.map((p, i) => {
  const play = keyPlays.find((k) => k[0] === i - 1);  // label sits one play after the swing
  return { [PLAY]: i, [WIN_PROB]: p, [EVENT]: play ? play[2] : null };
});

// Plot: reads only data and the constants above
const lastPlay = Math.max(...data.map((d) => d[PLAY]));
const quarterTicks = [0, 1, 2, 3, 4].map((q) => (lastPlay * q) / 4);
const quarterNames = { 0: "Start", 1: "Q2", 2: "Q3", 3: "Q4", 4: "Final" };

const seriesData = data.map((d) => {
  const point = { x: d[PLAY], y: d[WIN_PROB] };
  if (d[EVENT] != null) {
    point.marker = { enabled: true, radius: 5, fillColor: t.ink, lineWidth: 2, lineColor: t.pageBg };
    point.dataLabels = {
      enabled: true,
      useHTML: false,
      format: d[EVENT],
      style: { color: t.inkSoft, fontSize: "13px", fontWeight: "normal", textOutline: "none" },
      y: d[WIN_PROB] > EVEN_ODDS ? -16 : 26,
      align: "center",
    };
  }
  return point;
});

// Quarter boundary dotted lines (the x-axis labels already name Q2/Q3/Q4)
const quarterLines = quarterTicks.slice(1, -1).map((q) => ({
  value: q,
  color: t.grid,
  dashStyle: "dot",
  width: 1,
  zIndex: 2,
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "area",
    plotBorderWidth: 0,
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    marginTop: 90,
    marginBottom: 72,
    marginLeft: 88,
    marginRight: 32,
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "line-win-probability · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  subtitle: {
    text: "Home 21 – Away 17  |  NFL AFC Wild Card",
    style: { color: t.inkSoft, fontSize: "14px" },
  },
  xAxis: {
    min: 0,
    max: lastPlay,
    tickPositions: quarterTicks,
    title: {
      text: PLAY,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: {
      style: { color: t.inkSoft, fontSize: "13px" },
      formatter() {
        const q = quarterTicks.indexOf(this.value);
        return q >= 0 ? quarterNames[q] : String(this.value);
      },
    },
    plotLines: quarterLines,
  },
  yAxis: {
    min: 0,
    max: 100,
    tickInterval: 25,
    title: {
      text: "Home win probability",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    gridLineColor: t.grid,
    labels: {
      format: "{value}%",
      style: { color: t.inkSoft, fontSize: "13px" },
    },
    plotLines: [{
      value: EVEN_ODDS,
      color: t.inkSoft,
      width: 1.5,
      zIndex: 5,
      label: {
        text: `${EVEN_ODDS}%`,
        align: "right",
        x: -8,
        style: { color: t.inkSoft, fontSize: "13px" },
      },
    }],
  },
  legend: { enabled: false },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false },
    area: {
      threshold: EVEN_ODDS,
      color: t.palette[0],          // Brand green — home team leading
      negativeColor: t.palette[4],  // Matte red — home team trailing
      fillOpacity: THEME === "dark" ? 0.32 : 0.38,
      lineWidth: 2.5,
      dataLabels: { enabled: false },
      marker: {
        enabled: false,
        states: { hover: { enabled: false } },
      },
    },
  },
  series: [{
    name: WIN_PROB,
    data: seriesData,
  }],
});
