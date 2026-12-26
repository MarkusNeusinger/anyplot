// anyplot.ai
// rose-basic: Basic Rose Chart
// Library: chartjs 4.6.1 | JavaScript 22.23.5
// Quality: pending | Updated: 2026-12-16

//# anyplot-orientation: square

const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const DIRECTION = "Flight direction"; // role: category
const FLOCKS = "Flocks"; // role: value

// Data: flocks of migrating birds seen in autumn at an invented lookout, 16 directions clockwise from north
const data = [
  { [DIRECTION]: "N", [FLOCKS]: 26 },
  { [DIRECTION]: "NNE", [FLOCKS]: 14 },
  { [DIRECTION]: "NE", [FLOCKS]: 8 },
  { [DIRECTION]: "ENE", [FLOCKS]: 0 },
  { [DIRECTION]: "E", [FLOCKS]: 12 },
  { [DIRECTION]: "ESE", [FLOCKS]: 18 },
  { [DIRECTION]: "SE", [FLOCKS]: 34 },
  { [DIRECTION]: "SSE", [FLOCKS]: 62 },
  { [DIRECTION]: "S", [FLOCKS]: 118 },
  { [DIRECTION]: "SSW", [FLOCKS]: 184 },
  { [DIRECTION]: "SW", [FLOCKS]: 236 },
  { [DIRECTION]: "WSW", [FLOCKS]: 192 },
  { [DIRECTION]: "W", [FLOCKS]: 126 },
  { [DIRECTION]: "WNW", [FLOCKS]: 70 },
  { [DIRECTION]: "NW", [FLOCKS]: 44 },
  { [DIRECTION]: "NNW", [FLOCKS]: 32 },
];

// Plot: reads only data and the constants above
const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

// Equal wedges, centered on their bearings: N is centered at the top
const wedgeDeg = 360 / data.length;

// The color at v (0..1) along [position, hex] stops, blended linearly in sRGB
const rampAt = (stops, v) => {
  const x = Math.min(1, Math.max(0, v));
  const i = Math.max(1, stops.findIndex(([p]) => p >= x));
  const [[p0, c0], [p1, c1]] = [stops[i - 1], stops[i]];
  const f = (x - p0) / (p1 - p0);
  const ch = (c, k) => parseInt(c.slice(1 + 2 * k, 3 + 2 * k), 16);
  return "#" + [0, 1, 2].map((k) => Math.round(ch(c0, k) + (ch(c1, k) - ch(c0, k)) * f).toString(16).padStart(2, "0")).join("");
};
const values = data.map((d) => d[FLOCKS]);
const top = Math.max(...values);
const ringStep = 50;
const ringMax = Math.ceil(top / ringStep) * ringStep;

new Chart(canvas, {
  type: "polarArea",
  data: {
    labels: data.map((d) => d[DIRECTION]),
    datasets: [
      {
        label: FLOCKS,
        data: values,
        backgroundColor: values.map((v) => rampAt(t.seqMarks, v / top)),
        borderColor: t.pageBg,
        borderWidth: 2,
      },
    ],
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    layout: { padding: 24 },
    interaction: { mode: "nearest", intersect: true },
    plugins: {
      title: {
        display: true,
        text: "rose-basic · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 24, weight: "bold" },
        padding: { bottom: 6 },
      },
      subtitle: {
        display: true,
        text: "Flocks of migrating birds seen in autumn, by flight direction",
        color: t.inkSoft,
        font: { size: 18 },
        padding: { bottom: 14 },
      },
      legend: { display: false },
      tooltip: {
        backgroundColor: t.elevatedBg,
        titleColor: t.ink,
        bodyColor: t.ink,
        borderColor: t.grid,
        borderWidth: 1,
        displayColors: false,
        bodyFont: { size: 16 },
        callbacks: {
          title: () => "",
          label: (ctx) => `${ctx.label}: ${ctx.parsed.r} flocks`,
        },
      },
    },
    scales: {
      r: {
        beginAtZero: true,
        max: ringMax,
        startAngle: -wedgeDeg / 2,
        ticks: {
          stepSize: ringStep,
          z: 1,
          color: t.inkSoft,
          showLabelBackdrop: true,
          backdropColor: t.pageBg,
          backdropPadding: 3,
          font: { size: 16 },
          callback: (value) => (value === 0 ? "" : String(value)),
        },
        grid: { color: t.grid, lineWidth: 1, circular: true },
        angleLines: { color: t.grid, lineWidth: 1 },
        pointLabels: {
          display: true,
          centerPointLabels: true,
          color: t.ink,
          font: { size: 16 },
        },
      },
    },
  },
});
