// anyplot.ai
// campbell-basic: Campbell Diagram
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-24

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SPEED = "Rotational Speed (RPM)"; // role: speed
const FREQUENCY = "Natural Frequency (Hz)"; // role: frequency_mode_
const MODES = ["1st Bending (Forward)", "1st Bending (Backward)", "2nd Bending", "1st Torsional"]; // role: frequency_mode_
const ORDERS = [1, 2, 3]; // role: engine_order

// Data: replace this block with your own records, one object per speed step,
// one column per natural-frequency mode
// Natural frequencies in Hz at zero speed and at top speed (linear gyroscopic
// trend: forward whirl stiffens, backward whirl softens, higher modes drift)
const modeEnds = [
  [20, 27],
  [20, 14],
  [70, 75],
  [90, 92],
];
const MAX_SPEED = 4000; // RPM
const STEPS = 60;
const data = Array.from({ length: STEPS + 1 }, (_, i) => {
  const share = i / STEPS;
  const row = { [SPEED]: share * MAX_SPEED };
  MODES.forEach((name, k) => {
    const [start, end] = modeEnds[k];
    row[name] = start + (end - start) * share;
  });
  return row;
});

// Plot: reads only data and the constants above
const modeNames = MODES;
const maxSpeed = Math.max(...data.map((d) => d[SPEED]));
const maxFreq = Math.ceil(Math.max(...modeNames.flatMap((m) => data.map((d) => d[m]))) / 10) * 10 + 10;

const modeSeries = modeNames.map((name) => ({
  name,
  type: "line",
  data: data.map((d) => [d[SPEED], d[name]]),
  lineWidth: 3,
  marker: { enabled: false },
}));

// Engine order lines run from the origin until they leave the plot at the top
// or reach the top speed, and are labeled with their order at that end.
const orderDashes = ["Dash", "DashDot", "ShortDot"];
const orderSeries = ORDERS.map((order, k) => {
  const endSpeed = Math.min(maxSpeed, (maxFreq * 60) / order);
  return {
    name: `${order}x order`,
    type: "line",
    data: [
      [0, 0],
      {
        x: endSpeed,
        y: (order * endSpeed) / 60,
        dataLabels: {
          enabled: true,
          format: `${order}x`,
          // a line that exits through the top is labeled beside its end,
          // one that reaches the top speed is labeled above its end
          align: endSpeed < maxSpeed ? "left" : "right",
          verticalAlign: "middle",
          x: endSpeed < maxSpeed ? 10 : -10,
          y: endSpeed < maxSpeed ? 0 : -8,
          style: { color: t.ink, fontSize: "14px", fontWeight: "600", textOutline: "none" },
        },
      },
    ],
    color: t.ink,
    dashStyle: orderDashes[k % orderDashes.length],
    lineWidth: 2.5,
    marker: { enabled: false },
    enableMouseTracking: false,
  };
});

// Critical speeds: where an order line crosses a mode curve, found from the
// sign change of (order line - mode) between neighbouring rows and refined
// by linear interpolation.
const criticalSpeeds = [];
ORDERS.forEach((order) => {
  modeNames.forEach((name) => {
    for (let i = 1; i < data.length; i++) {
      const prevDiff = (order * data[i - 1][SPEED]) / 60 - data[i - 1][name];
      const diff = (order * data[i][SPEED]) / 60 - data[i][name];
      if (prevDiff * diff < 0 || prevDiff === 0) {
        const speed = data[i - 1][SPEED] + ((data[i][SPEED] - data[i - 1][SPEED]) * -prevDiff) / (diff - prevDiff);
        criticalSpeeds.push([speed, (order * speed) / 60]);
      }
    }
  });
});

const criticalSeries = {
  name: "Critical Speeds",
  type: "scatter",
  data: criticalSpeeds,
  color: t.palette[4], // matte red — semantic anchor for critical/error
  marker: {
    enabled: true,
    symbol: "diamond",
    radius: 5,
    lineColor: t.pageBg,
    lineWidth: 1,
  },
};

// Crossings that sit close together in both RPM and Hz (overlapping diamonds)
// are grouped into a shaded critical-speed zone.
const ZONE_RPM_TOL = 60;
const ZONE_HZ_TOL = 3;
const ZONE_MARGIN = 30; // RPM padding around a cluster
const clusters = [];
[...criticalSpeeds]
  .sort((a, b) => a[0] - b[0])
  .forEach(([speed, freq]) => {
    const last = clusters[clusters.length - 1];
    const [lastSpeed, lastFreq] = last ? last[last.length - 1] : [];
    if (last && speed - lastSpeed < ZONE_RPM_TOL && Math.abs(freq - lastFreq) < ZONE_HZ_TOL) {
      last.push([speed, freq]);
    } else {
      clusters.push([[speed, freq]]);
    }
  });
const criticalZones = clusters
  .filter((cluster) => cluster.length > 1)
  .map((cluster) => ({
    from: Math.min(...cluster.map(([speed]) => speed)) - ZONE_MARGIN,
    to: Math.max(...cluster.map(([speed]) => speed)) + ZONE_MARGIN,
    color: "rgba(174, 48, 48, 0.08)", // matte red at low alpha
    zIndex: 0,
  }));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: '"Helvetica Neue", Arial, sans-serif' },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "campbell-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: { text: SPEED, style: { color: t.inkSoft, fontSize: "16px" } },
    min: 0,
    max: maxSpeed,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotBands: criticalZones,
  },
  yAxis: {
    title: { text: FREQUENCY, style: { color: t.inkSoft, fontSize: "16px" } },
    min: 0,
    max: maxFreq,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    symbolWidth: 48, // wide enough that the dash gaps show in the legend sample
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false },
  },
  series: [...modeSeries, ...orderSeries, criticalSeries],
});
