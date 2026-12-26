// anyplot.ai
// spectrum-basic: Frequency Spectrum Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const FREQUENCY = "Frequency (kHz)"; // role: frequency
const POWER = "Received power (dBm)"; // role: amplitude

// Data: invented AM radio station on 999 kHz, one received spectrum record in
// 0.02 kHz bins: a narrow carrier, speech sidebands mirrored on both sides
// (-70 dBm falling to -100 dBm, ending 4.5 kHz away) and a -110 dBm floor
let seed = 42;
function nextRandom() {
  seed = (seed * 1664525 + 1013904223) >>> 0;
  return seed / 4294967296;
}
const carrierKhz = 999;
const carrierDbm = -35;
const carrierWidthKhz = 0.03;
const sidebandStartDbm = -70;
const sidebandEndDbm = -100;
const sidebandReachKhz = 4.5;
const floorDbm = -110;
const binKhz = 0.02;
const startKhz = 985;
const nBins = 1401;
const data = Array.from({ length: nBins }, (_, i) => {
  const frequency = Math.round((startKhz + i * binKhz) * 100) / 100;
  const offset = Math.abs(frequency - carrierKhz);
  const floor = floorDbm + (nextRandom() - 0.5) * 3;
  const carrier = carrierDbm - 0.5 * Math.pow(offset / carrierWidthKhz, 2) * 4.34;
  const sideband =
    offset <= sidebandReachKhz && offset > 0.1
      ? sidebandStartDbm +
        ((sidebandEndDbm - sidebandStartDbm) * offset) / sidebandReachKhz +
        (nextRandom() - 0.5) * 6
      : -Infinity;
  return { [FREQUENCY]: frequency, [POWER]: Math.max(floor, sideband, carrier) };
});

// Plot: reads only data and the constants above
const rows = data.filter((d) => d[FREQUENCY] != null && d[POWER] != null);
const freqs = rows.map((d) => d[FREQUENCY]);
const powers = rows.map((d) => d[POWER]);
const yMin = Math.floor(Math.min(...powers) / 10) * 10;
const yMax = Math.ceil(Math.max(...powers) / 10) * 10;
const minus = (v) => String(v).replace("-", "−");

// Mark the carrier, the dominant peak, with its frequency beside it
const peakIndex = powers.indexOf(Math.max(...powers));
const points = rows.map((d) => [d[FREQUENCY], d[POWER]]);
points[peakIndex] = {
  x: freqs[peakIndex],
  y: powers[peakIndex],
  marker: { enabled: true, radius: 4, fillColor: t.palette[0], lineColor: t.pageBg, lineWidth: 2 },
  dataLabels: {
    enabled: true,
    format: `${freqs[peakIndex].toFixed(0)} kHz`,
    align: "left",
    x: 12,
    y: 2,
    style: { color: t.ink, fontSize: "14px", fontWeight: "600", textOutline: "none" },
  },
};

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "area",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    spacingTop: 16,
    spacingRight: 28,
    spacingBottom: 12,
    spacingLeft: 12,
  },
  credits: { enabled: false },
  lang: { thousandsSep: "," },
  colors: t.palette,
  title: {
    text: "AM Radio Station on 999 kHz · spectrum-basic · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    type: "linear",
    min: Math.min(...freqs),
    max: Math.max(...freqs),
    tickInterval: 4,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    tickLength: 6,
    gridLineWidth: 0,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: FREQUENCY, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  yAxis: {
    min: yMin,
    max: yMax,
    tickInterval: 10,
    gridLineColor: t.grid,
    labels: {
      formatter() {
        return minus(this.value);
      },
      style: { color: t.inkSoft, fontSize: "14px" },
    },
    title: { text: POWER, style: { color: t.inkSoft, fontSize: "16px" } },
  },
  legend: { enabled: false },
  tooltip: {
    backgroundColor: t.elevatedBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "14px" },
    formatter() {
      return `${this.x.toFixed(0)} kHz<br/>${minus(this.y.toFixed(1))} dBm`;
    },
  },
  plotOptions: {
    series: { animation: false, marker: { enabled: false }, dataLabels: { enabled: false } },
    area: { threshold: yMin, fillOpacity: 0.15, lineWidth: 1.5 },
  },
  series: [{ name: POWER, data: points }],
});
