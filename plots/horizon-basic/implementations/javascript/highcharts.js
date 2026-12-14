// anyplot.ai
// horizon-basic: Horizon Chart
// Library: highcharts 12.6.0 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-18

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const BAND_HEIGHT = 15; // percentage points of deviation folded into one band
const BAND_COUNT = 3; // horizon bands per polarity (mirrored blue/red)

// Columns: set these to your data's column names
const TIME = "Time (UTC)"; // role: date
const LOAD = "CPU deviation from 50% baseline (pp)"; // role: value
const HOST = "Host"; // role: series

// Data: replace this block with your own records, one object per row
// CPU load deviation from a 50% baseline, 10 fleet hosts over 24h
// deterministic Park-Miller LCG: no seeded RNG in the browser
const makeLcg = (seed) => {
  let state = seed % 2147483647;
  return () => {
    state = (state * 16807) % 2147483647;
    return (state - 1) / 2147483646;
  };
};
const hostNames = ["api-1", "api-2", "api-3", "api-4", "worker-1", "worker-2",
                   "cache-1", "cache-2", "db-primary", "db-replica"];
const start = Date.UTC(2024, 5, 10, 0, 0, 0);
const data = hostNames.flatMap((name, hostIndex) => {
  const rng = makeLcg(1000 + hostIndex * 97);
  let level = (rng() - 0.5) * 20;
  const drift = (rng() - 0.5) * 0.4;
  return Array.from({ length: 144 }, (_, p) => { // one reading every 10 minutes
    level = (level + drift + (rng() - 0.5) * 8) * 0.96;
    return { [TIME]: new Date(start + p * 600000).toISOString(), [HOST]: name, [LOAD]: level };
  });
});

// Plot: reads only data and the constants above
const hosts = [...new Set(data.map((d) => d[HOST]))];

// Horizon folding: clamp the excess above each band threshold into 0..BAND_HEIGHT
const foldBand = (value, bandIndex) => Math.min(Math.max(value - bandIndex * BAND_HEIGHT, 0), BAND_HEIGHT);

// Band colors: step from the page-colored midpoint toward each end of imprint_div
const lerpHex = (hexA, hexB, fraction) => {
  const a = [1, 3, 5].map((i) => parseInt(hexA.slice(i, i + 2), 16));
  const b = [1, 3, 5].map((i) => parseInt(hexB.slice(i, i + 2), 16));
  const c = a.map((v, i) => Math.round(v + (b[i] - v) * fraction));
  return `#${c.map((v) => v.toString(16).padStart(2, "0")).join("")}`;
};
const [negativeEnd, midColor, positiveEnd] = t.divFields.map((stop) => stop[1]);
const positiveColors = Array.from({ length: BAND_COUNT },
  (_, i) => lerpHex(midColor, positiveEnd, (i + 1) / BAND_COUNT));
const negativeColors = Array.from({ length: BAND_COUNT },
  (_, i) => lerpHex(midColor, negativeEnd, (i + 1) / BAND_COUNT));

// 2 x BAND_COUNT opaque area layers per host, stacked on top, so a deeper
// shade only shows through where the value actually reaches it.
const series = [];
hosts.forEach((host, hostIndex) => {
  const rows = data.filter((d) => d[HOST] === host && d[TIME] != null);
  for (let band = 0; band < BAND_COUNT; band += 1) {
    [[1, positiveColors, "+"], [-1, negativeColors, "-"]].forEach(([sign, colors, tag]) => {
      series.push({
        type: "area",
        yAxis: hostIndex,
        name: `${host} ${tag}band${band + 1}`,
        color: colors[band],
        fillColor: colors[band],
        fillOpacity: 1,
        lineWidth: 0,
        threshold: 0,
        marker: { enabled: false },
        enableMouseTracking: false,
        showInLegend: false,
        data: rows.map((d) => [new Date(d[TIME]).getTime(), foldBand(sign * d[LOAD], band)]),
      });
    });
  }
});

// Color key: one legend-only dummy series per band and polarity
const keySeries = [];
for (let band = BAND_COUNT - 1; band >= 0; band -= 1) {
  keySeries.push({ color: negativeColors[band],
                   name: band === BAND_COUNT - 1 ? `≥${band * BAND_HEIGHT}pp below`
                                                 : `${band * BAND_HEIGHT}–${(band + 1) * BAND_HEIGHT}pp below` });
}
for (let band = 0; band < BAND_COUNT; band += 1) {
  keySeries.push({ color: positiveColors[band],
                   name: band === BAND_COUNT - 1 ? `≥${band * BAND_HEIGHT}pp above`
                                                 : `${band * BAND_HEIGHT}–${(band + 1) * BAND_HEIGHT}pp above` });
}

// Panels: one compact yAxis strip per host, sharing the datetime xAxis.
// Row labels are drawn in chart.events.load: Highcharts reserves left-margin
// space for every stacked yAxis title as if the axes sat side by side.
const rowHeightPct = 100 / hosts.length;
const yAxis = hosts.map((name, hostIndex) => ({
  top: `${hostIndex * rowHeightPct}%`,
  height: `${rowHeightPct - 1.4}%`,
  min: 0,
  max: BAND_HEIGHT,
  gridLineWidth: 0,
  tickLength: 0,
  lineWidth: 0,
  labels: { enabled: false },
  title: { text: null },
  plotLines: [{ value: 0, color: t.grid, width: 1, zIndex: 5 }],
}));

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: { backgroundColor: "transparent", animation: false,
           marginLeft: 110, marginRight: 40,
           style: { fontFamily: "inherit" },
           events: {
             load() {
               const chart = this;
               hosts.forEach((name, hostIndex) => {
                 const axis = chart.yAxis[hostIndex];
                 chart.renderer.text(name, chart.plotLeft - 10, axis.top + axis.len / 2 + 5)
                   .attr({ align: "right", zIndex: 6 })
                   .css({ color: t.inkSoft, fontSize: "14px", fontWeight: "500" })
                   .add();
               });
             },
           } },
  credits: { enabled: false },
  colors: t.palette,
  title: { text: "horizon-basic · javascript · highcharts · anyplot.ai",
           style: { color: t.ink, fontSize: "22px", fontWeight: "600" } },
  subtitle: { text: `CPU deviation from a 50% baseline, folded into ${BAND_COUNT} bands per host — deeper shade means a larger swing`,
              style: { color: t.inkSoft, fontSize: "14px" } },
  xAxis: {
    type: "datetime",
    lineColor: t.inkSoft, tickColor: t.inkSoft, gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: TIME, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis,
  legend: {
    enabled: true,
    layout: "horizontal",
    align: "center",
    verticalAlign: "top",
    y: 46,
    itemDistance: 14,
    symbolWidth: 12,
    symbolHeight: 12,
    symbolRadius: 2,
    itemStyle: { color: t.inkSoft, fontSize: "13px", fontWeight: "normal" },
  },
  tooltip: { enabled: false },
  plotOptions: { series: { animation: false } },
  series: [...series, ...keySeries.map((item) => ({
    type: "area", yAxis: 0, name: item.name, color: item.color, fillColor: item.color,
    marker: { enabled: false }, enableMouseTracking: false, showInLegend: true, data: [],
  }))],
});
