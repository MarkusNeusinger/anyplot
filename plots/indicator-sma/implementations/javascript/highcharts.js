// anyplot.ai
// indicator-sma: Simple Moving Average (SMA) Indicator Chart
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DATE = "date"; // role: date
const CLOSE = "close"; // role: close
const SMA_SHORT = "sma_short"; // role: sma_short
const SMA_MEDIUM = "sma_medium"; // role: sma_medium
const SMA_LONG = "sma_long"; // role: sma_long

// Constants
const PERIODS = { [SMA_SHORT]: 20, [SMA_MEDIUM]: 50, [SMA_LONG]: 200 };

// Data
const data = (() => {
  // Small LCG PRNG (the browser has no seeded RNG) feeding a Box-Muller
  // transform, so the daily returns look like real market noise.
  let seed = 42;
  const lcgRandom = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  const gaussian = () => {
    const u1 = 1 - lcgRandom();
    const u2 = lcgRandom();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  };

  const days = [];
  let cursor = Date.UTC(2023, 0, 2);
  while (days.length < 300) {
    const weekday = new Date(cursor).getUTCDay();
    if (weekday !== 0 && weekday !== 6) days.push(new Date(cursor).toISOString().slice(0, 10));
    cursor += 24 * 3600 * 1000;
  }

  let price = 148;
  const closes = days.map(() => {
    price *= 1 + 0.0004 + 0.012 * gaussian();
    return Math.round(price * 100) / 100;
  });

  const sma = (windowSize) =>
    closes.map((_, i) => {
      if (i < windowSize - 1) return null;
      let sum = 0;
      for (let j = i - windowSize + 1; j <= i; j++) sum += closes[j];
      return Math.round((sum / windowSize) * 100) / 100;
    });
  const short = sma(PERIODS[SMA_SHORT]);
  const medium = sma(PERIODS[SMA_MEDIUM]);
  const long = sma(PERIODS[SMA_LONG]);

  return days.map((day, i) => ({
    [DATE]: day,
    [CLOSE]: closes[i],
    [SMA_SHORT]: short[i],
    [SMA_MEDIUM]: medium[i],
    [SMA_LONG]: long[i],
  }));
})();

// Plot
const toSeries = (column) =>
  data.filter((d) => d[DATE] != null).map((d) => [new Date(d[DATE]).getTime(), d[column]]);

// Golden-cross / death-cross detection (medium vs long SMA) — the spec's
// headline application. Only real crossovers found in the series are
// annotated, so the callout always matches what the lines actually do.
const crossovers = [];
for (let i = 1; i < data.length; i++) {
  const prev50 = data[i - 1][SMA_MEDIUM];
  const prev200 = data[i - 1][SMA_LONG];
  const cur50 = data[i][SMA_MEDIUM];
  const cur200 = data[i][SMA_LONG];
  if (prev50 == null || prev200 == null || cur50 == null || cur200 == null) continue;
  const date = new Date(data[i][DATE]).getTime();
  if (prev50 <= prev200 && cur50 > cur200) {
    crossovers.push({ date, type: "golden", label: "Golden Cross" });
  } else if (prev50 >= prev200 && cur50 < cur200) {
    crossovers.push({ date, type: "death", label: "Death Cross" });
  }
}

const smaName = (column) => `SMA ${PERIODS[column]}`;

Highcharts.chart("container", {
  palette: { colorScheme: t.theme },
  chart: {
    type: "line",
    backgroundColor: "transparent",
    animation: false,
    style: { fontFamily: "inherit" },
  },
  credits: { enabled: false },
  colors: t.palette,
  title: {
    text: "indicator-sma · javascript · highcharts · anyplot.ai",
    style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
  },
  xAxis: {
    type: "datetime",
    lineColor: t.inkSoft,
    tickColor: t.inkSoft,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    crosshair: { color: t.grid, dashStyle: "Dash" },
    // Declarative plotLines spotlight the real golden-cross / death-cross
    // moments found in the data above.
    plotLines: crossovers.map((c) => ({
      value: c.date,
      color: c.type === "golden" ? t.palette[0] : t.amber,
      dashStyle: "Dash",
      width: 2,
      zIndex: 5,
      label: {
        text: c.label,
        rotation: 0,
        y: 16,
        x: 6,
        style: { color: t.ink, fontSize: "12px", fontWeight: "600" },
      },
    })),
  },
  yAxis: {
    title: {
      text: "Closing Price (USD)",
      style: { color: t.inkSoft, fontSize: "16px" },
    },
    gridLineColor: t.grid,
    labels: { style: { color: t.inkSoft, fontSize: "14px" } },
  },
  legend: {
    itemStyle: { color: t.inkSoft, fontSize: "14px" },
    itemHoverStyle: { color: t.ink },
    margin: 14,
  },
  tooltip: {
    shared: true,
    // Custom formatter reports each SMA's delta versus the Close price,
    // not just the raw line values.
    formatter: function () {
      const closePoint = this.points.find((p) => p.series.name === "Close");
      const lines = [`<b>${Highcharts.dateFormat("%b %e, %Y", this.x)}</b>`];
      this.points.forEach((p) => {
        let delta = "";
        if (closePoint && closePoint.y && p.series.name !== "Close") {
          const deltaPct = ((p.y - closePoint.y) / closePoint.y) * 100;
          delta = ` <span style="color:${t.inkSoft}">(${deltaPct >= 0 ? "+" : ""}${deltaPct.toFixed(1)}% vs Close)</span>`;
        }
        lines.push(`<span style="color:${p.color}">●</span> ${p.series.name}: <b>$${p.y.toFixed(2)}</b>${delta}`);
      });
      return lines.join("<br/>");
    },
  },
  plotOptions: {
    series: { animation: false, marker: { enabled: false } },
  },
  series: [
    { name: "Close", data: toSeries(CLOSE), lineWidth: 4.5, color: t.palette[0], zIndex: 4 },
    { name: smaName(SMA_SHORT), data: toSeries(SMA_SHORT), lineWidth: 3, dashStyle: "Solid", color: t.palette[1], zIndex: 3 },
    { name: smaName(SMA_MEDIUM), data: toSeries(SMA_MEDIUM), lineWidth: 3, dashStyle: "ShortDash", color: t.palette[2], zIndex: 2 },
    { name: smaName(SMA_LONG), data: toSeries(SMA_LONG), lineWidth: 3, dashStyle: "LongDash", color: t.palette[3], zIndex: 1 },
  ],
});
