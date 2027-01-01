// anyplot.ai
// survival-kaplan-meier: Kaplan-Meier Survival Plot
// Library: highcharts 13.1.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-15

//# anyplot-orientation: landscape
const t = window.ANYPLOT_TOKENS;

// Constants
const MEDIAN_LEVEL = 0.5; // survival probability that defines the median survival time
const Z_95 = 1.96; // normal quantile for the 95% confidence band

// Columns: set these to your data's column names
const TIME = "Months in Service"; // role: time
const EVENT = "Failed"; // role: event
const GROUP = "Bearing design"; // role: group

// Data: replace this block with your own records, one object per row
// (Failed: 1 = failure observed, 0 = censored)
const makeLcg = (seed) => {
  let state = seed >>> 0;
  return () => {
    state = (1103515245 * state + 12345) & 0x7fffffff;
    return state / 0x7fffffff;
  };
};
const rand = makeLcg(42);
const exponential = (rate) => -Math.log(1 - rand()) / rate;
const STUDY_END = 60;
const DROPOUT_RATE = 0.01;
const DESIGNS = [
  { name: "Standard Bearing", failureRate: 0.035, n: 70 },
  { name: "Reinforced Bearing", failureRate: 0.018, n: 70 },
];
const data = DESIGNS.flatMap((design) =>
  Array.from({ length: design.n }, () => {
    const failureTime = exponential(design.failureRate);
    const dropoutTime = exponential(DROPOUT_RATE);
    const failed = failureTime <= dropoutTime && failureTime <= STUDY_END;
    return {
      [TIME]: Math.min(failureTime, dropoutTime, STUDY_END),
      [EVENT]: failed ? 1 : 0,
      [GROUP]: design.name,
    };
  })
);

// Plot
const rows = data.filter((d) => d[TIME] != null && d[EVENT] != null);
const groups = [...new Set(rows.map((d) => d[GROUP]))];
const xMax = Math.max(...rows.map((d) => d[TIME]));
const units = groups.map((g) =>
  rows
    .filter((d) => d[GROUP] === g)
    .map((d) => ({ time: d[TIME], event: d[EVENT] }))
    .sort((a, b) => a.time - b.time)
);

// Kaplan-Meier estimator with Greenwood confidence intervals.
const kaplanMeier = (group) => {
  const eventTimes = [...new Set(group.filter((u) => u.event === 1).map((u) => u.time))].sort((a, b) => a - b);
  let survival = 1;
  let greenwoodSum = 0;
  const steps = [{ time: 0, survival: 1, lower: 1, upper: 1 }];
  eventTimes.forEach((time) => {
    const atRisk = group.filter((u) => u.time >= time).length;
    const deaths = group.filter((u) => u.time === time && u.event === 1).length;
    survival *= 1 - deaths / atRisk;
    if (atRisk > deaths) greenwoodSum += deaths / (atRisk * (atRisk - deaths));
    const se = survival * Math.sqrt(greenwoodSum);
    steps.push({
      time,
      survival,
      lower: Math.max(0, survival - Z_95 * se),
      upper: Math.min(1, survival + Z_95 * se),
    });
  });
  return { steps, censoredTimes: group.filter((u) => u.event === 0).map((u) => u.time) };
};

// Step-held survival value at an arbitrary time (for placing censoring ticks).
const survivalAt = (steps, time) => {
  let value = 1;
  for (const step of steps) {
    if (step.time > time) break;
    value = step.survival;
  }
  return value;
};

// Error function approximation (Abramowitz-Stegun 7.1.26) for the log-rank p-value.
const erf = (x) => {
  const sign = x < 0 ? -1 : 1;
  const ax = Math.abs(x);
  const tt = 1 / (1 + 0.3275911 * ax);
  const poly = ((((1.061405429 * tt - 1.453152027) * tt + 1.421413741) * tt - 0.284496736) * tt + 0.254829592) * tt;
  return sign * (1 - poly * Math.exp(-ax * ax));
};

// Log-rank test (Mantel-Cox) comparing two groups.
const logRankTest = (unitsA, unitsB) => {
  const eventTimes = [...new Set([...unitsA, ...unitsB].filter((u) => u.event === 1).map((u) => u.time))].sort(
    (a, b) => a - b
  );
  let observedA = 0;
  let expectedA = 0;
  let variance = 0;
  eventTimes.forEach((time) => {
    const atRiskA = unitsA.filter((u) => u.time >= time).length;
    const atRiskB = unitsB.filter((u) => u.time >= time).length;
    const deathsA = unitsA.filter((u) => u.time === time && u.event === 1).length;
    const deathsB = unitsB.filter((u) => u.time === time && u.event === 1).length;
    const atRisk = atRiskA + atRiskB;
    const deaths = deathsA + deathsB;
    if (atRisk < 2) return;
    observedA += deathsA;
    expectedA += (deaths * atRiskA) / atRisk;
    variance += (deaths * (atRiskA / atRisk) * (atRiskB / atRisk) * (atRisk - deaths)) / (atRisk - 1);
  });
  const chiSquare = variance > 0 ? (observedA - expectedA) ** 2 / variance : 0;
  return { chiSquare, pValue: 1 - erf(Math.sqrt(chiSquare / 2)) };
};

