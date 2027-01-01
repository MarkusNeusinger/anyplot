// anyplot.ai
// survival-kaplan-meier: Kaplan-Meier Survival Plot
// Library: echarts 6.1.0 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-14

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const TIME = "Time (months)"; // role: time
const EVENT = "Event (1 = death, 0 = censored)"; // role: event
const GROUP = "Treatment arm"; // role: group

// Data: replace this block with your own records, one object per row
// Simulated two-arm oncology trial: overall survival, months since enrollment.
// Both arms share an administrative follow-up cutoff plus independent random
// loss-to-follow-up, so each arm carries its own realistic censoring pattern.
let state = 42;
const rand = () => {
  state = (state * 1103515245 + 12345) % 2147483648;
  return state / 2147483648;
};
const exponential = (rate) => -Math.log(1 - rand()) / rate;
const FOLLOW_UP_CUTOFF = 36;
const DROPOUT_RATE = 1 / 130;
const arms = [
  { name: "New Therapy", n: 75, medianMonths: 22 },
  { name: "Standard Therapy", n: 75, medianMonths: 13 },
];
const data = arms.flatMap((arm) =>
  Array.from({ length: arm.n }, () => {
    const trueTime = exponential(Math.log(2) / arm.medianMonths);
    const dropoutTime = exponential(DROPOUT_RATE);
    const time = Math.min(trueTime, dropoutTime, FOLLOW_UP_CUTOFF);
    const event = trueTime <= dropoutTime && trueTime <= FOLLOW_UP_CUTOFF ? 1 : 0;
    return { [GROUP]: arm.name, [TIME]: Math.round(time * 10) / 10, [EVENT]: event };
  })
);

// Plot: reads only data and the constants above
// --- Kaplan-Meier estimator --------------------------------------------------
// Greenwood's formula (log-log transform) gives the 95% CI; the transform
// keeps bounds inside [0, 1] without manual clipping.
const kaplanMeier = (observations) => {
  const sorted = [...observations].sort((a, b) => a.time - b.time);
  const eventTimes = [...new Set(sorted.filter((o) => o.event === 1).map((o) => o.time))].sort((a, b) => a - b);
  let survival = 1;
  let greenwoodSum = 0;
  const steps = [{ time: 0, survival: 1, lower: 1, upper: 1 }];
  for (const time of eventTimes) {
    const atRisk = sorted.filter((o) => o.time >= time).length;
    const deaths = sorted.filter((o) => o.time === time && o.event === 1).length;
    survival *= 1 - deaths / atRisk;
    greenwoodSum += deaths / (atRisk * (atRisk - deaths || 1));
    let lower = survival;
    let upper = survival;
    if (survival > 0 && survival < 1 && greenwoodSum > 0) {
      const logLogVar = greenwoodSum / Math.log(survival) ** 2;
      const z = 1.96 * Math.sqrt(logLogVar);
      lower = survival ** Math.exp(z);
      upper = survival ** Math.exp(-z);
    }
    steps.push({ time, survival, lower, upper });
  }
  const censorTimes = sorted.filter((o) => o.event === 0).map((o) => o.time);
  return { steps, censorTimes, n: sorted.length, lastTime: sorted[sorted.length - 1].time };
};

const survivalAt = (steps, time) => {
  let value = 1;
  for (const step of steps) {
    if (step.time <= time) value = step.survival;
    else break;
  }
  return value;
};

const medianSurvival = (steps) => {
  const hit = steps.find((s) => s.survival <= 0.5);
  return hit ? hit.time : null;
};

const atRiskCounts = (observations, times) => times.map((time) => observations.filter((o) => o.time >= time).length);

// Abramowitz & Stegun 7.1.26 erf approximation.
const erf = (x) => {
  const sign = x < 0 ? -1 : 1;
  const ax = Math.abs(x);
  const u = 1 / (1 + 0.3275911 * ax);
  const poly = ((((1.061405429 * u - 1.453152027) * u + 1.421413741) * u - 0.284496736) * u + 0.254829592) * u;
  return sign * (1 - poly * Math.exp(-ax * ax));
};

// Log-rank test (chi-square, 1 df = z^2, so p = erfc(sqrt(chiSquare / 2))).
const logRankPValue = (armA, armB) => {
  const eventTimes = [...new Set([...armA, ...armB].filter((o) => o.event === 1).map((o) => o.time))].sort(
    (a, b) => a - b
  );
  let observedA = 0;
  let expectedA = 0;
  let variance = 0;
  for (const time of eventTimes) {
    const atRiskA = armA.filter((o) => o.time >= time).length;
    const atRiskB = armB.filter((o) => o.time >= time).length;
    const n = atRiskA + atRiskB;
    if (n <= 1) continue;
    const deathsA = armA.filter((o) => o.time === time && o.event === 1).length;
    const deathsB = armB.filter((o) => o.time === time && o.event === 1).length;
    const deaths = deathsA + deathsB;
    observedA += deathsA;
    expectedA += (deaths * atRiskA) / n;
    variance += deaths * (atRiskA / n) * (atRiskB / n) * ((n - deaths) / (n - 1));
  }
  const chiSquare = variance > 0 ? (observedA - expectedA) ** 2 / variance : 0;
  return 1 - erf(Math.sqrt(chiSquare / 2));
};

