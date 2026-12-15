// anyplot.ai
// radar-multi: Multi-Series Radar Chart
// Library: chartjs 4.4.7 | JavaScript 22.23.2
// Quality: pending | Updated: 2026-08-18

//# anyplot-orientation: square
const t = window.ANYPLOT_TOKENS;

// Columns: set these to your data's column names
const ATTRIBUTE = "Attribute";  // role: category
const MODEL = "Model";  // role: series
const SCORE = "Score (0-100)";  // role: value

// Data: replace this block with your own records, one object per row
// Wireless headphone models scored on a 0-100 scale across six attributes.
const data = [
  { [MODEL]: "AuraSound Studio", [ATTRIBUTE]: "Sound Quality", [SCORE]: 88 },
  { [MODEL]: "AuraSound Studio", [ATTRIBUTE]: "Battery Life", [SCORE]: 72 },
  { [MODEL]: "AuraSound Studio", [ATTRIBUTE]: "Comfort", [SCORE]: 80 },
  { [MODEL]: "AuraSound Studio", [ATTRIBUTE]: "Noise Cancelling", [SCORE]: 90 },
  { [MODEL]: "AuraSound Studio", [ATTRIBUTE]: "Build Quality", [SCORE]: 75 },
  { [MODEL]: "AuraSound Studio", [ATTRIBUTE]: "Value", [SCORE]: 65 },
  { [MODEL]: "PulseWave Air", [ATTRIBUTE]: "Sound Quality", [SCORE]: 70 },
  { [MODEL]: "PulseWave Air", [ATTRIBUTE]: "Battery Life", [SCORE]: 95 },
  { [MODEL]: "PulseWave Air", [ATTRIBUTE]: "Comfort", [SCORE]: 85 },
  { [MODEL]: "PulseWave Air", [ATTRIBUTE]: "Noise Cancelling", [SCORE]: 60 },
  { [MODEL]: "PulseWave Air", [ATTRIBUTE]: "Build Quality", [SCORE]: 82 },
  { [MODEL]: "PulseWave Air", [ATTRIBUTE]: "Value", [SCORE]: 78 },
  { [MODEL]: "EchoFit Sport", [ATTRIBUTE]: "Sound Quality", [SCORE]: 65 },
  { [MODEL]: "EchoFit Sport", [ATTRIBUTE]: "Battery Life", [SCORE]: 60 },
  { [MODEL]: "EchoFit Sport", [ATTRIBUTE]: "Comfort", [SCORE]: 92 },
  { [MODEL]: "EchoFit Sport", [ATTRIBUTE]: "Noise Cancelling", [SCORE]: 55 },
  { [MODEL]: "EchoFit Sport", [ATTRIBUTE]: "Build Quality", [SCORE]: 68 },
  { [MODEL]: "EchoFit Sport", [ATTRIBUTE]: "Value", [SCORE]: 90 },
];

// Plot: reads only data and the constants above
const attributes = [...new Set(data.map((d) => d[ATTRIBUTE]))];
const models = [...new Set(data.map((d) => d[MODEL]))];
// Redundant shape encoding beyond hue; the first model is drawn as the featured pick.
const pointStyles = ["circle", "triangle", "rectRot", "rect", "star"];

const canvas = document.createElement("canvas");
document.getElementById("container").appendChild(canvas);

new Chart(canvas, {
  type: "radar",
  data: {
    labels: attributes,
    datasets: models.map((model, i) => {
      const color = t.palette[i];
      const featured = i === 0;
      return {
        label: model,
        data: attributes.map(
          (a) => data.find((d) => d[MODEL] === model && d[ATTRIBUTE] === a)?.[SCORE] ?? null,
        ),
        // 8-digit hex appends an alpha channel (0.2-0.3 range)
        backgroundColor: color + (featured ? "4D" : "33"),
        borderColor: color,
        borderWidth: featured ? 4 : 2,
        pointStyle: pointStyles[i % pointStyles.length],
        pointBackgroundColor: color,
        pointBorderColor: t.pageBg,
        pointBorderWidth: 2,
        pointRadius: featured ? 6 : 4,
        pointHoverRadius: featured ? 8 : 6,
        order: featured ? 0 : 1,
      };
    }),
  },
  options: {
    responsive: true,
    maintainAspectRatio: false,
    animation: false,
    plugins: {
      title: {
        display: true,
        text: "radar-multi · javascript · chartjs · anyplot.ai",
        color: t.ink,
        font: { size: 22 },
        padding: { bottom: 24 },
      },
      legend: {
        position: "bottom",
        labels: { color: t.ink, font: { size: 16 }, padding: 20 },
      },
    },
    scales: {
      r: {
        min: 0,
        max: 100,
        ticks: {
          stepSize: 20,
          color: t.inkSoft,
          font: { size: 12 },
          backdropColor: "transparent",
        },
        grid: { color: t.grid, circular: true },
        angleLines: { color: t.grid },
        pointLabels: { color: t.ink, font: { size: 16 } },
      },
    },
  },
});