const curves = units.map(kaplanMeier);
const logRank = groups.length === 2 ? logRankTest(units[0], units[1]) : null;

// Step curve, plus tick markers at censored times.
const buildLineData = (steps, censoredTimes) => {
  const points = steps.map((s) => ({ x: s.time, y: s.survival, marker: { enabled: false } }));
  censoredTimes.forEach((time) => {
    points.push({ x: time, y: survivalAt(steps, time), marker: { enabled: true } });
  });
  points.push({ x: xMax, y: steps[steps.length - 1].survival, marker: { enabled: false } });
  return points.sort((a, b) => a.x - b.x);
};

// Custom vertical-tick marker symbol for censored observations (core SVGRenderer API).
Highcharts.SVGRenderer.prototype.symbols.tick = (x, y, w, h) => ["M", x + w / 2, y, "L", x + w / 2, y + h];

// Confidence-band outline in pixel space, following the same step-after shape as the
// survival line. `arearange` lives in highcharts-more, which is not loaded, so the core
// SVGRenderer draws the equivalent polygon directly.
const bandOutline = (steps, xAxis, yAxis, key) => {
  const extended = steps.concat([{ ...steps[steps.length - 1], time: xMax }]);
  const pixels = [];
  extended.forEach((step, i) => {
    const x = xAxis.toPixels(step.time);
    if (i > 0) pixels.push([x, pixels[pixels.length - 1][1]]);
    pixels.push([x, yAxis.toPixels(step[key])]);
  });
  return pixels;
};

const medianSurvival = (steps) => steps.find((s) => s.survival <= MEDIAN_LEVEL)?.time ?? null;

Highcharts.chart(
  "container",
  {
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
      text: "survival-kaplan-meier · javascript · highcharts · anyplot.ai",
      style: { color: t.ink, fontSize: "22px", fontWeight: "600" },
    },
    subtitle: {
      text: logRank
        ? `Log-rank test: χ² = ${logRank.chiSquare.toFixed(2)}, p ${
            logRank.pValue < 0.001 ? "< 0.001" : `= ${logRank.pValue.toFixed(3)}`
          } (df=1)`
        : "",
      style: { color: t.inkSoft, fontSize: "14px" },
    },
    xAxis: {
      title: { text: TIME, style: { color: t.inkSoft, fontSize: "16px" } },
      min: 0,
      max: xMax,
      tickInterval: Math.round(xMax / 5),
      lineColor: t.inkSoft,
      tickColor: t.inkSoft,
      gridLineColor: t.grid,
      labels: { style: { color: t.inkSoft, fontSize: "14px" } },
    },
    yAxis: {
      title: { text: "Survival Probability", style: { color: t.inkSoft, fontSize: "16px" } },
      min: 0,
      max: 1,
      tickInterval: 0.2,
      gridLineColor: t.grid,
      labels: {
        style: { color: t.inkSoft, fontSize: "14px" },
        formatter() {
          return `${Math.round(this.value * 100)}%`;
        },
      },
      plotLines: [
        {
          value: MEDIAN_LEVEL,
          color: t.inkSoft,
          dashStyle: "Dash",
          width: 1.5,
          zIndex: 4,
          label: { text: "Median", align: "left", style: { color: t.inkSoft, fontSize: "12px" } },
        },
      ],
    },
    legend: {
      itemStyle: { color: t.inkSoft, fontSize: "14px" },
      itemHoverStyle: { color: t.ink },
    },
    tooltip: {
      headerFormat: `<span style="font-size: 12px">${TIME}: {point.x:.1f}</span><br/>`,
      pointFormat: '<span style="color:{point.color}">●</span> {series.name}<br/>Survival Probability: <b>{point.y:.2f}</b>',
    },
    plotOptions: {
      series: {
        animation: false,
        lineWidth: 3,
        step: "left",
        marker: {
          enabled: false,
          symbol: "tick",
          radius: 7,
          lineWidth: 1.5,
          lineColor: t.ink,
          fillColor: "transparent",
        },
      },
    },
    series: groups.map((group, i) => ({
      name: group,
      data: buildLineData(curves[i].steps, curves[i].censoredTimes),
      color: t.palette[i],
      zIndex: 3,
    })),
  },
  (chart) => {
    // Shaded 95% CI bands, drawn behind the survival lines.
    curves.forEach((curve, i) => {
      const bandColor = Highcharts.color(t.palette[i]).setOpacity(0.15).get();
      const upper = bandOutline(curve.steps, chart.xAxis[0], chart.yAxis[0], "upper");
      const lower = bandOutline(curve.steps, chart.xAxis[0], chart.yAxis[0], "lower").reverse();
      const path = ["M", upper[0][0], upper[0][1]];
      upper.slice(1).forEach(([x, y]) => path.push("L", x, y));
      lower.forEach(([x, y]) => path.push("L", x, y));
      path.push("Z");
      chart.renderer.path(path).attr({ fill: bandColor, zIndex: 0 }).add(chart.seriesGroup);
    });

    // Per-group median survival markers.
    curves.forEach((curve, i) => {
      const median = medianSurvival(curve.steps);
      if (median !== null) {
        chart.xAxis[0].addPlotLine({ value: median, color: t.palette[i], dashStyle: "Dot", width: 1, zIndex: 2 });
      }
    });
  }
);
