// anyplot.ai
// facet-grid: Faceted Grid Plot
// Library: echarts 6.1.0 | JavaScript 22.24.0
// Quality: pending | Updated: 2026-12-24

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const BILL = "Bill Length (mm)"; // role: x
const MASS = "Body Mass (g)"; // role: y
const SEX = "Sex"; // role: row_facet
const SPECIES = "Species"; // role: col_facet

// Data: replace this block with your own records, one object per row
// (penguin-style bill length vs. body mass, like the Palmer Penguins scenario)
const data = (() => {
  const rows = [];
  let state = 42;
  const rng = () => {
    state = (state * 1664525 + 1013904223) % 4294967296;
    return state / 4294967296;
  };
  const randNormal = (mean, sd) => {
    const u1 = Math.max(rng(), 1e-9);
    const u2 = rng();
    return mean + Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2) * sd;
  };
  const speciesStats = {
    Adelie: { bill: 38.8, billSd: 2.2, mass: 3550, massSd: 380 },
    Chinstrap: { bill: 48.8, billSd: 3.0, mass: 3730, massSd: 380 },
    Gentoo: { bill: 47.5, billSd: 3.1, mass: 5076, massSd: 500 },
  };
  const sexEffect = {
    Female: { bill: -1.0, mass: -300 },
    Male: { bill: 1.0, mass: 300 },
  };
  for (const sex of Object.keys(sexEffect)) {
    for (const sp of Object.keys(speciesStats)) {
      const s = speciesStats[sp];
      const e = sexEffect[sex];
      for (let i = 0; i < 60; i++) {
        rows.push({
          [BILL]: randNormal(s.bill + e.bill, s.billSd),
          [MASS]: randNormal(s.mass + e.mass, s.massSd),
          [SEX]: sex,
          [SPECIES]: sp,
        });
      }
    }
  }
  return rows;
})();

// Plot: reads only data and the constants above
const species = [...new Set(data.map((d) => d[SPECIES]))];
const sexes = [...new Set(data.map((d) => d[SEX]))];

// Layout (CSS px within the 1600x900 landscape mount)
const gridLeft = 110;
const gridRight = 1540;
const gridTop = 100;
const gridBottom = 830;
const colGap = 48;
const rowGap = 20;
const colWidth = (gridRight - gridLeft - (species.length - 1) * colGap) / species.length;
const rowHeight = (gridBottom - gridTop - (sexes.length - 1) * rowGap) / sexes.length;
const colLefts = species.map((_, c) => gridLeft + c * (colWidth + colGap));
const rowTops = sexes.map((_, r) => gridTop + r * (rowHeight + rowGap));

// One shared scale for every panel, taken from the data and rounded outwards
const bills = data.map((d) => d[BILL]).filter((v) => v != null);
const masses = data.map((d) => d[MASS]).filter((v) => v != null);
const X_STEP = 4;
const Y_STEP = 1000;
const xMin = Math.floor(Math.min(...bills) / X_STEP) * X_STEP;
const xMax = Math.ceil(Math.max(...bills) / X_STEP) * X_STEP;
const yMin = Math.floor(Math.min(...masses) / Y_STEP) * Y_STEP;
const yMax = Math.ceil(Math.max(...masses) / Y_STEP) * Y_STEP;

const grids = [];
const xAxes = [];
const yAxes = [];
const series = [];

sexes.forEach((sex, r) => {
  species.forEach((sp, c) => {
    const idx = r * species.length + c;
    grids.push({ left: colLefts[c], top: rowTops[r], width: colWidth, height: rowHeight });
    xAxes.push({
      gridIndex: idx,
      type: "value",
      min: xMin,
      max: xMax,
      interval: X_STEP * 2,
      axisLabel: { show: r === sexes.length - 1, color: t.inkSoft, fontSize: 14 },
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      splitLine: { show: true, lineStyle: { color: t.grid } },
    });
    yAxes.push({
      gridIndex: idx,
      type: "value",
      min: yMin,
      max: yMax,
      interval: Y_STEP,
      axisLabel: {
        show: c === 0,
        color: t.inkSoft,
        fontSize: 14,
        formatter: (v) => `${v / 1000}k`,
      },
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      splitLine: { show: true, lineStyle: { color: t.grid } },
    });
    series.push({
      type: "scatter",
      xAxisIndex: idx,
      yAxisIndex: idx,
      data: data.filter((d) => d[SEX] === sex && d[SPECIES] === sp).map((d) => [d[BILL], d[MASS]]),
      symbolSize: 9,
      itemStyle: { color: t.palette[0], opacity: 0.75 },
    });
  });
});

// Facet strip labels + shared axis titles (graphic overlay)
const graphic = [];
// Each text is anchored by its own center (x/y position, middle/center alignment)
species.forEach((sp, c) => {
  graphic.push({
    type: "text",
    x: colLefts[c] + colWidth / 2,
    y: gridTop - 24,
    style: {
      text: sp,
      fill: t.ink,
      font: "600 15px sans-serif",
      align: "center",
      verticalAlign: "middle",
      backgroundColor: t.elevatedBg,
      padding: [6, 10],
    },
  });
});
sexes.forEach((sex, r) => {
  graphic.push({
    type: "text",
    x: gridRight + 26,
    y: rowTops[r] + rowHeight / 2,
    rotation: -Math.PI / 2,
    style: {
      text: sex,
      fill: t.ink,
      font: "600 15px sans-serif",
      align: "center",
      verticalAlign: "middle",
      backgroundColor: t.elevatedBg,
      padding: [6, 10],
    },
  });
});
graphic.push({
  type: "text",
  x: (gridLeft + gridRight) / 2,
  y: 872,
  style: { text: BILL, fill: t.ink, font: "16px sans-serif", align: "center", verticalAlign: "middle" },
});
graphic.push({
  type: "text",
  x: 30,
  y: (gridTop + gridBottom) / 2,
  rotation: Math.PI / 2,
  style: { text: MASS, fill: t.ink, font: "16px sans-serif", align: "center", verticalAlign: "middle" },
});

const chart = echarts.init(document.getElementById("container"));

chart.setOption({
  animation: false,
  backgroundColor: "transparent",
  title: {
    text: "Penguin Measurements · facet-grid · javascript · echarts · anyplot.ai",
    left: "center",
    top: 12,
    textStyle: { color: t.ink, fontSize: 21 },
  },
  grid: grids,
  xAxis: xAxes,
  yAxis: yAxes,
  series: series,
  graphic: graphic,
});
