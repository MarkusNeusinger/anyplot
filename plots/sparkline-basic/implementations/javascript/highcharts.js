// anyplot.ai
// sparkline-basic: Basic Sparkline
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Deterministic LCG (the browser has no seeded RNG)
function lcg(seed) {
  let state = seed % 2147483647;
  if (state <= 0) state += 2147483646;
  return function () {
    state = (state * 48271) % 2147483647;
    return (state - 1) / 2147483646;
  };
}

// Columns: set these to your data's column names
const USERS = "Daily active users (thousands)"; // role: values

// Data: replace this block with your own records, one object per row
const rand = lcg(42);
let level = 58;
const data = Array.from({ length: 60 }, () => {
  level = Math.max(30, level + 0.35 + (rand() - 0.5) * 4.5);
  return { [USERS]: Math.round(level * 10) / 10 };
});

// Plot: reads only data and the constants above
const values = data.map((d) => d[USERS]);
const lowest = Math.min(...values.filter((v) => v != null));
const highest = Math.max(...values.filter((v) => v != null));
const minIndex = values.indexOf(lowest);
const maxIndex = values.indexOf(highest);
const lastIndex = values.length - 1;

const referenceMarker = {
  enabled: true,
  radius: 5,
  fillColor: t.ink,
  lineColor: t.pageBg,
  lineWidth: 1.5,
};

const seriesData = values.map((value, index) => {
  if (index === lastIndex) {
    return {
      y: value,
      marker: { enabled: true, radius: 7, fillColor: t.palette[0], lineColor: t.pageBg, lineWidth: 2 },
      dataLabels: {
        enabled: true,
        format: `${value}K`,
        align: "left",
        verticalAlign: "middle",
        x: 16,
        crop: false,
        overflow: "allow",
        style: { color: t.ink, fontSize: "18px", fontWeight: "600", textOutline: "none" },
      },
    };
  }
  if (index === 0 || index === minIndex || index === maxIndex) {
    return { y: value, marker: referenceMarker };
  }
  return value;
});

const title = "Daily Active Users · sparkline-basic · javascript · highcharts · anyplot.ai";
const titleFontSize = Math.round(22 * Math.min(1, 67 / title.length));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "area",
    backgroundColor: "transparent",
    animation: false,
    // Wide and short plot area (about 5:1) centred on the canvas
    margin: [300, 120, 300, 40],
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: title,
    align: "left",
    x: 40,
    y: 40,
    style: { color: t.ink, fontSize: `${titleFontSize}px`, fontWeight: "600" },
  },
  xAxis: { visible: false },
  yAxis: {
    visible: false,
    startOnTick: false,
    endOnTick: false,
    min: lowest,
    max: highest,
    // The data's own range, so the line spans the full height of the frame
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderWidth: 0,
    style: { color: t.ink, fontSize: "14px" },
    // Day heading, then the series name and the value with its thousands stated once
    formatter() {
      return `<b>Day ${this.point.index + 1}</b><br/>Daily active users: ${this.y.toFixed(1)}K`;
    },
  },
  plotOptions: {
    series: { animation: false },
    area: {
      lineWidth: 2.5,
      color: t.palette[0],
      threshold: lowest,
      fillColor: {
        linearGradient: { x1: 0, y1: 0, x2: 0, y2: 1 },
        stops: [
          [0, Highcharts.color(t.palette[0]).setOpacity(0.28).get()],
          [1, Highcharts.color(t.palette[0]).setOpacity(0.02).get()],
        ],
      },
      marker: { enabled: false },
    },
  },
  series: [{ name: USERS, data: seriesData }],
});
