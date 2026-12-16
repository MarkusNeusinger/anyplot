// anyplot.ai
// campbell-basic: Campbell Diagram
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-24

const t = window.ANYPLOT_TOKENS;

// Constants
const ENGINE_ORDERS = [1, 2, 3]; // excitation orders drawn as lines from the origin

// Columns: set these to your data's column names
const SPEED = "Rotational Speed (RPM)"; // role: speed
const MODES = [
  "1st Bending (Forward)",
  "1st Bending (Backward)",
  "2nd Bending",
  "1st Torsional",
]; // role: frequency_mode_
const ENGINE_ORDER = "Engine Order"; // role: engine_order
const CRITICAL_SPEED = "Critical Speeds"; // role: critical_speeds
const FREQUENCY_LABEL = "Natural Frequency (Hz)"; // role: extra

// Data: replace this block with your own table, one row per speed with one
// natural-frequency column per mode
const data = (() => {
  const maxSpeed = 4000; // RPM
  const points = 41; // 100 RPM steps
  // Hz at zero speed and at maximum speed (linear gyroscopic trend: forward
  // whirl stiffens, backward whirl softens, higher modes drift slightly)
  const hz = [
    [20, 27],
    [20, 14],
    [72, 75],
    [88, 90],
  ];
  return Array.from({ length: points }, (_, i) => {
    const speed = (i * maxSpeed) / (points - 1);
    return {
      [SPEED]: speed,
      ...Object.fromEntries(
        MODES.map((mode, m) => [mode, hz[m][0] + ((hz[m][1] - hz[m][0]) * speed) / maxSpeed]),
      ),
    };
  });
})();

// Plot: reads only data and the constants above
const maxSpeed = Math.max(...data.map((d) => d[SPEED]));
const maxFreq = Math.max(...data.flatMap((d) => MODES.map((mode) => d[mode]).filter((v) => v != null)));
const yMax = Math.ceil((maxFreq * 1.1) / 10) * 10;

const modeSeries = MODES.map((mode) => ({
  name: mode,
  type: "line",
  data: data.map((d) => [d[SPEED], d[mode]]),
  lineWidth: 3,
  marker: { enabled: false },
}));

// Engine order excitation lines: frequency = order * speed / 60 (RPM -> Hz).
// Each line ends where it leaves the plot and carries its order as a label.
const orderFreq = (order, speed) => (order * speed) / 60;
const ORDER_DASHES = ["Dash", "LongDash", "ShortDash"];

const orderSeries = ENGINE_ORDERS.map((order, i) => {
  const endSpeed = Math.min(maxSpeed, (yMax * 60) / order);
  return {
    name: `${order}x ${ENGINE_ORDER.toLowerCase()}`,
    type: "line",
    data: [
      [0, 0],
      {
        x: endSpeed,
        y: orderFreq(order, endSpeed),
        dataLabels: {
          enabled: true,
          format: `${order}x`,
          align: "left",
          x: 8,
          y: 4,
          crop: false,
          overflow: "allow",
          style: { color: t.ink, fontSize: "16px", fontWeight: "600", textOutline: "none" },
        },
      },
    ],
    color: t.ink,
    dashStyle: ORDER_DASHES[i % ORDER_DASHES.length],
    lineWidth: 2,
    marker: { enabled: false },
    enableMouseTracking: false,
  };
});

// Critical speeds: where an engine order line crosses a natural frequency
// curve. A sign change of (orderFreq - modeFreq) between two rows locates the
// crossing; the curves are linear between rows, so interpolation is exact.
const criticalSpeeds = [];
ENGINE_ORDERS.forEach((order) => {
  MODES.forEach((mode) => {
    for (let i = 1; i < data.length; i++) {
      const prevDiff = orderFreq(order, data[i - 1][SPEED]) - data[i - 1][mode];
      const diff = orderFreq(order, data[i][SPEED]) - data[i][mode];
      if (prevDiff * diff < 0 || (prevDiff === 0 && i === 1)) {
        const crossSpeed =
          data[i - 1][SPEED] + ((data[i][SPEED] - data[i - 1][SPEED]) * -prevDiff) / (diff - prevDiff);
        criticalSpeeds.push([crossSpeed, orderFreq(order, crossSpeed)]);
      }
    }
  });
});

const criticalSeries = {
  name: CRITICAL_SPEED,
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

// Group crossings that sit close together in both RPM and Hz (visually
// overlapping diamonds) into a shaded critical zone via xAxis.plotBands.
const sortedCritical = [...criticalSpeeds].sort((a, b) => a[0] - b[0]);
const ZONE_RPM_TOL = 60;
const ZONE_HZ_TOL = 3;
const clusters = [];
sortedCritical.forEach(([speed, freq]) => {
  const last = clusters[clusters.length - 1];
  const [lastSpeed, lastFreq] = last ? last[last.length - 1] : [];
  if (last && speed - lastSpeed < ZONE_RPM_TOL && Math.abs(freq - lastFreq) < ZONE_HZ_TOL) {
    last.push([speed, freq]);
  } else {
    clusters.push([[speed, freq]]);
  }
});

const ZONE_MARGIN = 30; // RPM padding around a cluster's plot band
const criticalZones = clusters
  .filter((cluster) => cluster.length > 1)
  .map((cluster) => {
    const speeds = cluster.map(([speed]) => speed);
    return {
      from: Math.min(...speeds) - ZONE_MARGIN,
      to: Math.max(...speeds) + ZONE_MARGIN,
      color: "rgba(174, 48, 48, 0.08)", // matte red at low alpha
      zIndex: 0,
    };
  });

const FONT_FAMILY = '"Helvetica Neue", Arial, sans-serif';

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    spacingRight: 40,
    style: { fontFamily: FONT_FAMILY },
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
    title: { text: FREQUENCY_LABEL, style: { color: t.inkSoft, fontSize: "16px" } },
    min: 0,
    max: yMax,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: { enabled: false },
  plotOptions: {
    series: { animation: false },
  },
  series: [...modeSeries, ...orderSeries, criticalSeries],
});