// --- Per-group estimates -----------------------------------------------------
const rows = data.filter((d) => d[TIME] != null && d[EVENT] != null);
const groupOf = (d) => String(d[GROUP] ?? "All patients");
const groups = [...new Set(rows.map(groupOf))];
const observationsByGroup = groups.map((group) =>
  rows.filter((d) => groupOf(d) === group).map((d) => ({ time: Number(d[TIME]), event: Number(d[EVENT]) === 1 ? 1 : 0 }))
);
const kms = observationsByGroup.map(kaplanMeier);
const medians = kms.map((km) => medianSurvival(km.steps));
const pValue = groups.length === 2 ? logRankPValue(observationsByGroup[0], observationsByGroup[1]) : null;

// --- Series construction ------------------------------------------------------
const AXIS_MAX = Math.ceil(Math.max(...kms.map((km) => km.lastTime)));

// Each curve runs to its arm's last observed time, never past the follow-up.
const extendToLastObserved = (steps, lastTime) => {
  const last = steps[steps.length - 1];
  return last.time < lastTime ? [...steps, { ...last, time: lastTime }] : steps;
};

const groupSeries = groups.flatMap((group, i) => {
  const km = kms[i];
  const color = t.palette[i];
  const extended = extendToLastObserved(km.steps, km.lastTime);
  const censorData = km.censorTimes.map((time) => [time, survivalAt(km.steps, time)]);
  const stackKey = `ci-${group}`;
  return [
    {
      type: "line",
      stack: stackKey,
      step: "end",
      data: extended.map((s) => [s.time, s.lower]),
      lineStyle: { opacity: 0.3, width: 1, color },
      symbol: "none",
      silent: true,
      tooltip: { show: false },
      z: 2,
    },
    {
      type: "line",
      stack: stackKey,
      step: "end",
      data: extended.map((s) => [s.time, s.upper - s.lower]),
      lineStyle: { opacity: 0.3, width: 1, color },
      symbol: "none",
      areaStyle: { color, opacity: 0.12 },
      silent: true,
      tooltip: { show: false },
      z: 2,
    },
    {
      name: `${group} (n=${km.n})`,
      type: "line",
      step: "end",
      data: extended.map((s) => [s.time, s.survival]),
      symbol: "none",
      lineStyle: { width: 3, color },
      itemStyle: { color },
      endLabel: { show: true, formatter: group, color, fontSize: 14, fontWeight: 600, distance: 10 },
      clip: false,
      z: 3,
      ...(medians[i] == null
        ? {}
        : {
            markPoint: {
              symbol: "diamond",
              symbolSize: 12,
              itemStyle: { color, borderColor: t.pageBg, borderWidth: 1.5 },
              label: { show: false },
              silent: true,
              tooltip: { show: false },
              data: [{ coord: [medians[i], 0.5], name: "median" }],
            },
          }),
    },
    {
      name: `${group} censored`,
      type: "scatter",
      data: censorData,
      symbol: "rect",
      symbolSize: [3, 14],
      itemStyle: { color },
      silent: true,
      tooltip: { show: false },
      z: 4,
    },
  ];
});

// Dashed drop-line from each curve's 50%-survival crossing down to the axis.
const dropLines = groups.flatMap((group, i) =>
  medians[i] == null
    ? []
    : [
        {
          type: "line",
          data: [
            [medians[i], 0],
            [medians[i], 0.5],
          ],
          lineStyle: { color: t.palette[i], type: "dashed", width: 1.5, opacity: 0.6 },
          symbol: "none",
          silent: true,
          tooltip: { show: false },
          z: 1,
        },
      ]
);

// --- At-risk table (below the plot, own grid sharing the time scale) --------
const AT_RISK_STEP = Math.max(1, Math.ceil(AXIS_MAX / 6));
const atRiskTimes = [];
for (let time = 0; time <= AXIS_MAX; time += AT_RISK_STEP) atRiskTimes.push(time);

