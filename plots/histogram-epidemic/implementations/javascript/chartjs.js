// anyplot.ai
// histogram-epidemic: Epidemic Curve (Epi Curve)
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Created: 2026-08-26

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ONSET_DATE = "Symptom onset date"; // role: onset_date
const CASE_TYPE = "Case type"; // role: case_type
const CASE_COUNT = "New cases per day"; // role: case_count
const EVENT = "Intervention"; // role: events

// Data: replace this block with your own records, one object per date and case type;
// a row whose Intervention is set marks an event on that date, absent is null
// A 70-day foodborne-then-propagated outbreak: a sharp point-source peak
// (contaminated batch) followed by a broader second wave (person-to-person
// spread). The confirmed share rises as lab capacity catches up.
let seed = 42;
const nextRand = () => {
  seed = (seed * 1103515245 + 12345) & 0x7fffffff;
  return seed / 0x7fffffff;
};
const gaussian = (x, mean, std, amplitude) => amplitude * Math.exp(-((x - mean) ** 2) / (2 * std * std));
const DAYS = 70;
const INTERVENTIONS = { "2024-04-17": "Contaminated batch recalled", "2024-05-17": "Contact-tracing expanded" };
const data = Array.from({ length: DAYS }, (_, day) => day).flatMap((day) => {
  const date = new Date(Date.UTC(2024, 3, 1 + day)).toISOString().slice(0, 10);
  const dailyTotal = Math.max(
    0,
    Math.round(gaussian(day, 12, 3.5, 38) + gaussian(day, 42, 10, 52) + (nextRand() - 0.5) * 5),
  );
  const confirmedCount = Math.round(dailyTotal * (0.45 + 0.35 * (day / (DAYS - 1))));
  const probableCount = Math.round((dailyTotal - confirmedCount) * 0.6);
  return [
    { [ONSET_DATE]: date, [CASE_TYPE]: "Confirmed", [CASE_COUNT]: confirmedCount, [EVENT]: INTERVENTIONS[date] ?? null },
    { [ONSET_DATE]: date, [CASE_TYPE]: "Probable", [CASE_COUNT]: probableCount, [EVENT]: null },
    { [ONSET_DATE]: date, [CASE_TYPE]: "Suspect", [CASE_COUNT]: dailyTotal - confirmedCount - probableCount, [EVENT]: null },
  ];
});

// Plot: reads only data and the constants above
const events = data.filter((d) => d[EVENT] != null);
const dates = [...new Set(data.map((d) => d[ONSET_DATE]))];
const caseTypes = [...new Set(data.map((d) => d[CASE_TYPE]))];
const MONTH_ABBR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const dayLabel = (iso) => `${MONTH_ABBR[new Date(iso).getUTCMonth()]} ${new Date(iso).getUTCDate()}`;

const dailyTotals = dates.map((date) =>
  data.filter((d) => d[ONSET_DATE] === date).reduce((sum, d) => sum + d[CASE_COUNT], 0),
);
let runningTotal = 0;
const cumulative = dailyTotals.map((n) => (runningTotal += n));

// Dashed vertical markers + labels for the events, drawn with Chart.js's
// native per-chart plugin hook (no external annotation plugin).
const interventionMarkerPlugin = {
  id: "interventionMarkers",
  afterDraw(chart) {
    const { ctx, chartArea, scales } = chart;
    ctx.save();
    events.forEach((event, i) => {
      const x = scales.x.getPixelForValue(dates.indexOf(event[ONSET_DATE]));
      ctx.strokeStyle = t.amber;
      ctx.lineWidth = 2;
      ctx.setLineDash([6, 4]);
      ctx.beginPath();
      ctx.moveTo(x, chartArea.top);
      ctx.lineTo(x, chartArea.bottom);
      ctx.stroke();

      ctx.setLineDash([]);
      ctx.fillStyle = t.ink;
      ctx.font = "600 14px sans-serif";
      ctx.textAlign = "left";
      ctx.textBaseline = "top";
      ctx.fillText(event[EVENT], x + 8, chartArea.top + 8 + i * 20);
    });
    ctx.restore();
  },
};

// Mount
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  data: {
    labels: dates,
    datasets: [
      ...caseTypes.map((type, i) => ({
        type: "bar",
        label: type,
        data: dates.map((date) =>
          data.filter((d) => d[ONSET_DATE] === date && d[CASE_TYPE] === type).reduce((s, d) => s + d[CASE_COUNT], 0),
        ),
        backgroundColor: t.palette[i],
        borderWidth: 0,
        barPercentage: 1,
        categoryPercentage: 1,
        stack: "cases",
        order: 1,
        yAxisID: "y",
      })),
      {
        type: "line",
        label: "Cumulative cases",
        data: cumulative,
        borderColor: t.palette[3],
        backgroundColor: t.palette[3],
        borderWidth: 3,
        pointRadius: 0,
        tension: 0.2,
        order: 0,
        yAxisID: "y1",
      },
    ],
  },
  plugins: [interventionMarkerPlugin],
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    interaction: { intersect: false, mode: "index" },
    layout: { padding: { top: 40, right: 12, bottom: 4, left: 4 } },
    plugins: {
      title: {
        display: true,
        text: "histogram-epidemic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22, weight: "bold" },
        padding: { top: 4, bottom: 18 },
      },
      legend: {
        labels: { color: t.ink, font: { size: 16 }, usePointStyle: true, pointStyle: "rectRounded", padding: 18, sort: (a, b) => a.datasetIndex - b.datasetIndex },
      },
    },
    scales: {
      x: {
        stacked: true,
        ticks: {
          color: t.inkSoft,
          font: { size: 14 },
          maxTicksLimit: 12,
          maxRotation: 0,
          callback: (value) => dayLabel(dates[value]),
        },
        grid: { display: false },
        title: { display: true, text: ONSET_DATE, color: t.ink, font: { size: 16 } },
      },
      y: {
        stacked: true,
        beginAtZero: true,
        position: "left",
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { color: t.grid },
        title: { display: true, text: CASE_COUNT, color: t.ink, font: { size: 16 } },
      },
      y1: {
        beginAtZero: true,
        position: "right",
        ticks: { color: t.inkSoft, font: { size: 14 } },
        grid: { display: false },
        title: { display: true, text: "Cumulative cases", color: t.ink, font: { size: 16 } },
      },
    },
  },
});
