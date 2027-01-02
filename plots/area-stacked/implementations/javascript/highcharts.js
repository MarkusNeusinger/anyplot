// anyplot.ai
// area-stacked: Stacked Area Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-12

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const YEAR = "Year"; // role: x
const SECTOR = "Sector"; // role: category
const ENERGY_COLUMNS = ["Energy Consumption (quadrillion BTU)"]; // role: y
const ENERGY = ENERGY_COLUMNS[0];

// Data: replace this block with your own records, one object per row
// Energy consumption by sector of an invented country, 2015-2024 (quadrillion BTU)
const sectorValues = {
  Industrial: [31.8, 32.1, 32.6, 33.4, 33.0, 30.9, 32.5, 33.7, 34.1, 34.5],
  Transportation: [27.1, 27.5, 27.9, 28.3, 28.2, 24.6, 26.4, 27.1, 27.4, 27.6],
  Residential: [21.4, 20.6, 20.9, 21.6, 21.2, 20.8, 21.9, 21.5, 21.3, 21.6],
  Commercial: [18.3, 18.1, 18.0, 18.4, 18.1, 16.9, 17.6, 18.0, 18.2, 18.4],
  Agriculture: [2.4, 2.5, 2.5, 2.6, 2.6, 2.5, 2.6, 2.7, 2.7, 2.8],
};
const data = Object.entries(sectorValues).flatMap(([sector, values]) =>
  values.map((v, i) => ({ [YEAR]: String(2015 + i), [SECTOR]: sector, [ENERGY]: v })),
);

// Plot: reads only data and the constants above
const years = [...new Set(data.map((d) => d[YEAR]))];
const valueOf = (sector, year) =>
  data.find((d) => d[SECTOR] === sector && d[YEAR] === year)?.[ENERGY] ?? null;
const sumOf = (sector) =>
  data.filter((d) => d[SECTOR] === sector).reduce((acc, d) => acc + (d[ENERGY] ?? 0), 0);

// Largest sector first: it takes the first palette color and sits at the base.
const sectors = [...new Set(data.map((d) => d[SECTOR]))].sort((a, b) => sumOf(b) - sumOf(a));

// The year with the lowest stack total carries the shaded band.
const totals = years.map((y) => sectors.reduce((acc, s) => acc + (valueOf(s, y) ?? 0), 0));
const dipYearIndex = totals.indexOf(Math.min(...totals));

// Last point of the thinnest band carries a direct callout label so it stays
// identifiable despite its small share of the stack. The chart's load event
// centers it on the layer's own height (see chart.events below).
const thinnest = sectors[sectors.length - 1];
const thinnestData = years.map((y, i) =>
  i === years.length - 1
    ? {
        y: valueOf(thinnest, y),
        dataLabels: {
          enabled: true,
          format: thinnest,
          align: "left",
          verticalAlign: "middle",
          x: 8,
          y: 0,
          style: { color: t.inkSoft, fontSize: "12px", fontWeight: "normal", textOutline: "none" },
        },
      }
    : valueOf(thinnest, y),
);

const title = "area-stacked · javascript · highcharts · anyplot.ai";

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "area",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
    events: {
      // An area point's label sits on the layer's top edge; shift it down by
      // half the layer's pixel thickness so it stands at the layer's middle.
      load: function () {
        const last = this.series[0].points[years.length - 1];
        const half = (this.yAxis[0].toPixels(0) - this.yAxis[0].toPixels(last.y)) / 2;
        if (last.dataLabel) last.dataLabel.attr({ y: last.dataLabel.y + half });
      },
    },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: title,
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    categories: years,
    maxPadding: 0.07,
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    title: { text: YEAR, style: { color: t.inkSoft, fontSize: "16px" } },
    // Shaded column (not a hard line) so it sits behind the opaque stack fill
    // and never cuts across the per-year stack-total labels above the peak.
    plotBands: [
      {
        from: dipYearIndex - 0.5,
        to: dipYearIndex + 0.5,
        color: t.grid,
        label: {
          text: "pandemic-era dip",
          verticalAlign: "top",
          align: "center",
          y: 12,
          style: { color: t.inkSoft, fontSize: "12px" },
        },
      },
    ],
  },
  yAxis: {
    min: 0,
    title: {
      text: ENERGY,
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    stackLabels: {
      enabled: true,
      style: { color: t.inkSoft, fontSize: "12px", fontWeight: "normal", textOutline: "none" },
      formatter: function () {
        return Math.round(this.total);
      },
    },
  },
  legend: {
    reversed: true,
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
  },
  tooltip: {
    shared: true,
    backgroundColor: t.pageBg,
    borderColor: t.grid,
    style: { color: t.ink, fontSize: "14px" },
    valueSuffix: " quadrillion BTU",
  },
  plotOptions: {
    series: { animation: false, marker: { enabled: false } },
    area: {
      stacking: "normal",
      lineWidth: 2,
      fillOpacity: 0.8,
    },
  },
  // Highcharts 13 puts the first series on top of the stack, so the array
  // runs smallest-to-largest to leave the largest sector at the base.
  series: sectors
    .map((sector, rank) => ({
      name: sector,
      data: sector === thinnest ? thinnestData : years.map((y) => valueOf(sector, y)),
      color: t.palette[rank % t.palette.length],
    }))
    .reverse(),
});