const atRiskSeries = groups.map((group, i) => {
  const counts = atRiskCounts(observationsByGroup[i], atRiskTimes);
  return {
    type: "scatter",
    xAxisIndex: 1,
    yAxisIndex: 1,
    data: atRiskTimes.map((time, k) => [time, i, counts[k]]),
    encode: { x: 0, y: 1, label: 2 },
    symbolSize: 0,
    label: { show: true, formatter: (p) => p.value[2], color: t.palette[i], fontSize: 14, fontWeight: 600 },
    silent: true,
    tooltip: { show: false },
  };
});

// Legend-only key for the median diamonds (no data, so nothing is drawn).
const medianKey = {
  name: "Median survival",
  type: "scatter",
  data: [],
  symbol: "diamond",
  symbolSize: 12,
  itemStyle: { color: t.inkSoft },
};

const series = [...groupSeries, ...dropLines, ...atRiskSeries, medianKey];

// 50%-survival reference line, attached to the first curve series.
if (groups.length > 0) {
  series[2].markLine = {
    silent: true,
    symbol: "none",
    lineStyle: { type: "dashed", color: t.inkSoft, opacity: 0.5, width: 1 },
    label: { show: true, formatter: "50% survival", position: "insideStartTop", color: t.inkSoft, fontSize: 14 },
    data: [{ yAxis: 0.5 }],
  };
}

// --- Title sizing (scales down once the string runs past the 78-char baseline) ---
const TITLE = "Overall Survival by Treatment Arm · survival-kaplan-meier · javascript · echarts · anyplot.ai";
const titleFontSize = Math.max(18, Math.round(28 * Math.min(1, 78 / TITLE.length)));
const medianLabel = (m) => (m == null ? "not reached" : `${m.toFixed(1)} mo`);
const pLabel = pValue == null ? "" : ` · log-rank p = ${pValue < 0.0001 ? "< 0.0001" : pValue.toFixed(4)}`;
const SUBTITLE = `Kaplan-Meier estimate with 95% CI · median OS ${medians.map(medianLabel).join(" vs ")}${pLabel}`;

// --- Init ---------------------------------------------------------------
const chart = echarts.init(document.getElementById("container"));

// --- Option ---------------------------------------------------------------
chart.setOption({
  animation: false,
  color: t.palette,
  backgroundColor: "transparent",
  title: {
    text: TITLE,
    subtext: SUBTITLE,
    left: "center",
    top: 26,
    textStyle: { color: t.ink, fontSize: titleFontSize, fontWeight: 500 },
    subtextStyle: { color: t.inkSoft, fontSize: 15 },
  },
  tooltip: {
    trigger: "axis",
    axisPointer: { label: { precision: 1, formatter: (p) => `${Number(p.value).toFixed(1)} months` } },
    valueFormatter: (value) => `${(value * 100).toFixed(1)}% survival`,
  },
  legend: {
    data: [
      ...groups.map((group, i) => `${group} (n=${kms[i].n})`),
      ...groups.map((group) => ({ name: `${group} censored`, icon: "path://M0,0H3V14H0Z" })),
      "Median survival",
    ],
    top: 126,
    textStyle: { color: t.ink, fontSize: 16 },
  },
  graphic: [
    {
      type: "text",
      left: 140,
      top: 674,
      style: { text: "No. at Risk", fill: t.inkSoft, fontSize: 14, fontWeight: 600 },
    },
  ],
  grid: [
    { left: 140, right: 150, top: 186, height: 470 },
    { left: 140, right: 150, top: 700, height: 90 },
  ],
  xAxis: [
    {
      type: "value",
      gridIndex: 0,
      min: 0,
      max: AXIS_MAX,
      axisLabel: { show: false },
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      splitLine: { show: false },
    },
    {
      type: "value",
      gridIndex: 1,
      name: TIME,
      nameLocation: "middle",
      nameGap: 34,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      min: 0,
      max: AXIS_MAX,
      interval: AT_RISK_STEP,
      axisLabel: { color: t.inkSoft, fontSize: 14 },
      axisLine: { lineStyle: { color: t.inkSoft } },
      axisTick: { show: false },
      splitLine: { show: false },
    },
  ],
  yAxis: [
    {
      type: "value",
      gridIndex: 0,
      name: "Survival Probability",
      nameLocation: "middle",
      nameGap: 70,
      nameTextStyle: { color: t.ink, fontSize: 16 },
      min: 0,
      max: 1,
      axisLabel: { color: t.inkSoft, fontSize: 14, formatter: (value) => `${Math.round(value * 100)}%` },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { lineStyle: { color: t.grid } },
    },
    {
      type: "category",
      gridIndex: 1,
      data: groups,
      inverse: true,
      axisLabel: {
        color: (value, index) => t.palette[index],
        fontSize: 14,
        fontWeight: 500,
        margin: 14,
      },
      axisLine: { show: false },
      axisTick: { show: false },
      splitLine: { show: false },
    },
  ],
  series,
});
