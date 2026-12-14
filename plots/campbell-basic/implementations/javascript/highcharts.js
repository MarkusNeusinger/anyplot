// anyplot.ai
// campbell-basic: Campbell Diagram
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// License: Highcharts — commercial license, free for non-commercial use (highcharts.com/license)
// Quality: pending | Created: 2026-08-24

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const SPEED = "Rotational Speed (RPM)"; // role: speed
const MODES = ["1st Bending (Forward)", "1st Bending (Backward)", "2nd Bending", "1st Torsional"]; // role: frequency_mode_

// Engine orders drawn as excitation lines
const ORDERS = [1, 2, 3];

// Data: replace this block with your own records, one object per row
// Modes drift linearly with speed: forward whirl stiffens, backward softens.
const modeSpecs = [
  { name: MODES[0], baseHz: 20, endHz: 27 },
  { name: MODES[1], baseHz: 20, endHz: 14 },
  { name: MODES[2], baseHz: 52, endHz: 57 },
  { name: MODES[3], baseHz: 88, endHz: 90 },
];
const data = Array.from({ length: 61 }, (_, i) => {
  const row = { [SPEED]: i * 100 };
  modeSpecs.forEach((m) => {
    row[m.name] = m.baseHz + ((m.endHz - m.baseHz) * i) / 60;
  });
  return row;
});

// Plot: reads only data and the constants above
const modeNames = MODES;
const maxSpeed = Math.max(...data.map((d) => d[SPEED]));
const maxFreq = Math.max(...data.flatMap((d) => modeNames.map((m) => d[m]).filter((v) => v != null)));

const modeSeries = modeNames.map((name) => ({
  name,
  type: "line",
  data: data.filter((d) => d[name] != null).map((d) => [d[SPEED], d[name]]),
  lineWidth: 3,
  marker: { enabled: false },
}));

// Engine order excitation lines: frequency = order * speed / 60 (RPM -> Hz)
const orderFreq = (order, speed) => (order * speed) / 60;

const orderSeries = ORDERS.map((order) => ({
  name: `${order}x order`,
  type: "line",
  data: [
    [0, 0],
    [maxSpeed, orderFreq(order, maxSpeed)],
  ],
  color: t.ink,
  dashStyle: "Dash",
  lineWidth: 2,
  marker: { enabled: false },
  enableMouseTracking: false,
}));

// Critical speeds: sign change of (order line - mode curve) between two
// neighbouring rows, placed by linear interpolation inside that segment.
const criticalSpeeds = [];
ORDERS.forEach((order) => {
  modeNames.forEach((name) => {
    const rows = data.filter((d) => d[name] != null);
    for (let i = 1; i < rows.length; i++) {
      const diff0 = orderFreq(order, rows[i - 1][SPEED]) - rows[i - 1][name];
      const diff1 = orderFreq(order, rows[i][SPEED]) - rows[i][name];
      if (diff0 === 0 || diff0 * diff1 < 0) {
        const speed = rows[i - 1][SPEED] + ((rows[i][SPEED] - rows[i - 1][SPEED]) * -diff0) / (diff1 - diff0);
        criticalSpeeds.push([speed, orderFreq(order, speed)]);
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

// Group crossings that sit close together in both RPM and Hz into a shaded
// critical zone.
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
    style: { fontFamily: FONT_FAMILY },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "campbell-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    title: {
      text: SPEED,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    min: 0,
    max: maxSpeed,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    plotBands: criticalZones,
  },
  yAxis: {
    title: {
      text: "Natural Frequency (Hz)",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    min: 0,
    max: Math.ceil((maxFreq * 1.11) / 10) * 10,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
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
